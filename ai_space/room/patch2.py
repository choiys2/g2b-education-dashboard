# 대화방 1단계가 들어 있는 페이지에 1차 묶음(근거 열기·목록·테마·휴대폰 입력칸)을 얹는다. python3 patch2.py <원본> <결과>
import sys,pathlib
T=pathlib.Path(__file__).parent; src,dst=sys.argv[1:3]; s=open(src,encoding='utf-8').read()
def r(a,b,n=1):
    global s
    assert s.count(a)==n,(s.count(a),a[:80]); s=s.replace(a,b)
r('메신저처럼 지시하고 답을 받습니다.','메신저처럼 지시하고 답을 받습니다. 첫 화면에 지난주와 달라진 것과 다음 회의가 뜨고, 답의 근거 번호를 누르면 원문이 열리며, 테마 7종을 고를 수 있습니다.')
r('밝은 회색 바탕에 비바샘 파랑·보라를 쓴 화면입니다.','기본은 하늘빛 바탕에 노란 말풍선입니다.')
r('</style></head><body>',(T/'skins.css').read_text()+'</style></head><body>')
r('<button class="iconbtn" id="bSrc"','<button class="ghost" id="bSkin" type="button">테마</button><button class="iconbtn" id="bSrc"')
r('<button class="ghost" id="theme" type="button">화면 밝기</button>','<button class="ghost" id="theme" type="button">테마·밝기</button>')
r('   <textarea id="t"','   <button type="button" id="bOpen" aria-label="역할과 검색 조건 펼치기·접기">＋</button><textarea id="t"')
r('<div class="scrim" id="scrim"></div>','<dialog id="raw" aria-labelledby="rawT"><div class="dh"><h2 id="rawT"></h2><button type="button" class="ghost" data-close>닫기</button></div><div class="db" id="rawB"></div></dialog><dialog id="skD" aria-labelledby="skT"><div class="dh"><h2 id="skT">테마 고르기</h2><button type="button" class="ghost" data-close>닫기</button></div><div class="db" id="skB"></div></dialog><div class="scrim" id="scrim"></div>')
r("my_schedule:'일정'}","my_schedule:'일정',design:'디자인 용어'}")
# 검색
r("const N=D.length;\n","const N=D.length;const wide=a.since||a.until||/exec_pack/.test(src||'');\n")
r("if(ok&&!ok(d))continue;","if(ok&&!ok(d))continue;if(!wide&&OLDPACK.test(d.file))continue;if(!src&&d.src==='design')continue;")
r("s*=1.5;res.push","s*=1.5;s*=fresh(d.date);res.push")
r("const m=match(a,ok);","const m=uniq(match(a,ok));")
r("결과는 id·출처 이름(label)·제목·날짜·발췌.","결과는 id·근거 번호(ref)·출처 이름(label)·제목·날짜·발췌.")
# 근거 번호
r("""근거는 문장 끝에 [1] [2] 번호만 달고, 끝에 '출처:' 한 줄로 "[1] 셀 주간보고 12-11"처럼 쉬운 이름(label)과 날짜를 모은다.""","근거는 문장 끝에 도구 결과의 ref 번호를 [12]처럼 그대로 단다. 도구가 주지 않은 번호는 쓰지 않는다. 출처 줄은 화면이 자동으로 붙이니 쓰지 않는다.")
r("근거는 문장 끝 [1] [2], 마지막 줄 '출처: [1] 쉬운 이름 날짜, …'.","근거는 문장 끝에 도구 결과의 ref 번호를 [12]처럼 그대로 단다. 도구나 앞 답에 없는 번호는 쓰지 않는다. 출처 줄은 화면이 자동으로 붙이니 쓰지 않는다.")
r("function home(){",(T/'extra.js').read_text()+"function home(){")
r('경영계획 자료에서 찾아, 근거 번호가 달린 보고로 답합니다.</p></div>','경영계획 자료에서 찾아 답합니다. 근거 번호를 누르면 원문이 열립니다.</p></div>\n  ${nowLists()}')
r("${body?md(body):","${body?cited(m,k,md(body))+(live?'':refsHtml(m,k)):")
r("${m.content?md(m.content):","${m.content?cited(m,k,md(m.content))+(live?'':refsHtml(m,k)):")
r("const msgs=c.hist.slice(0,-1).filter(m=>m.content).map((m,i)=>","const R=[],H1=c.hist.slice(0,-1).filter(m=>m.content),la=H1.map(m=>m.role).lastIndexOf('assistant');\n  const msgs=H1.map((m,i)=>")
r("+(m.ask||m.content)}));","+(m.role==='user'?m.ask||m.content:i===la?carry(m,R):noNum(m.content))}));")
r("render(true);return t.execute(a)}}));","render(true);return withRefs(t.name,t.execute(a),R)}}));")
r("A.content=r.text+(r.truncated?'\\n\\n(답이 길어 잘렸습니다. \"이어서\"라고 물어보세요.)':'')}","finish(A,R,r.text+(r.truncated?'\\n\\n(답이 길어 잘렸습니다. \"이어서\"라고 물어보세요.)':''))}")
r("function roomPrompt(k,c,q){","function roomPrompt(k,c,q,Rf){")
r("(m.role==='user'?m.content:strip(m.content)).slice(0,n)","(m.role==='user'?m.content:strip(keep?carry(m,Rf):noNum(m.content))).slice(0,n)")
r("const line=(m,n)=>","const line=(m,n,keep)=>")
r("line(m,full?3000:900)","line(m,full?3000:900,true)")
r("'- '+strip(m.content)","'- '+strip(noNum(m.content))")
r("function roomTools(k,A){","function roomTools(k,A,Rf){")
r("    return t.execute(a,ok)}}))}","    return withRefs(t.name,t.execute(a,ok),Rf)}}))}")
r("render();let stop=false;","render();let stop=false;const Rf=[];")
r("sample(roomPrompt(k,c,q),{tools:roomTools(k,A)","sample(roomPrompt(k,c,q,Rf),{tools:roomTools(k,A,Rf)")
r("A.content=r.text+(r.truncated?'\\n\\n(답이 길어 잘렸습니다.)':'')}","finish(A,Rf,r.text+(r.truncated?'\\n\\n(답이 길어 잘렸습니다.)':''))}")
r("const body=split(m.content)[0];const a=b.dataset.act;","const body=split(m.content)[0]+srcText(m);const a=b.dataset.act;")
# 대화방 모습
r("""  if(m.role==='user')return `<div class="q"><div>${esc(m.content)}</div></div>`;
  const live""","""  if(m.role==='user'){const p=c.hist.slice(0,k).filter(x=>x.ts).pop();return `${m.ts&&(!p||new Date(p.ts).toDateString()!==new Date(m.ts).toDateString())?dayLine(m.ts):''}<div class="q"><time>${m.ts?hm(m.ts):''}</time><div>${esc(m.content)}</div></div>`}
  const live""")
r('  <div class="people">','  ${ORB}<div class="people">')
# 불러온 뒤 첫 화면 목록
r("  renderSrcs();setBusy();\n","  renderSrcs();setBusy();if(!cur&&!view)render(true);\n")
# 이벤트
i=s.index("$('#clr').addEventListener");j=s.index("$('#bMenu').addEventListener")
s=s[:i]+"""$('#clr').addEventListener('click',e=>{if(busy)return;const b=e.currentTarget;if(!b.dataset.arm){b.dataset.arm=1;b.textContent='한 번 더 누르면 모두 지움';setTimeout(()=>{delete b.dataset.arm;b.textContent='기록 비우기'},4000);return}delete b.dataset.arm;b.textContent='기록 비우기';convs=[];cur=null;save();render();toast('대화 기록을 지웠습니다')});
{const t=LS('vsai.theme');if(t)document.documentElement.dataset.theme=t}
applySkin();
const openSkins=()=>{Object.values(FONTS).forEach(font);drawSkins();closeDrawers();$('#skD').showModal()};
$('#theme').addEventListener('click',openSkins);$('#bSkin').addEventListener('click',openSkins);
$('#skB').addEventListener('click',e=>{const b=e.target.closest('[data-sk]'),g=e.target.closest('[data-br]');if(b){skin=b.dataset.sk;LS('vsai.skin',skin);applySkin()}else if(g){const v=g.dataset.br,r=document.documentElement;if(v)r.dataset.theme=v;else delete r.dataset.theme;LS('vsai.theme',v)}else return;const y=$('#skD').scrollTop;drawSkins();$('#skD').scrollTop=y;$(b?`#skB [data-sk=${skin}]`:`#skB [data-br="${g.dataset.br}"]`)?.focus({preventScroll:true})});
for(const d of document.querySelectorAll('dialog'))d.addEventListener('click',e=>{if(e.target===d||e.target.closest('[data-close]'))d.close()});
$('#t').addEventListener('focus',()=>openComposer(true));$('#bOpen').addEventListener('click',()=>{const c=$('.composer');openComposer(!c.classList.contains('open'));if(!c.classList.contains('open'))$('#t').blur()});
document.addEventListener('pointerdown',e=>{if(!e.target.closest('.composer')&&!$('#t').value.trim()&&!rsel.length)openComposer(false)});
"""+s[j:]
r("rolebar();$('#t').focus();return}","openComposer(true);rolebar();$('#t').focus();return}")
r("  if(e.target.closest('[data-goroom]'))","""  const rf=e.target.closest('[data-ref]');if(rf){const [k,n]=rf.dataset.ref.split(':').map(Number);const x=conv()?.hist[k]?.refs?.[n-1];if(x)openRaw(x);return}
  const li=e.target.closest('[data-li]');if(li){openRaw(toRef(LISTS[+li.dataset.li]));return}
  const me=e.target.closest('[data-meet]');if(me){if(busy)return;cur=null;rsel=[];setView('room');runRoom(`다음 회의 '${me.dataset.meet}'에서 제가 물어볼 질문 3개를 만들어 줘. 질문마다 왜 지금 물어야 하는지 근거 한 줄을 붙여 줘.`,['lead']);return}
  if(e.target.closest('[data-goroom]'))""")
r("$('#t').value='';$('#t').style.height='';","$('#t').value='';$('#t').style.height='';if(matchMedia('(max-width:860px)').matches){openComposer(false);$('#t').blur()}")
r("const PH=$('#t').placeholder;","const SM=matchMedia('(max-width:860px)').matches;const PH=SM?'무엇이든 물어보세요':$('#t').placeholder;$('#t').placeholder=PH;")
r("'예: @영업 이번 주 접촉할 곳은?'","(SM?'예: @영업 접촉할 곳은?':'예: @영업 이번 주 접촉할 곳은?')")
r("load().catch(e=>{$('#info').textContent='자료를 불러오지 못했습니다: '+e.message});","function boot(){LOADERR='';load().catch(()=>{LOADERR='1';$('#info').textContent='자료를 불러오지 못했습니다';if(!cur&&!view)render(true)})}\nboot();")
r("  const rf=e.target.closest('[data-ref]')","  if(e.target.closest('[data-reload]')){LOADERR='';$('#info').textContent='자료를 불러오는 중';render(true);boot();return}\n  const rf=e.target.closest('[data-ref]')")
open(dst,'w',encoding='utf-8').write(s)
