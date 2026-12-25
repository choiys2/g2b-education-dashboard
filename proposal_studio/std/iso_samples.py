"""입체 도식 견본(가상 내용). python3 -m proposal_studio.std.iso_samples <폴더> [풍] [테마] [아이디 앞글자들...]"""
import json,os,subprocess,sys,tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from . import dio as D, theme as TH
from .iso_types import T,GROUP,iso
A=[('신청','온라인으로 접수','18%'),('확인','자격과 서류 검토','24%'),('편성','반과 강사 배정','30%'),('운영','수업과 질문 응답','16%'),('점검','중간 설문 반영','8%'),('마무리','결과 정리와 환류','4%')]
DATA={'긴 여정과 일정':[('3월 모집','공문과 온라인 안내'),('4월 진단','설문 10문항'),('6월 연수','집합과 원격 병행'),('9월 적용','학교별 수업 1회'),('10월 나눔','사례 발표회'),('12월 정리','결과 보고')],
'성장과 발전':[('알기','개념을 이해'),('해 보기','짝과 함께 연습'),('적용','우리 반 수업에 사용'),('나눔','동료에게 사례 소개'),('이끌기','학교 모임 운영'),('확산','지역으로 넓힘')],
'층과 구조':[('목표','수업이 달라지는 학교'),('과정','기초·심화·실천 과정'),('사람','강사와 상담 인력'),('시스템','신청부터 이수까지 한곳에서'),('기반','보안과 개인정보 보호')],
'중심과 둘레':[('기관','방향과 대상 결정'),('학교','참여 교사 추천'),('강사','수업과 피드백'),('운영팀','일정과 문의 관리'),('연구진','효과 분석'),('지역','장소와 자원 연결')]}
DATA['기준과 판정']=[('잘함','출석 90% 이상'),('보통','출석 80% 이상'),('살핌','결석 2회'),('도움','보강 미참여'),('다시','기준 재확인'),('면제','사유 확인')]
DATA['안전과 위험 대비']=[('예방','사전 교육과 점검'),('감지','신호를 매일 확인'),('대응','30분 안에 연락'),('복구','대체 수업 제공'),('개선','원인 기록과 공유'),('훈련','분기마다 연습')]
DATA['사람과 역할']=[('기획','계획과 보고'),('교육','강사와 과정 관리'),('운영','신청과 이수 처리'),('기술','접속과 장비 지원'),('상담','문의와 고충 해결'),('평가','설문과 효과 분석')]
DATA['수업과 학교']=[('생각 열기','사진 보고 말하기'),('함께 읽기','두 쪽을 짝과 읽기'),('토의','질문 하나 고르기'),('쓰기','한 문단으로 정리'),('나눔','교실 벽에 전시'),('돌아보기','다음 질문 적기')]
DATA['디지털과 시스템']=[('신청','한 화면에서 접수'),('학습','영상과 확인 문항'),('소통','질문과 답변 알림'),('분석','참여 기록 집계'),('보안','접근 권한 관리'),('이수','증명서 발급')]
DATA['자원과 돈']=[('강사료','시간당 기준 적용'),('교재비','인쇄와 배송'),('운영비','장소와 안내'),('시스템','접속과 유지 관리'),('예비비','돌발 상황 대비'),('평가비','설문과 보고')]
DATA['문제와 해결']=[('정보 부족','안내 창구를 하나로'),('시간 부족','15분 단위로 나눔'),('자료 부족','공용 자료실 제공'),('이탈','2주 안에 먼저 연락'),('격차','수준별 보강 운영'),('비용','공동 구매로 절감')]
DATA['확산과 성과']=[('시범 학교','10곳 운영','10곳'),('거점 학교','30곳으로 확대','30곳'),('지역 모임','교사 200명 참여','200명'),('자료 공유','수업안 120편','120편'),('전국 확산','결과 공개','전국')]
DATA['공간과 배치']=[('본관','접수와 안내'),('강당','전체 모임'),('운동장','체험 활동'),('별관','모둠 토의'),('쉼터','휴식과 교류'),('주차장','이동 안내')]
DATA['견줌과 선택']=[('집합 연수','얼굴을 보고 바로 묻기','40%'),('원격 연수','시간과 장소가 자유','60%'),('혼합 연수','두 방식의 좋은 점','75%'),('현장 방문','학교에서 함께 수업','30%'),('자율 모임','교사끼리 주제 선택','20%')]
DATA['연결과 협력']=[('교육청','방향과 대상 결정'),('학교','참여 교사 추천'),('연수원','과정과 운영 총괄'),('대학','강의와 효과 분석'),('연구회','수업 사례 공유'),('지역','장소와 자원 연결')]
DATA['나눔과 비율']=[('기초','개념과 도구 익히기','35%'),('심화','사례로 깊이 보기','25%'),('실천','우리 반에 적용','20%'),('나눔','결과 발표와 피드백','12%'),('진단','시작과 끝 설문','8%'),('정리','기록과 보고','5%')]
DATA['묶음과 분류']=[('수업안','단원별 활동','40편'),('영상','10분 안팎 강의','30편'),('활동지','바로 쓰는 서식','60종'),('평가 자료','관찰 기준표','20종'),('안내문','가정과 학교용','12종'),('사례집','교실 실천 기록','5권')]
DATA['거르기와 모으기']=[('추천과 공모','60명이 지원'),('서류 확인','경력과 자료로 40명'),('시연 심사','5분 수업으로 24명'),('위촉','기관 승인 뒤 20명'),('사전 연수','기준 맞추기 2시간'),('배치','과정별로 나눔')]
PER={'handover':[('운영 기록','회차별 결과와 사진'),('자료 원본','교재와 영상 파일'),('이수 자료','명단과 증명 내역'),('개선 의견','다음 해 바꿀 것')],'datalife':[('수집','꼭 필요한 칸만'),('보관','암호를 걸어 저장'),('이용','담당자만 열람'),('점검','달마다 기록 확인'),('파기','끝나고 30일 안에')],'filmstrip':[('원고','핵심 질문 정하기'),('촬영','교실에서 하루'),('편집','10분 안팎으로'),('검수','교사 두 명 확인'),('게시','자막과 함께 공개')],'deskstairs':[('1차 전화 상담','그 자리에서 답함'),('2차 담당자','당일 안에 회신'),('3차 책임자','이틀 안에 해결')],'passport':[('사전 진단','설문을 마침'),('집합 연수','이틀 참여'),('수업 적용','우리 반에서 실천'),('사례 나눔','결과를 발표'),('이수','증명서 받음')],
'beforeafter':[('지금','자료가 학교마다 흩어짐'),('1년 뒤','한곳에서 찾고 함께 씀')],'cliffs':[('지금','참여 교사 40%'),('목표','참여 교사 70%')]}
def data(m,n=None): n=n or min(m['hi'],max(m['lo'],5 if m['hi']>=5 else m['hi'])); return (PER.get(m['id']) or DATA.get(m['g'],A))[:n]
def page(ids,cache,look='flat',tid='sky',n=None):
    D.LOOK[0]=look; h=''.join(f'<div id="{k}">{iso(k,data(T[k],n and min(T[k]["hi"],max(T[k]["lo"],n))))}</div>' for k in ids)
    return TH.recolor(D.fill('<!doctype html><meta charset="utf-8"><style>body{margin:0;font-family:"Nanum Gothic",sans-serif;background:#fff}div{width:716px;padding:10px 12px}</style>'+h,cache),tid)
JS="const {chromium}=require('/opt/node22/lib/node_modules/playwright');(async()=>{const [,f,o,B]=process.argv;const b=await chromium.launch(),p=await b.newPage({viewport:{width:760,height:900},deviceScaleFactor:B?2.5:1});await p.goto('file://'+f);if(B)await p.addStyleTag({content:'body{background:transparent!important}'});for(const d of await p.$$('div[id]'))await d.screenshot({path:o+'/'+await d.getAttribute('id')+'.png',omitBackground:!!B});await b.close()})()"
def main(a):
    big='--png' in a; a=[x for x in a if x!='--png'] # --png: 한글·파워포인트에 바로 넣는 투명 바탕 큰 그림
    out=Path(a[0]).resolve(); out.mkdir(parents=True,exist_ok=True); look=a[1] if len(a)>1 else 'flat'; tid=a[2] if len(a)>2 else 'sky'; n=int(os.environ.get('ISO_N','0')) or None
    ids=[k for k in T if len(a)<4 or k in a[3:] or T[k]['g'] in a[3:]]; ch=[c for c in (ids[i::4] for i in range(4)) if c]
    with tempfile.TemporaryDirectory() as t:
        P=[]
        for i,c in enumerate(ch): p=Path(t)/f'{i}.html'; P.append((p,c))
        def one(q):
            r=subprocess.run([sys.executable,'-c',f"import sys;sys.path.insert(0,{str(Path(__file__).parents[2])!r});from pathlib import Path;from proposal_studio.std.iso_samples import page;Path({str(q[0])!r}).write_text(page({q[1]!r},{str(q[0])+'c'!r},{look!r},{tid!r},{n!r}))"],capture_output=True,text=True)
            if r.returncode: raise SystemExit(r.stderr[-1500:])
            subprocess.run(['node','-e',JS,str(q[0]),str(out),'1' if big else ''],check=True)
        with ThreadPoolExecutor(4) as ex: list(ex.map(one,P))
    print(len(ids),'종'); return ids
if __name__=='__main__': main(sys.argv[1:])
