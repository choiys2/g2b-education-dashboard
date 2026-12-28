// ── 근거 열기: 도구가 준 자료마다 ref 번호를 붙이고, 답이 끝나면 나온 순서대로 [1] [2] 로 다시 매긴다. 목록에 없는 번호는 [?] 로 드러낸다.
const pushRef=(R,r)=>{const i=R.findIndex(x=>x.f===r.f&&x.t===r.t&&x.x===r.x);return i<0?R.push(r):i+1};
const toRef=d=>({f:d.file,t:d.title,d:d.date||'',l:lab(d.src),x:d.text.slice(0,400)});
function withRefs(n,res,R){if(n==='search_data')res.results.forEach(r=>{r.ref=pushRef(R,toRef(D[+r.id]))});else if(n==='read_item')res.forEach(r=>{r.ref=pushRef(R,toRef(r))});else if(n==='region_board'&&res.rows)return {ref:pushRef(R,{f:'region',t:'지역 연결판',d:res.asof||'',l:'지역 연결판',x:'왼쪽 메뉴의 지역 연결판에서 시도별 숫자를 볼 수 있습니다.'}),...res};return res}
const noNum=s=>String(s||'').replace(/\s?\[(\d+|\?)\]/g,'');
const carry=(m,R)=>String(m.content||'').replace(/\[(\d+)\]/g,(_,n)=>{const r=(m.refs||[])[n-1];return r?`[${pushRef(R,r)}]`:''});
function finish(A,R,t){const out=[],at=new Map();
  A.content=t.replace(/^[ \t]*\**출처\**[ \t]*[:：].*$(\n[ \t]*[-*]?[ \t]*\[\d+\].*$)*/gm,'').replace(/\[(?:ref\s*)?(\d+(?:\s*,\s*(?:ref\s*)?\d+)*)\]/gi,(_,g)=>g.split(',').map(x=>{const n=+x.replace(/\D/g,'');if(!R[n-1])return '[?]';if(!at.has(n)){out.push(R[n-1]);at.set(n,out.length)}return `[${at.get(n)}]`}).join('')).replace(/\n{3,}/g,'\n\n').trim();A.refs=out}
const cited=(m,k,h)=>m.refs?h.replace(/<sup>(\d+)<\/sup>/g,(_,n)=>`<button type="button" class="ct" data-ref="${k}:${n}" aria-label="근거 ${n} 원문 보기">${n}</button>`).replace(/\[\?\]/g,'<sup class="bad" title="자료에서 찾을 수 없는 근거 번호입니다">근거 없음</sup>'):h;
const md5=d=>/^\d{4}-\d\d-\d\d/.test(d)?+d.slice(5,7)+'/'+ +d.slice(8,10):d;
const refsHtml=(m,k)=>m.refs&&m.refs.length?`<div class="refs">${m.refs.map((r,i)=>`<button type="button" data-ref="${k}:${i+1}"><b>${i+1}</b> ${esc(r.l)} ${esc(md5(r.d))}</button>`).join('')}</div>`:'';
const srcText=m=>m.refs&&m.refs.length?'\n\n출처: '+m.refs.map((r,i)=>`[${i+1}] ${r.l} · ${r.t} (${r.d})`).join(', '):'';
const KO={name:'이름',title:'제목',progress:'공정률(%)',status:'상태',next_milestone:'다음 할 일',next_date:'다음 날짜',cell:'담당 셀',date:'날짜',start:'시작',end:'끝',location:'장소',attendees:'참석',organizer:'만든 사람',description:'설명',source:'출처',content:'내용',level:'정도',url:'주소',link:'주소',amount:'금액',region:'지역',org:'기관',owner:'담당',summary:'요약',note:'메모',all_day:'종일',calendar:'달력'};const VAL={on_track:'정상',at_risk:'주의',delayed:'지연',high:'높음',medium:'보통',low:'낮음',True:'예',False:'아니오'};
const koLine=x=>{const m=x.match(/^([a-z_]+): ([\s\S]*)$/);return m&&KO[m[1]]?`${KO[m[1]]}: ${VAL[m[2].trim()]||m[2]}`:x};
function openRaw(r){const d=D.find(x=>x.file===r.f&&x.title===r.t&&x.text.startsWith(r.x.slice(0,120)));const t=(d?d.text:r.x).replace(/<?[\w.+-]+@[\w-]+(?:\.[\w-]+)+>?/g,'(메일 주소 가림)');const u=(t.match(/https:\/\/[^\s;|"')]+/)||[])[0];
  $('#rawT').textContent=r.t.replace(/^.*› /,'');$('#rawB').innerHTML=`<p class="rm">${esc(r.l)} · 자료 날짜 ${esc(r.d||'없음')}${d?'':' · 지금 자료 묶음에는 없어 저장해 둔 앞부분만 보입니다'}</p><ul class="raw">${t.split(/;\s|\s\|\s|\s-\s(?=\*\*)/).filter(x=>x.trim()&&!/^[a-z_]+:\s*$/.test(x)).map(x=>`<li>${esc(koLine(x.trim()).replace(/\*\*/g,''))}</li>`).join('')}</ul>${u?`<p><a href="${esc(u)}" target="_blank" rel="noopener noreferrer">원문 페이지 열기</a></p>`:''}`;$('#raw').showModal()}
// ── 검색: 일일 경영 팩은 최신본만, 같은 내용은 한 번만, 최근 자료를 조금 앞에
const OLDPACK=/^exec_pack\/\d{4}/;const NOW=Date.now();
const fresh=d=>{const a=(NOW-Date.parse(d))/864e5;return isNaN(a)?.8:.6+.4*Math.exp(-Math.max(0,a)/90)};
const uniq=m=>{const s=new Set();return m.filter(([,i])=>{const k=D[i].title+D[i].text.slice(0,200);return s.has(k)?false:s.add(k)})};
// ── 첫 화면 목록(규칙 계산, AI 0회)
const kv=(t,k)=>(t.match(new RegExp('(?:^|; )'+k+': ([\\s\\S]*?)(?=; [a-z_]+: |$)'))||[])[1]||'';
function weeks(){const W={};for(const d of D){const f=d.file.match(/^weekly_data\/(\d{4}-\d\d-W\d)\.json$/);if(!f)continue;const w=W[f[1]]=W[f[1]]||{id:f[1],date:d.date,p:new Map(),label:f[1]};
    if(d.title.endsWith('› meta'))w.label=kv(d.text,'week_label')||w.label;if(d.title.includes('› projects ›')&&d.text.startsWith('name: '))w.p.set(kv(d.text,'name'),{d,n:kv(d.text,'name'),pr:+kv(d.text,'progress'),nx:kv(d.text,'next_date'),ms:kv(d.text,'next_milestone'),c:kv(d.text,'cell')})}
  return Object.values(W).filter(w=>w.p.size).sort((a,b)=>a.id<b.id?-1:1).slice(-2)}
function changes([a,b]){const o=[];for(const [n,p] of b.p){const q=a.p.get(n);const past=p.nx&&p.nx<today&&p.pr<100;
    if(!q)o.push([past?0:2,p,'새로 보임',p.c+(p.nx?' · 다음 '+md5(p.nx):'')]);
    else{const dp=p.pr-q.pr,mv=p.nx!==q.nx;if(!dp&&!mv&&!past)continue;const bits=[];if(dp)bits.push(`공정률 ${q.pr}→${p.pr}%`);if(mv)bits.push(`다음 날짜 ${md5(q.nx)||'없음'}→${md5(p.nx)||'없음'}`);else if(p.nx)bits.push('다음 날짜 '+md5(p.nx));
      o.push([past?0:dp?1:3,p,past?'날짜 지남':dp?(dp>0?'+':'')+dp+'%p':'날짜 바뀜',p.c+' · '+bits.join(' · '),past])}}
  for(const [n,q] of a.p)if(!b.p.has(n))o.push([4,q,'이번 보고에 없음',q.c]);
  return o.sort((x,y)=>x[0]-y[0]||Math.abs(y[1].pr)-Math.abs(x[1].pr))}
function nextMeet(){const n=new Date();const E=D.filter(d=>d.file==='my_schedule/latest.json'&&d.text.startsWith('start: ')&&kv(d.text,'all_day')==='False').map(d=>({s:new Date(kv(d.text,'start')),t:kv(d.text,'title').replace(/^전달:\s*/,''),p:kv(d.text,'location'),d})).filter(e=>e.s>n).sort((a,b)=>a.s-b.s);return E[0]}
let LISTS=[],LOADERR='';
function nowLists(){if(LOADERR)return '<div class="now"><div class="pan"><h3>자료를 불러오지 못했습니다</h3><p class="empty-s">인터넷 연결을 확인하고 다시 시도해 주세요. 지난 대화는 왼쪽 목록에 그대로 있습니다.</p><button type="button" class="ghost" data-reload>다시 불러오기</button></div></div>';if(!D.length)return '<div class="now"><div class="pan"><h3>달라진 것과 다음 회의</h3><p class="empty-s">자료를 불러오는 중입니다…</p></div></div>';LISTS=[];
  const row=([,p,tag,sub,past])=>{LISTS.push(p.d);return `<li><button type="button" data-li="${LISTS.length-1}"><b>${esc(p.n)}</b><i class="${tag==='날짜 지남'?'w':''}">${esc(tag)}</i><span>${esc(sub)}</span></button></li>`};
  const w=weeks();let h='<div class="now">';
  if(w.length===2){const c=changes(w);const L=c.map(row);h+=`<div class="pan"><h3>지난주와 달라진 것 <small>${esc(w[0].label)} → ${esc(w[1].label)}</small></h3>${c.length?`<ul class="chg">${L.slice(0,4).join('')}</ul>${c.length>4?`<details><summary>나머지 ${c.length-4}건 보기</summary><ul class="chg">${L.slice(4).join('')}</ul></details>`:''}`:'<p class="empty-s">바뀐 항목이 없습니다.</p>'}</div>`}
  const m=nextMeet();
  if(m){const P=w.length?[...w[w.length-1].p.values()].filter(p=>p.nx&&p.pr<100).sort((a,b)=>Math.abs(Date.parse(a.nx)-m.s)-Math.abs(Date.parse(b.nx)-m.s)).slice(0,3):[];
    h+=`<div class="pan"><h3>다음 회의 준비</h3><p class="mt">${esc(m.t)}</p><p class="mtd">${m.s.getMonth()+1}월 ${m.s.getDate()}일(${'일월화수목금토'[m.s.getDay()]}) ${hm(m.s)}${m.p?' · '+esc(m.p):''}</p>${P.length?`<p class="empty-s" style="padding:0">회의 날짜와 가까운 진행 건 (회의 안건과 다를 수 있음)</p><ul class="chg">${P.map(p=>row([0,p,'다음 '+md5(p.nx),`${p.c} · 공정률 ${p.pr}%`])).join('')}</ul>`:''}<button type="button" class="ghost" data-meet="${esc(m.t)}">물어볼 질문 3개 만들기 (AI 요청 1번)</button></div>`}
  return h+'</div>'}
// ── 테마
const SKINS={yellow:['노란 메신저','하늘빛 바탕, 노란 말풍선'],viva:['비바샘 기본','파랑·보라, 깔끔한 보고서'],blue:['파란 말풍선','흰 바탕, 둥근 말풍선'],soft:['말랑 친구들','역할마다 얼굴이 있는 파스텔'],news:['아침 신문','명조체, 줄로 나눈 지면'],note:['업무 수첩','줄 노트와 붙임쪽지'],orbit:['관제실','어두운 화면, 빛나는 구체']};
let skin=LS('vsai.skin');if(skin!=='daily'&&!SKINS[skin])skin='yellow';
const skinNow=()=>{if(skin!=='daily')return skin;const n=new Date();const k=Object.keys(SKINS);return k[Math.floor(Date.UTC(n.getFullYear(),n.getMonth(),n.getDate())/864e5)%k.length]};
function font(q){if(document.getElementById('f-'+q))return;const l=document.createElement('link');l.id='f-'+q;l.rel='stylesheet';l.href='https://fonts.googleapis.com/css2?family='+q+'&display=swap';document.head.append(l)}
const FONTS={news:'Nanum+Myeongjo:wght@400;700;800',note:'Gowun+Dodum'};
function applySkin(){const s=skinNow();document.documentElement.dataset.skin=s;if(FONTS[s])font(FONTS[s])}
function drawSkins(){const t=document.documentElement.dataset.theme||'';
  $('#skB').innerHTML=`<div class="daily"><button type="button" class="ghost" data-sk="daily" aria-pressed="${skin==='daily'}">${skin==='daily'?'✓ ':''}매일 다른 테마</button><div class="seg" role="group" aria-label="화면 밝기">${[['','기기 따라'],['light','밝게'],['dark','어둡게']].map(([v,n])=>`<button type="button" data-br="${v}" aria-pressed="${t===v}">${n}</button>`).join('')}</div></div>
  <div class="sks">${Object.entries(SKINS).map(([k,[n,d]],i)=>`<button type="button" class="sk" data-skin="${k}" data-sk="${k}" aria-pressed="${skin===k}"><span class="skv" aria-hidden="true"><span class="msg">${ava(['sales','market','lead','teacher','plan','review','market'][i])}<span class="a bub">이번 주 접촉할 곳입니다</span></span><span class="q"><div>좋아, 정리해 줘</div></span></span><span class="skn"><b>${skinNow()===k?'✓ ':''}${n}</b><small>${d}</small></span></button>`).join('')}</div>`}
const openComposer=v=>{$('.composer').classList.toggle('open',v)};
const dayLine=t=>{const d=new Date(t);return `<div class="day"><span>${d.getFullYear()}년 ${d.getMonth()+1}월 ${d.getDate()}일 ${'일월화수목금토'[d.getDay()]}요일</span></div>`};
const ORB=`<svg class="orb" viewBox="0 0 150 150" aria-hidden="true"><circle cx="75" cy="75" r="22" fill="#dfe6ff"/><circle cx="68" cy="74" r="3.4" fill="#0b1022"/><circle cx="82" cy="74" r="3.4" fill="#0b1022"/>${[...Array(12)].map((_,i)=>`<ellipse cx="75" cy="75" rx="${64-i%3*5}" ry="${30+i%4*7}" stroke="hsl(${180+i*12} 80% 68%)" style="animation-delay:-${(i*1.33).toFixed(2)}s"/>`).join('')}</svg>`;
