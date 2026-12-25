"""입체 도식 200종 견본집: python3 -m proposal_studio.std.iso_book <폴더> [테마] [풍] [--pptx]
견본집 PDF(·편집용 PPTX), draw.io 도형 모음(입체도식200.xml), 그림 200장(png/)을 만든다. 내용은 모두 가상이다."""
import json,re,sys
from concurrent.futures import ThreadPoolExecutor
from html import escape
from pathlib import Path
from . import dio as D
from .iso_types import T,GROUP,iso
from .iso_samples import data
CH=[('순서와 성장',(0,1,2,5)),('구조와 관계',(3,4,6,7)),('나눔과 판단',(8,9,10,11)),('사람과 배움',(12,13,14,15)),('자원과 확산',(16,17,18,19))]
SAY={'짧은 순서':'며칠 안에 끝나는 절차나 업무 순서를 보여 줄 때 씁니다. 단계 이름은 짧게 쓰고, 걸리는 시간은 설명 칸에 적습니다.','긴 여정과 일정':'몇 달에 걸친 일정이나 연차별 계획에 씁니다. 이름 칸에 시기를 먼저 적으면 읽는 순서가 분명해집니다.','성장과 발전':'처음보다 나아지는 과정을 보여 줄 때 씁니다. 마지막 단계에는 도달한 모습을 구체적으로 적습니다.','되풀이와 순환':'한 번으로 끝나지 않고 결과를 다음 일에 다시 쓰는 활동에 씁니다. 마지막 항목이 첫 항목으로 이어지는지 확인합니다.','층과 구조':'아래가 받쳐야 위가 서는 관계나 구성 요소를 나눌 때 씁니다. 항목은 위에서 아래 순서로 적습니다.','중심과 둘레':'한 곳을 중심으로 여러 역할이 이어질 때 씁니다. 가운데 이름은 제목 값으로 바꿀 수 있습니다.','견줌과 선택':'두세 가지를 나란히 놓고 차이를 보여 줄 때 씁니다. 견주는 기준을 설명 칸에 같은 순서로 적습니다.','연결과 협력':'떨어진 기관이나 업무가 어떻게 이어지는지 보여 줍니다. 잇는 역할을 맡은 곳을 이름에 적습니다.','나눔과 비율':'전체를 나눈 비율이나 크기를 견줄 때 씁니다. 셋째 칸의 숫자가 그대로 그림의 크기가 됩니다.','묶음과 분류':'여러 가지를 종류별로 나누어 담을 때 씁니다. 순서가 없는 항목에 알맞습니다.','거르기와 모으기':'많은 것에서 골라내거나 흩어진 것을 한곳에 모을 때 씁니다. 단계마다 남는 수를 함께 적으면 좋습니다.','기준과 판정':'무엇을 잘한 것으로 볼지, 언제 도움을 줄지 정한 기준을 보여 줍니다. 판정에 쓰는 숫자를 설명 칸에 적습니다.','안전과 위험 대비':'예상되는 문제와 막는 방법을 보여 줄 때 씁니다. 누가 언제까지 움직이는지를 함께 적습니다.','사람과 역할':'담당자와 팀의 역할을 보여 줍니다. 실제 이름 대신 맡은 일을 적습니다.','수업과 학교':'수업 흐름, 교재, 이수처럼 학교 현장의 내용을 보여 줄 때 씁니다.','디지털과 시스템':'플랫폼 기능, 자료 처리, 화면 구성을 보여 줄 때 씁니다.','자원과 돈':'예산과 물품을 어떻게 나누고 쓰는지 보여 줍니다. 금액은 산출 근거 표와 같은 값을 씁니다.','문제와 해결':'현장의 어려움과 해결 방법을 짝지어 보여 줍니다. 이름에는 문제를, 설명에는 해결 방법을 적습니다.','확산과 성과':'결과가 퍼지는 모습이나 이룬 성과를 보여 줄 때 씁니다. 측정 방법이 있는 숫자만 적습니다.','공간과 배치':'장소와 시간표를 한눈에 보여 줄 때 씁니다. 실제 시설 이름과 수용 인원을 적습니다.'}
def pages():
    from .kit import page,sub,lead
    PG=[]; no={k:i+1 for i,k in enumerate(T)}
    for c,(_,gs) in enumerate(CH,1):
        for j,gi in enumerate(gs,1):
            g=GROUP[gi]; F=[]
            for k in T:
                if T[k]['g']==g: f=iso(k,data(T[k])); F.append((D.REG[re.search(r'DIO:(\w+)',f)[1]][1]+46,k,f))
            m=max(2,-(-sum(x[0] for x in F)//880))
            while 1: # 빈 자리가 고르게 남도록 큰 그림부터 나눠 담는다
                B=[[70 if i==0 else 0,[]] for i in range(m)]
                for x in sorted(F,key=lambda x:-x[0]): b=min(B,key=lambda b:b[0]); b[0]+=x[0]; b[1].append(x)
                if max(b[0] for b in B)<=900: break
                m+=1
            for i,(h,L) in enumerate(B):
                L.sort(key=lambda x:no[x[1]]); gap=max(0,min(60,(900-h)/len(L))); s=lead(SAY[g]) if i==0 else ''
                for _,k,f in L: m_=T[k]; s+=sub(f"{no[k]}. {m_['name']}",f"{k} · 항목 {m_['lo']}"+(f"~{m_['hi']}" if m_['hi']>m_['lo'] else '')+'개'+(' · 숫자 필요' if m_['v'] else ''))+f+f'<div style="height:{gap:.0f}px"></div>'
                PG.append(page(c,f'{j}. {g}',f'{g} ({i+1})',s))
    return PG
def library(out):
    """draw.io 에서 '파일 › 라이브러리 열기'로 여는 도형 모음"""
    L=[]
    for k,m in T.items(): x,h=D.REG[re.search(r'DIO:(\w+)',iso(k,data(m)))[1]]; L.append(dict(xml=x,w=716,h=h,aspect='fixed',title=f"{m['g']} · {m['name']} ({k})"))
    out.write_text('<mxlibrary>'+escape(json.dumps(L,ensure_ascii=False),quote=False)+'</mxlibrary>'); return out.stat().st_size
def main(a):
    run=Path(a[0]).resolve(); q=[x for x in a[1:] if not x.startswith('--')]; tid=q[0] if q else 'lt_sky'; look=q[1] if len(q)>1 else 'flat'; run.mkdir(parents=True,exist_ok=True); D.LOOK[0]=look
    n={g:sum(T[k]['g']==g for k in T) for g in GROUP}
    (run/'book.json').write_text(json.dumps(dict(client='비상교육',project='입체 도식 200종 견본집',title=['입체 도식','200종 견본집'],date='가상 내용',subtitle='개념을 한 장면으로',theme=tid,cover='shelf',chapters=[c for c,_ in CH],modules=['book_iso'],dio_look=look,fig_max=9,guide=False,fig_plan=False,dividers=False,look={f'{j}. {GROUP[g]}':f'{n[GROUP[g]]}종' for _,gs in CH for j,g in enumerate(gs,1)}),ensure_ascii=False))
    (run/'book_iso.py').write_text('from proposal_studio.std.iso_book import pages\nPG=pages()\n')
    from . import make,iso_samples
    print('도형 모음',library(run/'입체도식200.xml')//1024,'KB')
    with ThreadPoolExecutor(2) as ex: f=ex.submit(iso_samples.main,[str(run/'png'),look,tid,'--png']); make.main([str(run)]+[x for x in a if x=='--pptx']); f.result()
if __name__=='__main__': main(sys.argv[1:])
