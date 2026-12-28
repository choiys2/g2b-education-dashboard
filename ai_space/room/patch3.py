# 비서 화면 얹기: python3 patch3.py <원본 index.html> <결과>. 올라가 있는 페이지 위에만 쓴다.
import sys,os
H=os.path.dirname(os.path.abspath(__file__));s=open(sys.argv[1],encoding='utf-8').read()
if 'initDesk' in s: sys.exit('이미 비서 화면이 있습니다')
def r(a,b,n=1):
    global s
    if s.count(a)!=n: sys.exit(f'맞는 자리 {s.count(a)}곳(기대 {n}): {a[:70]}')
    s=s.replace(a,b)
r('테마 7종을 고를 수 있습니다','테마 7종을 고를 수 있습니다. 오늘 탭에서 구글 캘린더 일정과 겹치는 마감을 보고, 방향 탭에서 비전 나침반과 먼저 드리는 제안에 답할 수 있습니다')
R=lambda f:open(os.path.join(H,f),encoding='utf-8').read()
r('</style></head>',R('desk.css')+'</style></head>')
r('<div class="scrim" id="scrim">','<dialog id="evD" aria-labelledby="evH"><div class="dh"><h2 id="evH">구글 캘린더에 넣기</h2><button type="button" class="ghost" data-close>닫기</button></div><div class="db"><form id="evF" novalidate><label>제목<input name="t" maxlength="120" autocomplete="off"></label><label>날짜<input name="d" type="date"></label><label class="ck"><input name="a" type="checkbox">하루 종일</label><div class="two" id="evTm"><label>시작<input name="s" type="time"></label><label>끝<input name="e" type="time"></label></div><p class="er" id="evE" role="alert"></p><button class="send" id="evS">내 캘린더에 저장</button><p class="empty-s" style="padding:8px 0 0">나만의 일정으로 저장합니다. 초대나 메일은 보내지 않습니다.</p></form></div></dialog><div class="scrim" id="scrim">')
r("let B=null,view=''",R('desk.js')+"let B=null,view=''")
r("function nextMeet(){","function nextMeet(){if(CAL.st==='ok'){const n=new Date();return CAL.ev.filter(e=>e.s&&e.s>n).sort((a,b)=>a.s-b.s)[0]}")
r(":'자료 목록')",":TL[t.name]||'자료 목록')",2)
r("function withRefs(n,res,R){","function withRefs(n,res,R){if(TL[n])return res.error?res:{ref:pushRef(R,dref(n,res)),...res};")
r("[쓰기 — 대표가 휴대폰에서","- 일정·회의·언제 할지 묻는 질문은 my_calendar, 방향·우선순위·비전 질문은 direction_board 를 먼저 본다.\n[쓰기 — 대표가 휴대폰에서")
r("- 맨 마지막 줄에 이어서","- 묻지 않았지만 더 중요한 것을 자료에서 찾았으면 끝에 '### 먼저 말씀드릴 것'으로 하나만, 근거 번호와 함께 쓴다. 없으면 쓰지 않는다. 대표가 하지 않기로 한 제안은 되풀이하지 않는다.\n- 맨 마지막 줄에 이어서")
r("- 맡은 일의 관점으로만 답한다.","- 일정은 my_calendar, 방향·비전은 direction_board 로 확인한다.\n- 맡은 일의 관점으로만 답한다.")
r("addEventListener('click',()=>{if(busy)return;rsel=[];setView(view==='room'?'room':'');cur=null;","addEventListener('click',()=>{if(busy)return;rsel=[];tabv='ask';setView(view==='room'?'room':'');cur=null;")
a=s.index('  return `<div class="hero"><div class="eyebrow">VS INSIGHT');b=s.index('</div></div>`}',a)
old=s[a:b+len('</div></div>`}')]
new=old.replace("<em>무엇을</em> 확인할까요?</h2><p>모아 둔 입찰·계약·교사 동향·경쟁사·주간보고·경영계획 자료에서 찾아 답합니다. 근거 번호를 누르면 원문이 열립니다.</p></div>\n  ${nowLists()}","<em>${{today:'오늘',way:'방향',ask:'무엇'}[tabv]}</em>${{today:'부터 볼까요?',way:'을 함께 봅니다',ask:'을 확인할까요?'}[tabv]}</h2></div>${dtabs()}${tabv==='today'?deskToday()+nowLists():tabv==='way'?deskWay():`<p>모아 둔 자료에서 찾아 답합니다. 근거 번호를 누르면 원문이 열립니다.</p>")
if new==old: sys.exit('첫 화면 자리를 찾지 못함')
s=s.replace(old,new[:-len('`}')]+'`}`}')
r("render();chips();loadBoard();","render();chips();loadBoard();initDesk();")
open(sys.argv[2],'w',encoding='utf-8').write(s)
