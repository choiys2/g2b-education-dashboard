"""테마·표지 고르기판. python3 -m proposal_studio.std.samples <출력 폴더>
결과: samples.pdf + th_*.jpg(테마) + cv_*.jpg(표지). 글은 모두 가상 견본이다."""
import sys,subprocess
from pathlib import Path
from . import theme as t,kit
from .figs import *
from .kit import *
OUT=Path(sys.argv[1]); OUT.mkdir(parents=True,exist_ok=True)
t.RING_LABELS[:]=['첫 발령','첫 담임','첫 연구수업','학년 부장','수업 나눔','후배의 멘토']
A=('가상교육청',['~2027 교원 역량강화','수업혁신','직무연수'],'2027. 1.',kit.V,kit.VS,'기술제안서','paper',['제안개요','제안업체 일반','수행부문','관리부문'])
def cov(a,b,sc='paper'): x=list(A); x[6]=sc; return f'<div style="position:relative;width:794px;height:1122px;overflow:hidden;background:#fff">{t.cover_html(a,b,*x)}</div>'
def sc(h,k,w=794,H=1122): return f'<div style="width:{w*k:.0f}px;height:{H*k:.0f}px;overflow:hidden;box-shadow:0 2px 9px #0003"><div style="zoom:{k}">{h}</div></div>'
BODY='<div style="position:relative;width:794px;height:1122px;background:#fff;overflow:hidden">'+HEXG+'<div class="rn">Ⅰ</div><div class="ct">제안개요</div><div class="rb">2027 수업혁신 직무연수</div><div style="position:absolute;left:38px;top:122px;width:716px"><div class="sec">1. 제안의 특징</div>'+band('추진 단계와 하루 시간표')+chev([('준비',['현장 점검','강사 협의']),('운영',['분반 실습','매일 보고']),('확산',['결과 정리','자료 제공'])])+timetable([('1일차','7시간'),('2일차','8시간'),('3일차','6시간')],['09','10','11','13','14','15'],[(0,0,1,['개회'],GRAY),(0,1,2,['수업 읽기'],NAVY),(0,3,3,['단원 다시 짜기'],MID),(1,0,3,['수업 만들기'],BLUE),(1,3,3,['동료 검토'],NAVY),(2,0,3,['현장 방문'],TEAL),(2,3,2,['나눔'],MID),(2,5,1,['폐회'],GRAY)],h=36)+sub('성과 목표')+stairs([('반응','설문','4.5점'),('배움','자기점검','80%'),('산출','계획서','전원'),('적용','학교 기록','90%')])+tbl(['구분','하는 일','담당'],[['과정','차시 운영안 개발','과정팀'],['현장','시설과 안전','현장팀'],['성과','이수와 보고','성과팀']],[20,55,25],lab=1)+key(['견본 문장입니다. 색은 <b>테마에 따라 함께 바뀝니다.</b>'])+'</div></div>'
def body(a):
    b=BODY
    for q in ('h1','ln','gb','hz','hy'): b=b.replace(f'id="{q}"',f'id="{q}{a}"').replace(f'url(#{q})',f'url(#{q}{a})')
    css='\n'.join(l for l in kit.CSS.split('\n') if not l.lstrip().startswith(('@','body','html','*',':root')))
    return f'<style>.T_{a}{{{t.recolor(css,a)}}}</style><div class="T_{a}">{t.recolor(b,a)}</div>'
C=[('tb_orange','rings','paper'),('tb_green','books','paper'),('tb_mint','beam','paper'),('tb_crimson','beam','paper'),('bk_teal','folio','paper'),('bk_amber','folio','books'),('bk_kraft','planes','paper'),('bk_lime','lid','paper'),('bk_indigo','box','paper'),('bk_red','box','books'),('sky','lid','books'),('forest','rings','paper'),('violet','books','paper'),('royal','folio','beam'),('ribbon','box','rings'),('ink','lid','beam'),('teal','beam','paper'),('coral','folio','books'),('lt_sky','call','paper'),('lt_mint','tiles','paper'),('lt_peach','bubble','paper'),('lt_lilac','shelf','paper')]
W=1500
def pg(title,sub,b): return f'<section style="width:{W}px;height:940px;padding:44px 50px 0;box-sizing:border-box;background:#fff;page-break-after:always;position:relative"><div style="font-size:30px;font-weight:800;color:#1b2430">{title}</div><div style="font-size:15px;color:#59636e;margin:6px 0 20px">{sub}</div>{b}</section>'
h=''
for k in range(0,len(C),6):
    cells=''.join(f'<div><div class="shot" data-n="th_{a}" style="display:flex;gap:10px">{sc(cov(a,b,s),.29)}{sc(body(a),.29)}</div><div style="margin-top:9px;font-size:15.5px;font-weight:800">{k+i+1}. {t.THEMES[a]["name"]} <span style="font-weight:400;color:#59636e;font-size:13px">{t.THEMES[a]["src"]}</span></div><div style="font-size:12.5px;color:#59636e">theme: {a} · cover: {b}{" · scene: "+s if b in t.TB.NAMES and b!="planes" else ""}</div></div>' for i,(a,b,s) in enumerate(C[k:k+6]))
    h+=pg(f'테마 고르기 {k//6+1} / {-(-len(C)//6)}','왼쪽은 표지, 오른쪽은 같은 테마를 입힌 본문입니다. 표지 구성과 테마는 따로 고를 수 있습니다.',f'<div style="display:grid;grid-template-columns:repeat(3,1fr);gap:34px 6px">{cells}</div>')
V_=[('rings','tb_orange'),('beam','tb_crimson'),('books','tb_green'),('box','bk_indigo'),('folio','bk_teal'),('lid','bk_lime'),('planes','bk_kraft'),('paper','sky'),('grid','violet'),('arc','royal'),('flow','teal'),('call','lt_sky'),('tiles','lt_mint'),('bubble','lt_peach'),('shelf','lt_lilac')]
cells=lambda q: ''.join(f'<div><div class="shot" data-n="cv_{b}" style="width:226px">{sc(cov(a,b),.285)}</div><div style="font-size:15px;font-weight:800;margin-top:8px">{t.COVERS[b]}</div><div style="font-size:12.5px;color:#59636e">cover: {b}</div></div>' for b,a in q)
for q in range(0,len(V_),12): h+=pg(f'표지 구성 {len(V_)}종','어느 테마와도 짝을 지을 수 있습니다. box·folio·lid 는 그림 창 안의 장면(scene: paper, books, rings, beam)도 바꿉니다.',f'<div style="display:grid;grid-template-columns:repeat(6,1fr);gap:24px 6px">{cells(V_[q:q+12])}</div>')
(OUT/'samples.html').write_text('<!doctype html><meta charset=utf-8><link rel=stylesheet href="https://fonts.googleapis.com/css2?family=Black+Han+Sans&family=Nanum+Gothic:wght@400;700;800&family=Nanum+Myeongjo:wght@400;700&family=Noto+Sans+KR:wght@500;700;900&display=block"><style>'+kit.CSS+'@page{size:1500px 940px;margin:0}</style><body style="margin:0;font-family:\'Nanum Gothic\'">'+HEXG.replace('class="art"','style="position:absolute;width:0;height:0"')+h)

subprocess.run(['node',str(Path(__file__).with_name('samples.cjs')),str(OUT)],check=True,timeout=100)
