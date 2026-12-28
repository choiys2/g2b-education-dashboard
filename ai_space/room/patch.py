import sys,pathlib
T=pathlib.Path(__file__).parent; src,dst=sys.argv[1:3]; s=open(src,encoding='utf-8').read()
board='let B=null,view=' in s
def r(a,b,n=1):
    global s
    assert s.count(a)==n,(s.count(a),a[:70]); s=s.replace(a,b)
r('답 다시 쓰기·저장·고정 기능이 있습니다.','답 다시 쓰기·저장·고정 기능이 있습니다. 역할 대화방에서는 팀장·시장·영업·교사·전략·검토자 여섯 역할에게 메신저처럼 지시하고 답을 받습니다.')
r('@media(max-width:1180px)',(T/'room.css').read_text()+'@media(max-width:1180px)')
nav='<button class="navbtn" id="bRoom" type="button" aria-pressed="false">역할 대화방</button>'
r('type="button">＋ 새 질문</button>\n','type="button">＋ 새 질문</button>\n '+nav+'\n')
r('  <div class="chips" id="chips"></div>\n','  <div class="roles" id="roles" role="group" aria-label="받는 역할" hidden></div><div class="rwhy" id="rwhy" aria-live="polite" hidden></div>\n  <div class="chips" id="chips"></div>\n')
r('function match(a){','function match(a,ok){')
r("if(src&&d.src!==src&&!d.file.includes(src))continue;","if(ok&&!ok(d))continue;if(src&&d.src!==src&&!d.file.includes(src))continue;")
r('execute:a=>{const m=match(a);','execute:(a,ok)=>{const m=match(a,ok);')
r('execute:a=>{const g={};for(const [,i] of match(a))','execute:(a,ok)=>{const g={};for(const [,i] of match(a,ok))')
r("execute:a=>{const i=+a.id;if(!D[i])throw","execute:(a,ok)=>{const i=+a.id;if(!D[i]||(ok&&!ok(D[i])))throw")
r('<div class="tabs" role="tablist">','<button type="button" class="go-board go-room" data-goroom="1"><b>역할 대화방 →</b>팀장·시장·영업·교사·전략·검토자에게 메신저처럼 지시합니다</button>\n  <div class="tabs" role="tablist">')
room=(T/'room.js').read_text()
assert board
r("$('#bBoard').setAttribute('aria-pressed',v==='board')}","$('#bBoard').setAttribute('aria-pressed',v==='board');$('#bRoom').setAttribute('aria-pressed',v==='room');$('#bRoom').textContent=v==='room'?'← 질문 화면으로':'역할 대화방';$('#new').textContent=v==='room'?'＋ 새 대화':'＋ 새 질문';$('#t').placeholder=v==='room'?'예: @영업 이번 주 접촉할 곳은?':PH;rolebar()}\nconst PH=$('#t').placeholder;\n"+room)
r("$('#ttl').textContent=view==='board'?'지역 연결판':c?","$('#ttl').textContent=view==='board'?'지역 연결판':view==='room'?(c?'역할 대화방 · '+c.title:'역할 대화방'):c?")
r("  if(!c||!c.hist.length){lg.innerHTML=home()","  if(view==='room'){lg.innerHTML=c&&c.hist.length?roomLog(c):roomHome();rolebar();renderConvs();if(!keep)$('#scroll').scrollTop=c&&c.hist.length?$('#scroll').scrollHeight:0;return}\n  if(!c||!c.hist.length){lg.innerHTML=home()")
r('title="${esc(x.title)}">${esc(x.title)}</button>','title="${esc(x.title)}">${x.kind===\'room\'?\'[대화방] \':\'\'}${esc(x.title)}</button>')
r("$('#t').style.height='';ask(q)});","$('#t').style.height='';if(inRoom()){if(q.trim())runRoom(q);rolebar()}else ask(q)});")
r("Math.min(180,t.scrollHeight)+'px'});","Math.min(180,t.scrollHeight)+'px';if(inRoom())rolebar()});\n$('#roles').addEventListener('click',e=>{const b=e.target.closest('[data-role]');if(!b||busy)return;const k=b.dataset.role;if(rsel.includes(k))rsel=rsel.filter(x=>x!==k);else{if(k!=='review'&&rsel.filter(x=>x!=='review').length>=2){toast('담당은 한 번에 2명까지입니다');return}rsel.push(k)}const x=$('#roles').scrollLeft;rolebar();$('#roles').scrollLeft=x;$(`#roles [data-role=${k}]`).focus()});")
r("  if(e.target.closest('[data-board]'))","""  if(e.target.closest('[data-goroom]')){openRoom();return}
  const eg=e.target.closest('[data-eg]');if(eg){rsel=[eg.dataset.eg];$('#t').value=ROLES[eg.dataset.eg].eg;rolebar();$('#t').focus();return}
  const mo=e.target.closest('[data-more]');if(mo){if(!busy)mo.dataset.more==='review'?runRoom('바로 앞 답의 근거와 숫자를 확인하고 약한 점과 반대 의견을 말해 줘.',['review'],'검토자, 방금 답을 확인해 줘'):runRoom('바로 앞 답들을 하나로 정리하고 할 일을 뽑아 줘.',['lead'],'팀장, 하나로 정리해 줘');return}
  if(e.target.closest('[data-board]'))""")
r("$('#bBoard').addEventListener('click'","function openRoom(){if(busy)return;const c=convs.filter(x=>x.kind==='room').sort((a,b)=>b.ts-a.ts)[0];cur=c?c.id:null;setView('room');render();closeDrawers()}\n$('#bRoom').addEventListener('click',()=>{if(busy)return;if(view!=='room')return openRoom();cur=null;rsel=[];setView('');render();closeDrawers()});\n$('#bBoard').addEventListener('click'")
r("$('#new').addEventListener('click',()=>{if(busy)return;setView('');","$('#new').addEventListener('click',()=>{if(busy)return;rsel=[];setView(view==='room'?'room':'');")
r("{setView('');cur=+b.dataset.cv;","{cur=+b.dataset.cv;setView(conv().kind==='room'?'room':'');")
r("setView('');cur=id;render()","cur=id;setView(conv().kind==='room'?'room':'');render()")
r("render();chips();loadBoard();load()","render();chips();loadBoard();\n{const h=window.claude?.hot;h?.snapshot?.(()=>({v:view,c:cur,t:$('#t').value,s:rsel}));h?.ready?.(d=>{if(!d||!('v' in d)||busy)return;cur=convs.some(x=>x.id===d.c)?d.c:null;rsel=d.s||[];$('#t').value=d.t||'';setView(d.v);render()})}\nload()")
open(dst,'w',encoding='utf-8').write(s)
