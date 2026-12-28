// ── 비서 화면(2026-12-28): 일정(구글 캘린더 읽기, 저장은 버튼을 눌러 확인한 것만) · 역제안 · 비전 나침반. 화면 계산은 규칙, AI 0회
const CALN='Google Calendar';let DESK=null,DESKERR=false,CAL={st:'wait',ev:[],at:0,code:''},HOL=new Map(),RX=LS('vsai.react')||{},DIRS=[],DBN=null,DBST='wait',tabv='today',dirDraft='',calBusy=false;
const addD=(s,n)=>{const d=new Date(s+'T12:00:00');d.setDate(d.getDate()+n);return ymd(d)};
const dow=s=>'일월화수목금토'[new Date(s+'T12:00:00').getDay()];
const WT=/^(내근|원격|재택|외근|출장|연차|휴가|반차)$/;
const isDay=s=>/^\d{4}-\d\d-\d\d$/.test(s||'');
const evOf=e=>{const s=e.start||{},n=e.end||{},ad=!!s.date;const a=ad?s.date:s.dateTime;if(!a||e.status==='cancelled')return null;const t=String(e.summary||'(제목 없음)').replace(/^전달:\s*/,'');if(ad)return {t,ad,d:s.date,to:n.date||addD(s.date,1),p:''};const S=new Date(a),E=new Date(n.dateTime||a);if(isNaN(S))return null;return {t,ad,d:ymd(S),to:addD(ymd(S),1),s:S,e:E,p:String(e.location||'')}};
const pay=r=>{let p=r&&r.payload;if(typeof p==='string')try{p=JSON.parse(p)}catch(e){p=null}return p&&Array.isArray(p.events)?p.events:null};
const savedEv=()=>D.filter(d=>d.file==='my_schedule/latest.json'&&d.text.startsWith('start: ')).map(d=>{const a=kv(d.text,'start'),ad=kv(d.text,'all_day')==='True';return evOf({summary:kv(d.text,'title'),location:kv(d.text,'location'),start:ad?{date:a.slice(0,10)}:{dateTime:a},end:ad?{date:kv(d.text,'end').slice(0,10)}:{dateTime:kv(d.text,'end')}})}).filter(Boolean);
const evs=()=>CAL.st==='ok'?CAL.ev:savedEv();
function agenda(n){const E=evs(),P=weeks().slice(-1).flatMap(w=>[...w.p.values()]);const out=[];
  for(let i=0;i<n;i++){const d=addD(today,i);const on=E.filter(e=>e.d<=d&&d<e.to);const W=on.filter(e=>e.ad&&WT.test(e.t)).map(e=>e.t);const seen=new Set();
    const ev=on.filter(e=>!(e.ad&&WT.test(e.t))).filter(e=>{const k=e.t+(e.s?+e.s:'');return seen.has(k)?false:seen.add(k)}).sort((a,b)=>(a.s?+a.s:0)-(b.s?+b.s:0));
    out.push({d,w:[...new Set(W)],dup:W.length-new Set(W).size,ev,ms:((DESK&&DESK.dates)||[]).filter(x=>x.d===d).map(x=>x.t),pj:P.filter(p=>p.nx===d&&p.pr<100),hol:HOL.get(d)||''})}
  return out}
function hints(A){const o=[];
  for(const x of A){const m=x.ms.filter(t=>!/^작년/.test(t));if(x.w.includes('출장')&&m.length)o.push({t:`${md5(x.d)} 출장과 '${m.join("', '")}'이(가) 같은 날입니다. 출장이 그 일 때문이 아니라면 대신 챙길 사람이 필요합니다.`});
    const T=x.ev.filter(e=>e.s);for(let i=1;i<T.length;i++)if(T[i].s<T[i-1].e)o.push({t:`${md5(x.d)} '${T[i-1].t}'와(과) '${T[i].t}' 시간이 겹칩니다.`})}
  const dp=A.filter(x=>x.dup).length;if(dp)o.push({t:`내근·출장 같은 근무 일정이 두 번씩 등록된 날이 ${dp}일 있습니다. 화면에서는 한 번만 보여 드립니다.`});
  const f=A.slice(1,8).find(x=>!x.hol&&!/[토일]/.test(dow(x.d))&&!x.w.some(w=>/출장|외근|연차|휴가/.test(w))&&!x.ev.some(e=>e.s));const p=open()[0];
  if(f&&p)o.push({t:`${md5(f.d)}(${dow(f.d)})은 회의가 없습니다. 오전 두 시간을 비워 '${p.ask}'에 쓰시면 어떨까요?`,b:{t:'집중: '+p.ask,d:f.d,s:'10:00',e:'12:00'}});
  return o}
const open=()=>((DESK&&DESK.proposals)||[]).filter(p=>{const r=RX[p.id];return !r||(r.v==='later'&&Date.now()-r.ts>7*864e5)}).sort((a,b)=>a.by<b.by?-1:1);
const said=()=>((DESK&&DESK.proposals)||[]).filter(p=>RX[p.id]&&!open().includes(p));
const RXN={yes:'하기로 함',later:'일주일 뒤 다시 보기',no:'하지 않기로 함'};
const prop=p=>`<div class="pan pr" id="pr-${esc(p.id)}"><span class="k">${esc(p.k)}</span><h4>${esc(p.h)}</h4><p>${esc(p.why)}</p><p><b>할 일</b> ${esc(p.ask)} <span class="${p.by<today?'late':''}">(${esc(md5(p.by))}까지${p.by<today?', 날짜 지남':''})</span></p><p><b>반대로 보면</b> ${esc(p.but)}</p><p class="ev">근거: ${esc(p.ev)}</p><div class="rowb"><button type="button" class="ghost pri" data-rx="yes:${esc(p.id)}">해볼게요</button><button type="button" class="ghost" data-rx="later:${esc(p.id)}">나중에</button><button type="button" class="ghost" data-rx="no:${esc(p.id)}">아니요</button><button type="button" class="ghost" data-pcal="${esc(p.id)}">일정에 넣기</button><button type="button" class="ghost" data-pask="${esc(p.id)}">더 따져 보기 (AI 1번)</button></div></div>`;
const dayRow=x=>`<li class="${x.d===today?'now1':''}${x.hol||dow(x.d)==='일'?' off':''}"><div class="dd">${md5(x.d)}<small>${x.d===today?'오늘':dow(x.d)+'요일'}</small></div><div>${x.hol?`<p class="no">${esc(x.hol)}</p>`:''}${x.w.map(w=>`<span class="wt">${esc(w)}</span>`).join('')}${x.ev.map(e=>`<p>${e.s?`<b>${hm(e.s)}</b>`:''}${esc(e.t)}${e.p?` <span class="empty-s" style="padding:0">${esc(e.p)}</span>`:''}</p>`).join('')}${x.ms.map(m=>`<p class="ms">${esc(m)}</p>`).join('')}${x.pj.map(p=>`<p class="no">${esc(p.n)} (${esc(p.c)}, ${p.pr}%)</p>`).join('')}${!x.hol&&!x.w.length&&!x.ev.length&&!x.ms.length&&!x.pj.length?'<p class="no">일정 없음</p>':''}</div></li>`;
const CALMSG={server_not_connected:'구글 캘린더가 연결되어 있지 않습니다. claude.ai 설정의 커넥터에서 Google Calendar를 연결해 주세요.',not_granted:'이 페이지가 캘린더를 볼 수 있게 허용해 주세요.',approval_required:'이 페이지가 캘린더를 볼 수 있게 허용해 주세요.',none:'이 화면에서는 캘린더를 불러올 수 없습니다. claude.ai에서 이 페이지를 열어 주세요.'};
function calNote(){if(CAL.st==='ok')return '';const sv=D.length?` 지금은 ${esc(md5(META&&META.built||''))}에 저장해 둔 일정을 보여 드립니다.`:'';if(CAL.st==='wait')return `<p class="empty-s" style="padding:0 0 6px">구글 캘린더를 불러오는 중입니다.${sv}</p>`;return `<p class="empty-s" style="padding:0 0 6px">${CALMSG[CAL.code]||'캘린더를 불러오지 못했습니다.'}${sv}</p><button type="button" class="ghost" data-calre>캘린더 다시 연결</button>`}
function deskToday(){const A=agenda(21),near=A.slice(0,3),rest=A.slice(3).filter(x=>x.w.length||x.ev.length||x.ms.length||x.pj.length||x.hol),H=hints(A),p=open()[0];
  return `<div class="desk"><div class="pan"><h3>내 일정 <small>${CAL.st==='ok'?'구글 캘린더 · '+hm(CAL.at)+' 기준':'저장본'}</small></h3>${calNote()}<ul class="ag">${near.map(dayRow).join('')}</ul>${rest.length?`<details${LS('vsai.agopen')?' open':''} id="agx"><summary>3주 일정 모두 보기</summary><ul class="ag">${rest.map(dayRow).join('')}</ul></details>`:''}<div class="rowb"><button type="button" class="ghost" data-newev>＋ 일정 넣기</button><button type="button" class="ghost pri" data-brief ${D.length?'':'disabled'}>오늘 브리핑 받기 (AI 1번)</button></div></div>
  ${H.length?`<div class="pan"><h3>일정을 보다가 드리는 말씀</h3><ul class="hint2">${H.map((h,i)=>`<li>${esc(h.t)}${h.b?`<div class="rowb"><button type="button" class="ghost" data-hcal='${esc(JSON.stringify(h.b))}'>이 시간 비워 두기</button></div>`:''}</li>`).join('')}</ul></div>`:''}
  ${p?`<div class="full">${prop(p)}</div>${open().length>1?`<div class="full"><button type="button" class="ghost" data-tabv="way">다른 제안 ${open().length-1}건 보기</button></div>`:''}`:''}</div>`}
function deskWay(){if(!DESK)return `<div class="desk"><div class="pan"><h3>방향</h3><p class="empty-s">${DESKERR?'방향 자료를 불러오지 못했습니다. 페이지를 새로 고쳐 주세요.':'불러오는 중입니다…'}</p></div></div>`;const P=open(),S=said();
  return `<div class="desk"><div class="pan"><h3>비전 나침반 <small>${esc(md5(DESK.as_of))} 정리</small></h3><ol class="cmp">${DESK.compass.map(c=>`<li><span class="w">${esc(c.when)}</span><div><b>${esc(c.h)}</b><span>${esc(c.d)}</span></div></li>`).join('')}</ol></div>
  <div class="pan"><h3>이번 주 질문</h3><p class="bigq">${esc(DESK.question)}</p><div class="rowb"><button type="button" class="ghost" data-bigq>이 질문으로 이야기하기 (AI 1번)</button><button type="button" class="ghost" data-flip>새 발상 하나 받기 (AI 1번)</button></div>
   <h3 style="margin-top:20px">방향 한 줄 남기기</h3><form class="dirf" id="dirF"><textarea id="dirT" maxlength="500" aria-label="방향 한 줄" placeholder="예: 샘브릿지는 매출보다 신입 교사 30명을 먼저 본다">${esc(dirDraft)}</textarea><div class="rowb"><button class="ghost pri">남기기</button></div></form><p class="empty-s" style="padding:6px 0 0">${DBST==='ok'?'나만 볼 수 있게 저장되고, 다음 날 아침 제안을 만들 때 반영합니다.':DBST==='wait'?'저장소를 연결하는 중입니다.':'지금은 저장소에 연결되지 않아 남길 수 없습니다.'}</p>
   ${DIRS.length?`<ul class="dirl">${DIRS.slice(0,8).map(x=>`<li><div><small>${esc(md5(ymd(new Date(x.ts))))}</small>${esc(x.text)}</div><button type="button" data-deldir="${esc(x.id)}">지우기</button></li>`).join('')}</ul>`:''}</div>
  <div class="full"><h3 style="margin:8px 0 10px">먼저 드리는 제안 <small>${P.length}건</small></h3><div class="desk" style="margin:0">${P.length?P.map(prop).join(''):'<div class="pan"><p class="empty-s">지금은 새 제안이 없습니다. 근거가 생기면 아침에 올려 드립니다.</p></div>'}</div></div>
  ${S.length?`<div class="pan full"><h3>답하신 제안</h3><ul class="dirl" style="margin:0!important">${S.map(p=>`<li><div><small>${RXN[RX[p.id].v]||''}</small>${esc(p.h)}</div><button type="button" data-rx="undo:${esc(p.id)}">되돌리기</button></li>`).join('')}</ul></div>`:''}</div>`}
const dtabs=()=>`<div class="tabs dtabs" role="tablist" aria-label="비서 화면">${[['today','오늘'],['way','방향'],['ask','질문']].map(([k,n])=>`<button type="button" role="tab" data-tabv="${k}" aria-selected="${tabv===k}">${n}</button>`).join('')}</div>`;
// 입력 중인 칸은 다시 그리지 않는다
const soft=()=>{if(!cur&&!view&&!(document.activeElement&&document.activeElement.id==='dirT'))render(true)};
async function initDesk(){fetch('assistant.json',{cache:'no-cache'}).then(r=>{if(!r.ok)throw 0;return r.json()}).then(j=>{DESK=j;soft()}).catch(()=>{DESKERR=true;soft()});initCal();initDb()}
let calOff=[];
async function initCal(){calOff.forEach(f=>f());calOff=[];CAL.st=CAL.ev.length?'ok':'wait';const m=await claude.use('mcp');if(!m){CAL={st:'err',ev:[],at:0,code:'none'};soft();return}
  const q=x=>({startTime:today+'T00:00:00',endTime:addD(today,22)+'T00:00:00',orderBy:'startTime',pageSize:100,...x});
  calOff.push(m.watchTool(CALN,'list_events',q({}),ev=>{if(ev.type==='data'){const L=pay(ev.result);if(L)CAL={st:'ok',ev:L.map(evOf).filter(Boolean),at:ev.result.cache?.storedAt||Date.now(),code:''};else CAL={st:'err',ev:[],at:0,code:'shape'}}else if(!(ev.error?.retryable&&CAL.st==='ok'))CAL={st:'err',ev:[],at:0,code:ev.error?.code||''};soft()},{cache:{staleTime:3e5}}));
  calOff.push(m.watchTool(CALN,'list_events',q({calendarId:'ko.south_korea#holiday@group.v.calendar.google.com'}),ev=>{const L=ev.type==='data'&&pay(ev.result);if(L){HOL=new Map(L.filter(e=>e.start?.date&&!/기념일|크리스마스 이브/.test((e.description||'')+e.summary)).map(e=>[e.start.date,e.summary]));soft()}},{cache:{staleTime:864e5}}))}
async function calRetry(){const m=await claude.use('mcp');if(!m){toast('claude.ai에서 이 페이지를 열어 주세요');return}try{await m.callTool(CALN,'list_events',{startTime:today+'T00:00:00',endTime:addD(today,22)+'T00:00:00',orderBy:'startTime',pageSize:100},{cache:{refresh:true}})}catch(e){toast('아직 연결되지 않았습니다')}initCal()}
async function initDb(){const t=setTimeout(()=>{if(DBST==='wait'){DBST='err';soft()}},10000);try{DBN=await claude.use('db');if(!DBN)throw 0;const [a,b]=await Promise.all([DBN.collection('react').get(),DBN.collection('direction').get()]);const R={};a.docs.forEach(s=>{R[s.id]={...s.data()}});RX=R;LS('vsai.react',RX);DIRS=b.docs.map(s=>({...s.data(),id:s.id})).sort((x,y)=>y.ts-x.ts);DBST='ok'}catch(e){DBST='err'}clearTimeout(t);soft()}
async function react(v,id){const p=DESK.proposals.find(x=>x.id===id);if(!p)return;const old=RX[id];if(v==='undo')delete RX[id];else RX[id]={v,h:p.h,ts:Date.now()};render(true);
  try{if(DBST!=='ok')throw 0;const d=DBN.doc('react/'+id);v==='undo'?await d.delete():await d.set(RX[id]);LS('vsai.react',RX);toast(v==='undo'?'되돌렸습니다':RXN[v]+'으로 적어 두었습니다'.replace('으로',v==='later'?'로':'으로'))}
  catch(e){if(old)RX[id]=old;else delete RX[id];render(true);toast('저장하지 못했습니다. 잠시 뒤 다시 눌러 주세요')}}
async function saveDir(text){try{if(DBST!=='ok')throw 0;const x={text,ts:Date.now()},id='d'+x.ts;await DBN.doc('direction/'+id).set(x);DIRS.unshift({...x,id});dirDraft='';document.activeElement?.blur();render(true);toast('남겨 두었습니다')}catch(e){toast('저장하지 못했습니다. 글은 그대로 두었습니다')}}
async function delDir(id){try{await DBN.doc('direction/'+id).delete();DIRS=DIRS.filter(x=>x.id!==id);render(true)}catch(e){toast('지우지 못했습니다')}}
// 일정 넣기: 창에서 확인하고 눌러야만 저장. 참석자·초대 메일 없음
function openEv(x={}){const f=$('#evF');f.t.value=x.t||'';f.d.value=x.d||today;f.s.value=x.s||'10:00';f.e.value=x.e||'11:00';f.a.checked=!!x.a;$('#evTm').hidden=f.a.checked;$('#evE').textContent='';$('#evD').showModal()}
async function saveEv(){if(calBusy)return;const f=$('#evF'),er=t=>{$('#evE').textContent=t},t=f.t.value.trim(),d=f.d.value,a=f.a.checked;if(!t||!isDay(d))return er('제목과 날짜를 적어 주세요.');if(!a&&!(f.s.value&&f.e.value>f.s.value))return er('끝나는 시간이 시작보다 늦어야 합니다.');
  calBusy=true;$('#evS').disabled=true;er('');try{const m=await claude.use('mcp');if(!m)throw {code:'none'};await m.callTool(CALN,'create_event',a?{summary:t,startTime:d+'T00:00:00',endTime:addD(d,1)+'T00:00:00',allDay:true,notificationLevel:'NONE'}:{summary:t,startTime:`${d}T${f.s.value}:00`,endTime:`${d}T${f.e.value}:00`,notificationLevel:'NONE'});$('#evD').close();toast('구글 캘린더에 넣었습니다');m.invalidate(CALN,'list_events').catch(()=>{})}
  catch(e){er(e&&CALMSG[e.code]||'저장됐는지 확인하지 못했습니다. 구글 캘린더에서 먼저 확인한 뒤 다시 눌러 주세요.')}calBusy=false;$('#evS').disabled=false}
const TL={my_calendar:'내 일정',direction_board:'비전·제안'};
const DTOOLS=[{name:'my_calendar',description:'대표의 앞으로 3주 일정(구글 캘린더)과 같은 날의 사업 마감·프로젝트 날짜. 일정·회의·언제 할지 묻는 질문은 먼저 본다.',inputSchema:{type:'object',properties:{}},execute:()=>({today,source:CAL.st==='ok'?'구글 캘린더 실시간':'저장본(실시간 아님)',days:agenda(21).map(x=>({date:x.d,day:dow(x.d),holiday:x.hol||undefined,work:x.w,events:x.ev.map(e=>({time:e.s?hm(e.s)+'~'+hm(e.e):'종일',title:e.t,place:e.p||undefined})),deadlines:x.ms,projects:x.pj.map(p=>p.n)})),notes:hints(agenda(21)).map(h=>h.t)})},
 {name:'direction_board',description:'비전 나침반(2030→2028→2027→1분기→이번 주), 이번 주 질문, 먼저 드린 제안과 대표의 답(yes 하기로 함, later 나중에, no 하지 않음), 대표가 남긴 방향 메모. 방향·우선순위·비전 질문은 먼저 본다.',inputSchema:{type:'object',properties:{}},execute:()=>DESK?{as_of:DESK.as_of,compass:DESK.compass,question:DESK.question,proposals:DESK.proposals.map(p=>({...p,answer:RX[p.id]?.v||'아직 답 없음'})),direction_notes:DIRS.slice(0,20).map(x=>({date:ymd(new Date(x.ts)),text:x.text}))}:{error:'방향 자료 없음'}}];
TOOLS.push(...DTOOLS);
const dref=(n,r)=>n==='my_calendar'?{f:'calendar',t:'내 일정',d:today,l:'내 일정',x:r.days.filter(x=>x.events.length||x.deadlines.length).map(x=>`${md5(x.date)}(${x.day}) ${[...x.events.map(e=>e.time+' '+e.title),...x.deadlines].join(', ')}`).join('; ')}:{f:'assistant',t:'비전 나침반과 제안',d:r.as_of||'',l:'방향',x:[...(r.compass||[]).map(c=>c.when+' '+c.h),...(r.proposals||[]).map(p=>'제안 '+p.h)].join('; ')};
const BRIEF='오늘 브리핑을 해 줘. my_calendar, direction_board 를 먼저 보고, 자료에서 오늘과 이번 주에 걸린 리스크·마감을 확인해 줘. 소제목은 "### 오늘 일정과 준비", "### 먼저 정할 것"(최대 3개, 비전 나침반의 어느 단계와 이어지는지 한마디), "### 놓치기 쉬운 것" 세 개만 써 줘.';
const FLIP='우리 사업을 새로 보는 발상 하나만 제안해 줘. direction_board 를 먼저 보고 이미 드린 제안과 하지 않기로 한 제안은 빼 줘. 자료를 폭넓게 찾아 당연하게 여기던 전제 하나를 고르고, "### 지금의 전제", "### 뒤집어 보면", "### 근거", "### 2주 안에 작게 해 볼 것", "### 틀릴 수 있는 이유" 순서로 써 줘. 멈추기·합치기·순서 바꾸기도 후보로 봐 줘.';
document.addEventListener('click',e=>{const b=e.target.closest('[data-tabv],[data-rx],[data-pcal],[data-pask],[data-hcal],[data-newev],[data-brief],[data-bigq],[data-flip],[data-calre],[data-deldir]');if(!b)return;const s=b.dataset;
  if(s.tabv){tabv=s.tabv;render(true);$('#scroll').scrollTop=0;$(`#log [data-tabv=${tabv}]`)?.focus({preventScroll:true});return}
  if(s.rx){const i=s.rx.indexOf(':');react(s.rx.slice(0,i),s.rx.slice(i+1));return}
  if(s.pcal){const p=DESK.proposals.find(x=>x.id===s.pcal);openEv({t:p.ask,d:p.by<today?today:p.by,a:true});return}
  if('newev' in s)return openEv();if(s.hcal)return openEv(JSON.parse(s.hcal));if(s.deldir)return void delDir(s.deldir);if('calre' in s)return void calRetry();
  if(busy)return;if(!D.length){toast('자료를 불러오는 중입니다');return}
  const go=(q,l)=>{cur=null;ask(q,{label:l})};
  if(s.pask){const p=DESK.proposals.find(x=>x.id===s.pask);go(`이 제안을 따져 줘: "${p.h}" 이유는 "${p.why}" 할 일은 "${p.ask}". 자료에서 근거를 다시 찾아 확인하고, 틀릴 수 있는 점과 더 나은 대안 하나를 말해 줘.`,'제안 따져 보기: '+p.h)}
  else if('brief' in s)go(BRIEF,'오늘 브리핑');else if('flip' in s)go(FLIP,'새 발상 하나');else if('bigq' in s)go(`${DESK.question} direction_board 를 먼저 보고, 자료의 숫자로 찬성과 반대를 하나씩 보인 뒤 당신의 판단을 말해 줘.`,DESK.question)});
document.addEventListener('input',e=>{if(e.target.id==='dirT')dirDraft=e.target.value});
document.addEventListener('toggle',e=>{if(e.target.id==='agx')LS('vsai.agopen',e.target.open)},true);
document.addEventListener('submit',e=>{if(e.target.id==='dirF'){e.preventDefault();const t=$('#dirT').value.trim();if(t)saveDir(t)}else if(e.target.id==='evF'){e.preventDefault();saveEv()}});
$('#evF').a.addEventListener('change',e=>{$('#evTm').hidden=e.target.checked});
