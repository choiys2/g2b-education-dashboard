"""입체 도식(200종에서 시작해 제안서마다 조금씩 더한다). 개념 20갈래. 모두 같은 자료를 받는다: 항목 목록 [(이름, 설명, 값)] 과 제목.
from proposal_studio.std.iso_types import iso   →   iso('stones',[('신청','온라인'),('확인','3일 안')])
말로 찾기: python3 -m proposal_studio.std.iso_types "여러 기관이 힘을 모아 잇는다" """
import hashlib,json,math,re,sys
from .iso import *
from .iso import _L,_tw
T={}; GROUP=[]; _g=['']
def grp(n): GROUP.append(n); _g[0]=n
def t(id,name,kw,lo=3,hi=6,v=0):
    """v=1 이면 값(셋째 칸)이 있어야 하는 도식"""
    def d(f): assert id not in T,id; T[id]=dict(id=id,name=name,g=_g[0],kw=kw,lo=lo,hi=hi,v=v,f=f); return f
    return d
def iso(id,items,title=''):
    """도식 하나. 항목 수가 맞지 않으면 어떤 수가 되는지 알려 준다"""
    m=T[id]; it=[It(a) for a in items]; n=len(it)
    if not m['lo']<=n<=m['hi']: raise ValueError(f"{id}({m['name']})는 항목 {m['lo']}~{m['hi']}개일 때 씁니다. 지금 {n}개")
    if m['v'] and not sum(i.f for i in it)>0: raise ValueError(f"{id}({m['name']})는 셋째 칸에 숫자가 있어야 합니다")
    from .figs import USED
    USED[id]=USED.get(id,0)+1; return m['f'](it,title)
C=lambda i:C6[i%6]
def go(s,x,y=0,z=0,l=20,w=16,c='#9fb2c4',h=4): s.flat(mv(arrowp(l,w),-l/2),x,y,z,h,c)
def ring(n,r,ry=None,a0=90): return [(358+r*math.cos(math.radians(a0-360*i/n)),(ry or r)*math.sin(math.radians(a0-360*i/n))) for i in range(n)]

grp('짧은 순서')
@t('stones','징검다리','차근차근 건너기 순서 단계 절차')
def _(it,ti):
    s=Sc(); n=len(it); s.new(200).water(358,0,708,104)
    for i,x in enumerate(X(n)): y=16 if i%2 else -16; s.new(y).cyl(x,y,0,34,13,ST,tc='#dfe6ec'); s.num(i+1,x,y,15,C(0),22)
    s.new(-60).person(X(n)[-1]+22,14 if n%2==0 else -18,13,.72,CO); return s.cols(it)
@t('steps','오름 계단','한 칸씩 오르기 단계 향상 절차')
def _(it,ti):
    s=Sc(); n=len(it); w=640/n
    for i,x in enumerate(X(n,38)): s.new(-i).box(x,0,0,w,70,20+20*i,C(i)); s.num(i+1,x,-35.5,10+10*i,NAVY,22)
    s.new(-50).person(X(n,38)[-1],8,20*n,.8,NAVY); s.flag(X(n,38)[-1]+26,8,20*n,46,CO); return s.cols(it,X(n,38))
@t('domino','도미노','하나가 다음을 움직이는 연쇄 효과 이어짐')
def _(it,ti):
    s=Sc(); n=len(it); s.new(90).box(358,0,-8,700,84,8,'#dbe6ee')
    for i,x in enumerate(X(n)):
        a=max(0,34-i*13); s.new(-i).up(rot(mv(rect(15,84),0,42),-a),x-18,-22,0,C(i),46,0); u,v=rot([(0,62)],-a)[0]; s.num(i+1,x-18+u+12,-10,v+12,NAVY,20)
    s.new(-99).ball(X(n)[0]-60,-10,17,17,CO); return s.cols(it)
@t('train','기차 칸','앞에서 끌고 뒤가 따라가는 순서 연결 운행',3,5)
def _(it,ti):
    s=Sc(); n=len(it); w=690/n; s.new(50)
    for y in (12,-12): s.box(358,y,0,712,3,3,ST)
    [s.box(12+i*22,0,-2,6,44,2,WD2) for i in range(33)]
    for i,x in enumerate(X(n)):
        l=w-22; s.new(-1)
        if i<n-1: s.box(x+w/2,0,12,26,5,4,INK)
        s.box(x,0,10,l,38,36,C(i)); [s.cur.append(([(s.P(x+u,-20,9)[0]+a,s.P(x+u,-20,9)[1]+b) for a,b in ngon(r,22)],q,None,.3)) for u in (-l*.32,l*.32) for r,q in ((9,INK),(4,'#cfd8e0'))]
        if i==n-1: s.lathe([(6,0),(6,12),(9,18)],x+l*.3,0,46,NAVY); s.ball(x+l*.24,0,78,7,'#dfe8ef'); s.ball(x+l*.1,0,88,9,'#dfe8ef')
        s.num(i+1,x,-20,28,NAVY,22)
    return s.cols(it)
@t('beltbox','상자 컨베이어','공정 생산 처리 흐름 작업 순서')
def _(it,ti):
    s=Sc(); n=len(it); s.new(80).prism(rrect(706,64,32),358,0,0,14,'#6b7887',tc='#8794a1'); [s.box(358+a,b,-16,8,8,16,ST) for a in (-300,-100,100,300) for b in (-20,)]
    for i,x in enumerate(X(n)): s.new(0).box(x,0,14,44,44,38,[WD,YL,SKY,GR,CO,TEAL][i],35); s.num(i+1,x+4,-30,32,NAVY,20); (go(s.new(5),x+W/n/2,0,14,24,20,YL,3) if i<n-1 else 0)
    return s.cols(it)
@t('chevron3','두꺼운 화살 블록','앞으로 나아가는 단계 진행 절차')
def _(it,ti):
    s=Sc(); n=len(it); w=700/n
    for i in range(n-1,-1,-1): x=4+i*w; s.new(-i).flat([(0,-34),(w-26,-34),(w-4,0),(w-26,34),(0,34),(22,0)],x,0,0,20,C(i)); s.text(it[i].v or f'{i+1}단계',x+w/2+4,2,20,w-60,13,1,'#ffffff' if dk(C(i)) else INK)
    return s.cols(it)
@t('pipeline','배관과 밸브','막힘없이 흐르는 처리 전달 공급')
def _(it,ti):
    s=Sc(); n=len(it); s.new(9).tube([(4,0,24),(712,0,24)],SKY,17)
    for i,x in enumerate(X(n)):
        s.new(-1).cyl(x,0,0,25,46,C(i)); s.face([(x+a,b,46.2) for a,b in ngon(19)],WA); s.cyl(x-26,0,14,3.5,20,ST) if 0 else None; s.num(i+1,x,-25,22,NAVY,20)
        if i<n-1: u=x+W/n/2; s.new(-2).rod((u,0,30),(u,0,48),ST,4); s.prism(rot(gearp(12,6,.7),10),u,0,47,4,CO)
    return s.cols(it)
@t('hurdles','허들 달리기','고비를 하나씩 넘는 과정 도전 관문')
def _(it,ti):
    s=Sc(); n=len(it); s.new(80).box(358,0,-6,706,80,6,'#e58d6d'); [s.line([(8,y,.3),(708,y,.3)],'#ffffff',1.6) for y in (-13,13)]
    for i,x in enumerate(X(n)): s.new(-1); [s.rod((x+14,y,0),(x+14,y,28+4*i),ST,4) for y in (26,-26)]; s.face([(x+14,26,28+4*i),(x+14,-26,28+4*i),(x+14,-26,17+4*i),(x+14,26,17+4*i)],C(i),(-1,0,0)); s.up(rect_z(40,13),x+8,-20,20+3*i,C(i),4,-52); s.num(i+1,x-14,-22,6,NAVY,19)
    s.new(-30).person(X(n)[0]-38,-4,0,.8,BLUE); return s.cols(it)
@t('cardrow','세운 안내판','차례로 보는 안내 설명 순서 공지')
def _(it,ti):
    s=Sc(); n=len(it); w=min(104,W/n-26)
    for i,x in enumerate(X(n)): s.new(-i).shadow(x+4,8,w*.55,16); s.up(mv(rrect(w,70,8),0,37),x,0,0,C(i),8,-20); s.on(mv(rrect(w-14,42,5),0,30),'#ffffff'); s.new(-i-1); s.text(it[i].v or f'{i+1}',x,-6,30,w-24,22 if not it[i].v else 13,1,C(i) if dk(C(i)) else INK); [s.rod((x-w*.3+j*w*.2,-4,66),(x-w*.3+j*w*.2,-4,76),ST,2.4) for j in range(4)]
    return s.cols(it)
@t('gearrow','맞물린 톱니','함께 돌아가는 순서 연동 협업')
def _(it,ti):
    s=Sc(); n=len(it); r=min(80,W/n*.53); q=[358+(i-(n-1)/2)*r*1.84 for i in range(n)]
    for i,x in enumerate(q): s.new(0 if i%2 else -1).fgear(x,0,0,r,C(i),14,12,15*(i%2)); s.num(i+1,x,-r*.62,15,NAVY,20)
    return s.cols(it,q)

grp('긴 여정과 일정')
@t('trail3','산길 오르기','정상 목표 향해 오르는 여정 도전 중장기')
def _(it,ti):
    s=Sc(); n=len(it); s.new(50).mount(358,0,0,148,190,'#8cc48a'); s.new(60).mount(450,60,0,84,100,'#a9d3a5',0); s.mount(262,60,0,78,84,'#a9d3a5',0); P=[]
    for i in range(n): k=i/(n-1); z=10+172*k; w=(1-k)*102; x=358+(w if i%2 else -w)*.72; P.append((x,-90*(1-k)-8,z*.92))
    s.new(-5).line([p for p in curve(P,8)],'#fff4dc',7); s.line(curve(P,8),WD,1.6)
    for i,p in enumerate(P): s.new(-9-i).flag(*p,34,C(i),20) if i==n-1 else s.new(-9-i).pin(*p,.72,C(i))
    return s.sides(it,[(a,b,c+18) for a,b,c in P])
@t('road3','굽은 도로와 표지','몇 달에 걸친 추진 일정 로드맵 여정')
def _(it,ti):
    s=Sc(); n=len(it); q=X(n); P=[(0,0)]+[(x,40 if i%2 else -40) for i,x in enumerate(q)]+[(716,0)]; c=curve(P,8); s.new(99).flat(strip(c,38),0,0,0,6,'#5f6d7b'); [s.line([(*c[j],6.4),(*c[j+1],6.4)],'#ffffff',2) for j in range(0,len(c)-1,2)]
    for i,x in enumerate(q): y=P[i+1][1]; s.new(y-1).pin(x,y,6,1.05,C(i)); s.text(i+1,x,y,6+27*1.05,14,11,1,INK)
    s.new(-30).tree(q[0]+56,48,0,.6) if n<6 else None; s.new(60).tree(q[-1]-60,64,0,.7); return s.cols(it)
@t('islands','섬 항해','목적지를 거쳐 가는 여정 단계 탐험')
def _(it,ti):
    s=Sc(); n=len(it); s.new(200).water(358,0,714,150); q=X(n); Y=[26 if i%2 else -22 for i in range(n)]
    s.new(150); c=curve([(x,y) for x,y in zip(q,Y)],10); [s.line([(*c[j],.5),(*c[j+1],.5)],'#ffffff',2.4) for j in range(0,len(c)-1,2)]
    for i,x in enumerate(q): s.new(Y[i]).prism(ngon(36,11,26),x,Y[i],0,8,'#f0d9a0',.86); s.prism(ngon(27,11,18),x,Y[i],8,7,GD,.85); s.tree(x-12,Y[i]+4,14,.62,kind=i%2) if i<n-1 else s.flag(x-10,Y[i],14,44,CO); s.num(i+1,x+11,Y[i]-8,18,NAVY,18)
    s.new(-60).ship((q[0]+q[1])/2,-44,0,.62); return s.cols(it)
@t('stations','역과 역 사이','구간마다 도착하는 일정 보고 시점',3,5)
def _(it,ti):
    s=Sc(); n=len(it); s.new(70); [s.box(12+i*22,-26,-2,6,34,2,WD2) for i in range(33)]; [s.box(358,y,0,712,3,3,ST) for y in (-16,-36)]
    for i,x in enumerate(X(n)): s.new(30).box(x,20,0,W/n-26,38,8,'#dfe5ea'); s.house(x-14,24,8,.95,CR,C(i)); s.new(10).person(x+34,10,8,.55,C(i+1)); s.num(i+1,x+8,0,10,NAVY,18)
    s.new(-30).bus(X(n)[0]+W/n/2,-26,2,74,BLUE); return s.cols(it)
@t('launch','발사와 궤도','준비에서 도약까지 확장 출범')
def _(it,ti):
    s=Sc(); n=len(it); q=X(n); Z=[0+(i/(n-1))**1.5*118 for i in range(n)]; s.new(50).line(curve([(x,0,z+22) for x,z in zip(q,Z)],8),'#bcd3e4',5); s.new(40).box(q[0],0,-8,96,60,8,ST); s.rod((q[0]-34,6,0),(q[0]-34,6,70),CO,6); s.rocket(q[0]-4,-4,0,.95)
    for i in range(1,n): r=17+i*1.5; s.new(-i).ball(q[i],0,Z[i]+22,r,C(i)); (s.tube([(q[i]+(r+11)*math.cos(math.radians(a)),0,Z[i]+22+7*math.sin(math.radians(a))+(a-270)*.03) for a in range(190,351,16)],YL,3.4) if i==n-1 else 0); s.num(i+1,q[i],-2,Z[i]+22,NAVY,19)
    [s.new(60).up(star(5),x,0,z,YL,1,0) for x,z in ((q[0]+70,130),(q[1]+40,150),(q[0]+130,90))]; return s.cols(it)
@t('boardgame','말판','칸을 따라 나아가는 진행 규칙 여정')
def _(it,ti):
    s=Sc(); n=len(it); m=n*3; st=690/m; k=0
    for j in range(m): x=14+st*(j+.5); y=22*math.sin(j*1.05); on=j%3==1; s.new(y).flat(rrect(st-4,40,6),x,y,0,12 if on else 7,C(j//3) if on else '#e4ebf1'); (s.num(j//3+1,x,y,12.5,NAVY,18) if on else 0)
    s.new(-40).lathe([(11,0),(11,4),(5,12),(4,24)],14+st*4.5,22*math.sin(4*1.05),7,CO); s.ball(14+st*4.5,22*math.sin(4*1.05),38,9,CO); s.new(-41).box(14+st*2.6,-46,0,22,22,20,CR,30); [s.face([(14+st*2.6+a+u,-46+b+v,20.3) for u,v in ngon(2.2,10)],INK,raw=1) for a,b in ((-5,0),(0,0),(5,0))]; return s.cols(it)
@t('runway','활주로 이륙','속도를 붙여 떠오르는 출발 준비 도약')
def _(it,ti):
    s=Sc(); n=len(it); s.new(90).box(358,0,-6,712,70,6,'#66737f'); [s.box(30+i*60,0,0,32,5,.6,WH) for i in range(12)]; q=X(n)
    for i,x in enumerate(q): s.new(30).cyl(x,30,0,5,8,C(i)); s.num(i+1,x,-24,1,C(0),20)
    P=[(-52,-2),(-60,24),(-48,24),(-36,8),(38,8),(56,1),(40,-7),(-34,-8)]
    for k,(x,z,a) in enumerate(((q[0]+18,16,0),(q[-1]-20,84,16))): s.new(-9-k).up(rot(P,a),x,6,z,WH,10,0,fc='#e8f1f8'); s.up(rot([(-14,2),(12,2),(-16,-26 if k else -20),(-26,-26 if k else -20)],a),x,-6,z,BLUE,3,0); s.on([rot([(30-i*9,3)],a)[0] for i in range(1)]+[rot([(24,3)],a)[0],rot([(27,6)],a)[0]],NAVY)
    s.new(80).cloud(q[-1]+34,40,96,.6); s.cloud(q[-1]-130,44,104,.45); return s.cols(it)
@t('river','강물 따라 바다로','작은 시작이 모여 커지는 흐름 확장')
def _(it,ti):
    s=Sc(); n=len(it); c=curve([(40,40)]+[(x,(26 if i%2 else -26)) for i,x in enumerate(X(n))]+[(716,0)],8); L,R=[],[]
    for i,(x,y) in enumerate(c): w=4+34*(i/len(c))**1.2; L.append((x,y-w)); R.append((x,y+w))
    s.new(98).flat(rrect(712,150,20),358,0,-9,8,GD); s.new(97).flat(L+R[::-1],0,0,-2,3,WA); s.new(90).mount(40,50,0,48,66); 
    for i,x in enumerate(X(n)): y=26 if i%2 else -26; s.new(-1).ship(x,y,1,.34+.07*i,C(i)); s.new(50-i).tree(x+(30 if i<n-1 else -44),58,0,.55,kind=i%2)
    return s.cols(it)
@t('signposts','이정표 길','지점마다 확인하는 안내 방향 중간 점검')
def _(it,ti):
    s=Sc(); n=len(it); s.new(90).box(358,0,-5,712,56,5,'#e9dcc0'); w=min(100,W/n-20)
    for i,x in enumerate(X(n)): s.new(0).rod((x-w*.3,8,0),(x-w*.3,8,66),WD2,6); s.up([(-w/2,0),(w/2-14,0),(w/2,13),(w/2-14,26),(-w/2,26)],x,2,36,C(i),6,0); s.text(it[i].v or f'{i+1}번째',x-4,0,49,w-20,12.5,1,'#ffffff' if dk(C(i)) else INK); s.new(20).tree(x+w*.36,22,0,.42) if i%2 else None
    return s.cols(it)
@t('calblocks','탁상 달력','달마다 할 일 연간 일정 시기')
def _(it,ti):
    s=Sc(); n=len(it); w=min(84,W/n-24)
    for i,x in enumerate(X(n)): s.new(-i).box(x,0,0,w,40,5,WD); s.up(mv(rrect(w,64,5),0,34),x,0,4,C(i),18,-16); s.on(mv(rect(w-8,40),0,24),'#ffffff'); s.new(-i-1); s.text(it[i].v or f'{i+3}월',x+2,-8,60,w,12.5,1,'#ffffff' if dk(C(i)) else INK); s.F and [s.on(mv(rect(6,5),-w*.3+j*w*.15,36-10*k),C(i) if (j+k*5)%7==i else '#dbe4ec') for j in range(5) for k in range(3)]
    return s.cols(it)

grp('성장과 발전')
@t('sprouts','새싹에서 나무로','자라나는 성장 역량 발전 육성')
def _(it,ti):
    s=Sc(); n=len(it)
    for i,x in enumerate(X(n)): s.new(0).shadow(x,0,34,18); s.pot(x,0,0,1,C(i)) if i<n-1 else s.prism(ngon(34,14,22),x,0,0,6,GD,.9); s.sprout(x,0,21,.8+.18*i,i+1) if i<n-1 else s.tree(x,0,6,1.45)
    return s.cols(it)
@t('blocktower','쌓이는 블록','하나씩 더해 높아지는 누적 축적 성과')
def _(it,ti):
    s=Sc(); n=len(it); h=22
    for i,x in enumerate(X(n)): s.new(0); [s.box(x,0,j*h,42,42,h-1.5,C(j),32+(j%2)*6) for j in range(i+1)]
    return s.cols(it)
@t('balloonrise','떠오르는 풍선','높이 올라가는 기대 만족도 상승')
def _(it,ti):
    s=Sc(); n=len(it)
    for i,x in enumerate(X(n)): z=12+i*17; s.new(0).shadow(x,0,16,8); s.line([(x,0,z),(x,0,2)],'#9aa8b5',1.2); s.balloon(x,0,z,.72+.07*i,C(i)); s.num(i+1,x,-2,z+68*(.72+.07*i),NAVY,19)
    return s.cols(it)
@t('pencils','키 크는 연필','배움이 길어지는 학습량 누적 수준')
def _(it,ti):
    s=Sc(); n=len(it)
    for i,x in enumerate(X(n)): h=34+22*i; s.new(0).lathe([(13,0),(13,8)],x,0,0,'#ff9aa8'); s.lathe([(13.5,8),(13.5,14)],x,0,0,ST); s.prism(ngon(13,6),x,0,14,h,C(i)); s.prism(ngon(13,6),x,0,14+h,17,'#f7d9b8',.3); s.prism(ngon(3.9,6),x,0,31+h,7,INK,0)
    return s.cols(it)
@t('bookstack','책 위에 선 사람','읽을수록 높아지는 독서 학습 단계')
def _(it,ti):
    s=Sc(); n=len(it)
    for i,x in enumerate(X(n)): s.new(0); [s.book(x+(-1)**j*2,0,j*12,58,40,11.5,C(j+i),14+(-1)**j*7) for j in range(i+1)]; s.person(x,0,12*(i+1),.68,C(i+3))
    return s.cols(it)
@t('cylrise','원기둥 상승','단계별 목표치 성과 수준 향상')
def _(it,ti):
    s=Sc(); n=len(it)
    for i,x in enumerate(X(n)): h=20+24*i; s.new(0).cyl(x,0,0,32,h,C(i)); s.text(it[i].v or i+1,x,0,h,60,14,1,'#ffffff' if dk(C(i)) else INK); (s.new(-1).trophy(x,6,h,.62) if i==n-1 and not it[i].v else 0)
    return s.cols(it)
@t('rockets','높이 다른 로켓','도약 빠른 성장 확대 단계')
def _(it,ti):
    s=Sc(); n=len(it)
    for i,x in enumerate(X(n)): z=8+20*i; s.new(0).shadow(x,0,18,9); (s.fire(x,-6,z+6,.8+.12*i),s.ball(x-12,0,6,7,'#e3eaf0'),s.ball(x+12,0,7,8,'#e3eaf0')) if i else None; s.rocket(x,0,z if i else 0,.78,C(i))
    return s.cols(it)
@t('ladder3','구름까지 사다리','아래에서 위로 오르는 단계 목표 체계',3,6)
def _(it,ti):
    s=Sc(); n=len(it); H=46*n; s.new(20).cloud(170,30,H-8,1.5); s.new(5); [s.rod((170+a,0,0),(170+a,14,H),WD,7) for a in (-34,34)]; A=[]
    for i in range(n): z=H*(i+.55)/n; s.box(170,z*14/H-2,z,68,10,8,C(i)); A.append((206,z*14/H,z+4))
    s.new(-4).person(170,-6,H*(.55)/n+8,.75,BLUE); return s.right(it[::-1],A[::-1],cs=[C(i) for i in range(n)][::-1])
@t('spiralup','나선 계단','돌아가며 깊어지는 반복 심화 과정',4,6)
def _(it,ti):
    s=Sc(); n=len(it); m=n*3; s.new(0).cyl(358,0,0,15,m*11+16,ST); A=[]
    for j in range(m): a=200+j*32; r=math.radians(a); y=62*math.sin(r); s.new(y if y>0 else y-1).prism(sector(14,86,a,a+30,4),358,0,j*11,9,C(j//3)); (A.append((358+76*math.cos(r+.2),76*math.sin(r+.2),j*11+9)) if j%3==1 else 0)
    s.new(-120).person(358+56*math.cos(math.radians(200+(m-1)*32+15)),56*math.sin(math.radians(200+(m-1)*32+15)),m*11,.7,CO); return s.sides(it,A)
@t('construct','올라가는 건물','짓고 완성하는 구축 단계 기반 조성',3,5)
def _(it,ti):
    s=Sc(); n=len(it)
    for i,x in enumerate(X(n)): h=18+22*i; s.new(0).box(x,0,-4,74,56,4,'#dfe5ea'); s.bldg(x,0,0,44,36,h,C(i),32,i+1,3); (s.new(6).rod((x+36,14,0),(x+36,14,h+34),ORG,5),s.rod((x+48,14,h+34),(x-14,14,h+34),ORG,4),s.line([(x-6,14,h+34),(x-6,14,h+16)],INK,1.3),s.box(x-6,14,h+8,12,10,8,YL)) if i<n-1 else s.flag(x,0,h,34,CO)
    return s.cols(it)

grp('층과 구조')
@t('floors','띄운 층','아래가 위를 받치는 구조 체계 기반',3,5)
def _(it,ti):
    s=Sc(); n=len(it); A=[]
    for j in range(n):
        i=n-1-j; z=j*44; s.new(-j).box(170,0,z,124,124,12,C(i),45); A.append((170+86,0,z+7)); s.text(it[i].v,170,0,z+12,100,13,1,'#ffffff' if dk(C(i)) else INK) if it[i].v else 0
        if j<n-1: [s.line([(170+a,b,z+12),(170+a,b,z+44)],'#9fb2c4',1.4) for a,b in ((-80,0),(80,0),(0,-80))]
    return s.right(it,A[::-1])
@t('cake','층층 케이크','함께 쌓아 완성 성과 축하 구성',3,5)
def _(it,ti):
    s=Sc(); n=len(it); s.new(0).cyl(170,0,-7,104,6,ST); A=[]
    for j in range(n): i=n-1-j; r=92-j*(60/n); z=j*34; s.cyl(170,0,z,r,26,C(i)); s.cyl(170,0,z+26,r+2,7,WH); A.append((170+r*.8,-r*.55,z+14)); [s.ball(170+r*.86*math.cos(a),r*.86*math.sin(a),z+36,3.6,CO) for a in [math.pi+math.pi*k/6 for k in range(7)]]
    s.rod((170,0,n*34),(170,0,n*34+22),SKY,5); s.fire(170,0,n*34+22,.42); return s.right(it,A[::-1])
@t('strata','땅속 지층','겉과 속 바탕 근거 깊이 원인 토대',3,6)
def _(it,ti):
    s=Sc(); n=len(it); E=[GD,WD,'#e0b67c','#b98a5a','#9aa5ae','#6f7c88']; A=[]
    for j in range(n): i=n-1-j; s.new(-j).box(170,0,j*30,150,110,30,E[i],28); A.append((170+96,-30,j*30+15))
    s.new(-50).tree(150,20,n*30,.8); s.house(196,-6,n*30,.8,CR); return s.right(it,A[::-1],cs=E)
@t('pyr3','입체 피라미드','우선순위 위계 핵심에서 기반까지',3,5)
def _(it,ti):
    s=Sc(); n=len(it); s.new(0); B=126; h=156/n; A=[]
    for j in range(n): i=n-1-j; k0=1-j/n; k1=1-(j+1)/n; s.box(170,0,0,1,1,.1,ST) if 0 else s.prism(rot(rect(B*k0*1.3,B*k0*1.3),45),170,0,j*(h+5),h,C(i),k1/k0); A.append((170+B*.92*(k0+k1)/2,0,j*(h+5)+h/2))
    return s.right(it,A[::-1])
@t('temple','기둥과 지붕','여러 축이 떠받치는 목표 추진 체계 전략',3,5)
def _(it,ti):
    s=Sc(); n=len(it); s.new(9); [s.box(358,0,-8-8*k,660+20*k,86+14*k,8,'#e8edf2') for k in (1,0)]; q=X(n,40)
    for i,x in enumerate(q): s.new(0).box(x,0,0,58,44,7,C(i)); s.lathe([(19,7),(16,14),(15,72),(19,79)],x,0,0,WH if 0 else mix(C(i),'#ffffff',.55)); s.box(x,0,79,54,44,7,C(i)); s.num(i+1,x,-17,44,NAVY,22)
    s.new(-1).box(358,0,86,664,76,12,'#dfe6ee'); s.up([(-332,0),(332,0),(0,52)],358,-38,98,BLUE,76,0); s.text(ti or '사업 목표',358,-39,114,330,15.5,1,'#ffffff'); return s.cols(it,q)
@t('iceberg','빙산','보이는 것과 보이지 않는 것 숨은 원인 잠재',3,6)
def _(it,ti):
    s=Sc(); n=len(it); k=max(1,n//3); s.new(9).prism(ngon(74,9,50),170,0,-120,120,'#7dbfe6',1.18 if 0 else 1); s.cur.pop() if 0 else None
    s.o=[]; s.new(9); q=ngon(1,9); X_,Y_=170,0
    s.cur.append(([s.P(X_+a,0,z) for a,z in ((-92,0),(-108,-40),(-74,-96),(-20,-138),(30,-132),(84,-84),(104,-34),(90,0))],tone('#6fb4dd',(0,-1,0)),None,.7)); s.cur.append(([s.P(X_+a,0,z) for a,z in ((-92,0),(-108,-40),(-74,-96),(-50,-60),(-40,0))],tone('#8cc6e8',(-.4,-.6,.6)),None,.7)); s.cur.append(([s.P(X_+a,0,z) for a,z in ((40,0),(28,-62),(30,-132),(84,-84),(104,-34),(90,0))],tone('#4f97c4',(.6,-.7,0)),None,.7))
    s.new(5).face([(X_+a*156,b*70,0) for a,b in ngon(1,40)],'#bfe3f7'); s.new(0).prism(ngon(84,9,44),X_,0,0,84,'#f2fbff',.12,top_xy=(12,0)); [s.line([(X_-140+i*66,-52+10*(i%2),1),(X_-120+i*66,-50+10*(i%2),1)],'#ffffff',2) for i in range(5)]
    A=[(X_+30-6*i,-20,70-56*(i+.5)/k) for i in range(k)]+[(X_+62-8*i,0,-14-104*(i+.5)/(n-k)) for i in range(n-k)]; return s.right(it,A)
@t('drawers','서랍장','칸칸이 나눈 구성 분류 보관 항목',3,5)
def _(it,ti):
    s=Sc(); n=len(it); h=38; s.new(9).box(170,30,-8,150,84,n*h+16,WD,0); A=[]
    for i in range(n): z=(n-1-i)*h+2; o=10+(24 if i%2 else 8); s.new(-i).box(170,-12-o/2,z,136,o,h-6,C(i)); s.ball(170,-13-o,z+h*.4,5,WH); A.append((170+62,-13-o,z+h*.42))
    return s.right(it,A)
@t('lighthouse','등대','멀리 비추는 방향 기준 안내 비전',3,5)
def _(it,ti):
    s=Sc(); n=len(it); s.new(90).face([(170+a,b,-2) for a,b in ngon(150,40,60)],WA); s.new(9).prism(ngon(60,11,40),170,0,-2,16,ST,.8); A=[]; h=130/n; r=lambda z:34-z*.1
    s.new(5).face([(170,0,170),(330,0,206),(330,0,140)],'#fff3b8',raw=1); s.new(0)
    for j in range(n): i=n-1-j; z=14+j*h; s.lathe([(r(z-14),z),(r(z-14+h),z+h)],170,0,0,C(i) if j%2==0 else mix(C(i),'#ffffff',.25)); A.append((170+r(z)*.85,-14,z+h/2))
    s.lathe([(27,144),(27,150)],170,0,0,NAVY); s.lathe([(14,150),(14,172)],170,0,0,YL); s.cone(170,0,172,20,20,CO); return s.right(it,A[::-1])
@t('stadium','계단식 원','안에서 밖으로 넓어지는 범위 확장 단계',3,5)
def _(it,ti):
    s=Sc(); n=len(it); s.new(0); R=162; A=[]
    for j in range(n): i=n-1-j; r=R*(1-j/n*.86); s.prism(ngon(r,40),170,0,j*15,15,C(i)); A.append((170+r*.82,-r*.42,j*15+15)); 
    s.new(-1).flag(170,0,n*15,40,CO); return s.right(it,A[::-1])
@t('plates','겹친 면과 물건','층마다 다른 역할 화면 자료 사람 구성',3,4)
def _(it,ti):
    s=Sc(); n=len(it); A=[]
    for j in range(n):
        i=n-1-j; z=j*62; s.new(-j).box(170,0,z,120,120,5,mix(C(i),'#ffffff',.35),45); A.append((170+80,0,z+3)); q=(i+0)%4
        [lambda:(s.person(150,10,z+5,.62,CO),s.person(186,-8,z+5,.62,BLUE)),lambda:s.laptop(170,-4,z+5,54,ST),lambda:(s.cyl(150,6,z+5,17,26,TEAL),s.cyl(192,-6,z+5,17,18,YL)),lambda:(s.gear(155,6,z+24,18,NAVY),s.gear(190,-6,z+20,14,ORG))][q]()
    return s.right(it,A[::-1])

grp('중심과 둘레')
@t('solar','태양과 행성','핵심을 둘러싼 관계 중심 가치 요소',3,6)
def _(it,ti):
    s=Sc(); n=len(it); s.new(80); [s.line([(358+r*math.cos(TAU*i/48),r*.86*math.sin(TAU*i/48),0) for i in range(49)],'#bfd2e2',1.6) for r in (96,150)]; s.new(0).ball(358,0,6,40,YL); s.text(ti or '중심',358,-1,6,64,14,1,INK); A=[]
    for i in range(n): a=math.radians(100-360*i/n); r=150 if i%2==0 else 118; x,y=358+r*math.cos(a),r*.86*math.sin(a); s.new(y-1 if y<0 else 60).ball(x,y,0,17,C([0,2,3,4,5,0][i])); s.num(i+1,x,y-1,0,NAVY,18); A.append((x,y,0))
    return s.sides(it,A)
@t('hub','중앙 기둥과 다리','거점에서 뻗는 연결 허브 총괄 지원',3,6)
def _(it,ti):
    s=Sc(); n=len(it); P=ring(n,140,128,90 if n%2 else 60)
    for i,(x,y) in enumerate(P): s.new(70 if y>0 else y+2).flat(strip([(358,0),(x,y)],16),0,0,8,6,'#cbd8e3'); s.new(y if y>0 else y-2).cyl(x,y,0,31,20,C(i)); s.num(i+1,x,y,20,NAVY,20)
    s.new(0).cyl(358,0,0,50,34,NAVY); s.cyl(358,0,34,42,7,YL); s.text(ti or '운영 본부',358,0,41,74,13,1,INK); return s.sides(it,[(x+(20 if x>358 else -20),y,16) for x,y in P])
@t('fountain','분수대','가운데서 넘쳐 퍼지는 나눔 혜택 확산',3,5)
def _(it,ti):
    s=Sc(); n=len(it); s.new(9).cyl(358,0,0,150,16,ST); s.face([(358+a,b,16.3) for a,b in ngon(138,40)],WA); s.lathe([(20,16),(12,24),(12,52),(62,66),(66,74)],358,0,0,ST); s.face([(358+a,b,74.3) for a,b in ngon(58)],WA); s.lathe([(9,74),(7,98),(30,106),(32,112)],358,0,0,ST); s.face([(358+a,b,112.3) for a,b in ngon(27)],WA); s.new(-1)
    [s.tube([(358+k*r*u,-10+ -40*u,112+34*u*2.2*(1-u)*1.6-(112-h)*u*u) for u in [i/8 for i in range(9)]],SKY,4) for k,r,h in ((-1,56,76),(1,56,76),(-1,118,18),(1,118,18))]; A=[(358,0,128)]+[(358-60,-20,72),(358+60,-20,72),(358-128,-60,14),(358+128,-60,14)]; s.lathe([(4,112),(2,140)],358,0,0,SKY); return s.sides(it,A[:n],left=[i for i in range(n) if i in (1,3)] if n>3 else [1])
@t('carousel','회전목마','한 축으로 함께 도는 운영 순환 균형',4,6)
def _(it,ti):
    s=Sc(); n=len(it); s.new(99).cyl(358,0,0,130,12,'#f3e3c3'); s.new(0).cyl(358,0,12,16,92,WH); P=ring(n,100,96,75); A=[]
    for i,(x,y) in enumerate(P): s.new(y).rod((x,y,12),(x,y,104),YL,4); s.lathe([(13,30+10*(i%2)),(15,36+10*(i%2)),(13,50+10*(i%2))],x,y,0,C(i)); s.person(x,y,46+10*(i%2),.5,C(i+2)); A.append((x,y,42+10*(i%2)))
    s.new(-200).lathe([(134,104),(134,112)],358,0,0,NAVY); m=12
    s.lathe([(134,112),(6,158)],358,0,0,CO); [s.cur.append(([s.P(358,0,158),s.P(358+134*math.cos(math.radians(a)),134*math.sin(math.radians(a)),112),s.P(358+134*math.cos(math.radians(a+18)),134*math.sin(math.radians(a+18)),112)],mix(tone(WH,(math.cos(math.radians(a)),math.sin(math.radians(a)),1)),CR,.4),None,.5)) for a in range(188,352,36)]; s.ball(358,0,164,8,YL); return s.sides(it,A)
@t('roundtable','둥근 탁자 회의','함께 의논하는 협의체 위원회 참여',3,6)
def _(it,ti):
    s=Sc(); n=len(it); P=ring(n,128,116,90 if n%2 else 60); s.new(0).table(358,0,0,84,WD,24); s.text(ti or '협의',358,0,28,110,14.5,1,'#ffffff' if dk(WD) else INK); [s.new(-1).box(358+52*math.cos(math.atan2(y,x-358)),46*math.sin(math.atan2(y,x-358)),28,16,20,1.5,WH,math.degrees(math.atan2(y,x-358))+90) for x,y in P]
    for i,(x,y) in enumerate(P): s.new(y).person(x,y,0,1.05,C(i))
    return s.sides(it,[(x,y,42) for x,y in P])
@t('flower','꽃잎','하나의 중심에 피어난 여러 가치 특징 강점',4,6)
def _(it,ti):
    s=Sc(); n=len(it); A=[]; s.new(9); pet=[(18+116*u,34*math.sin(math.pi*u**.8)) for u in [i/12 for i in range(13)]]; pet=pet+[(a,-b) for a,b in pet[-2:0:-1]]
    for i in sorted(range(n),key=lambda i:-math.sin(math.radians(80-360*i/n))): a=80-360*i/n; s.prism(rot(pet,a),358,0,0,11,C(i)); r=math.radians(a); A.append((i,(358+98*math.cos(r),98*math.sin(r),11))); s.num(i+1,358+82*math.cos(r),82*math.sin(r),11,NAVY,20)
    s.new(0).lathe([(40,8),(38,18),(28,25)],358,0,0,YL); s.text(ti or '핵심',358,0,24,64,13.5,1,INK); return s.sides(it,[p for _,p in sorted(A)])
@t('fruittree','열매 맺은 나무','뿌리에서 열매까지 결실 성과 가치',3,6)
def _(it,ti):
    s=Sc(); n=len(it); s.new(20).prism(ngon(96,16,44),358,0,-6,8,GD); s.new(5).lathe([(22,0),(13,18),(11,74)],358,0,0,WD2); [s.tube([(358,-4,48),(358+k*26,-4,72),(358+k*48,-4,86)],WD2,8) for k in (-1,1)]
    [s.ball(358+a,b,z,r,c) for a,b,z,r,c in ((-66,10,104,46,'#6dbb5b'),(66,10,106,46,'#6dbb5b'),(0,14,146,56,'#78c566'),(-30,0,112,42,'#6dbb5b'),(32,0,114,42,'#78c566'))]; Q=[(-78,150),(80,152),(-34,192),(40,194),(-22,142),(26,146)]; A=[]
    for i in range(n): x,z=358+Q[i][0],Q[i][1]; s.new(-1).ball(x,-60,z-34,13,C([3,1,3,1,0,5][i])); A.append((x,-60,z-34)); s.num(i+1,x,-61,z-34,NAVY,17)
    return s.sides(it,A)
@t('fanwheel','부채꼴 원판','하나를 이루는 여러 영역 구성 요소',3,6)
def _(it,ti):
    s=Sc(); n=len(it); A=[]; g=4
    for i in sorted(range(n),key=lambda i:-math.sin(math.radians(90-360*(i+.5)/n))): a=90-360*(i+1)/n; b=90-360*i/n; m=math.radians((a+b)/2); s.new(math.sin(m)*90).prism(sector(46,146,a+g/2,b-g/2),358,0,0,18+(8 if i%2 else 0),C(i)); z=18+(8 if i%2 else 0); s.num(i+1,358+98*math.cos(m),98*math.sin(m),z,NAVY,21); A.append((i,(358+126*math.cos(m),126*math.sin(m),z)))
    s.new(0).cyl(358,0,0,40,30,WH if 0 else '#eef3f7'); s.text(ti or '사업',358,0,30,66,14,1,NAVY); return s.sides(it,[p for _,p in sorted(A)])
@t('idealamp','전구에서 나온 생각','아이디어 창의 발상 핵심 제안',3,6)
def _(it,ti):
    s=Sc(); n=len(it); A=[]; s.new(0).bulb(358,0,0,1.75); s.text(ti or '생각',358,-1,66,60,15,1,INK); Q=[(-118,112),(118,112),(-138,62),(138,62),(-112,14),(112,14)]; Q=[(-126,92),(126,92),(0,142)] if n==3 else Q
    for i in range(n): a,z=Q[i]; u=1/math.hypot(a,z-66); s.new(4).line([(358+a*42*u,0,66+(z-66)*42*u),(358+a*.8,0,66+(z-66)*.8)],YL,3.4); s.new(-1).ball(358+a,0,z,16,C(i)); s.num(i+1,358+a,-1,z,NAVY,18); A.append((358+a,0,z))
    return s.sides(it,A)
@t('plaza','광장과 둘레 집','공동체 중심 공간 마을 지역 연계',3,6)
def _(it,ti):
    s=Sc(); n=len(it); s.new(99).prism(ngon(164,40),358,0,-6,6,GD); P=ring(n,122,112,90 if n%2 else 60); [s.new(98).flat(strip([(358,0),p],15),0,0,0,1.2,CR) for p in P]; s.new(97).cyl(358,0,0,44,4,CR); s.new(0).box(358,0,4,24,24,16,ST,30); s.up(star(19),358,0,40,YL,6,-15)
    for i,(x,y) in enumerate(P): s.new(y).house(x,y,0,.98,CR,C(i))
    [s.new(y).tree(358+a,y,0,.5) for a,y in ((-54,64),(58,66),(-150,0),(150,4),(0,-120 if n%2==0 else 100))]; return s.sides(it,[(x,y,30) for x,y in P])

grp('되풀이와 순환')
@t('arcs','둥근 화살표 고리','반복 순환 환류 계속 개선',3,6)
def _(it,ti):
    s=Sc(); n=len(it); A=[]; g=360/n
    for i in sorted(range(n),key=lambda i:-math.sin(math.radians(90-g*(i+.5)))): a=90-g*i-4; b=90-g*(i+1)+2; m=math.radians((a+b)/2+6); s.new(math.sin(m)*90).flat(arcarrow(118,36,a,b,13),358,0,0,16,C(i)); s.num(i+1,358+118*math.cos(m),118*math.sin(m),16,NAVY,21); A.append((i,(358+134*math.cos(m),134*math.sin(m),12)))
    s.new(0); s.text(ti or '계속 개선',358,0,8,110,15,1,NAVY); return s.sides(it,[p for _,p in sorted(A)])
@t('watermill','물레방아','물이 돌리는 동력 꾸준한 운영 순환',4,6)
def _(it,ti):
    s=Sc(); n=len(it); cz=96; s.new(99).water(358,6,330,110); s.new(20); [s.up([(-8,0),(8,0),(4,cz),(-4,cz)],358+a,26,0,WD2,6,0) for a in (-26,26)]; s.new(5).up(ngon(84,36),358,14,cz,WD,10,-18); s.on(ngon(70,36),'#eef4f8'); [s.onl([(0,0),(80*math.cos(TAU*i/n),80*math.sin(TAU*i/n))],WD2,6) for i in range(n)]; A=[]
    for i in range(n): a=math.radians(90-360*i/n); u,v=84*math.cos(a),84*math.sin(a); p=s.F((u,v)); s.new(-i).box(p[0],p[1]-12,p[2]-12,34,20,24,C(i)); s.num(i+1,p[0],p[1]-22,p[2],NAVY,19); A.append((p[0],p[1]-22,p[2]))
    s.new(-20).ball(358,-6,cz,13,YL); return s.sides(it,A)
@t('gears3','도는 톱니 무리','서로 맞물려 움직이는 조직 연동 협력',3,5)
def _(it,ti):
    s=Sc(); n=len(it); Q=[(0,64,58,12),(-88,122,42,9),(90,118,46,10),(-92,28,38,8),(96,20,40,9)]; A=[]
    for i in range(n): a,z,r,k=Q[i]; s.new(-i).gear(358+a,(-i%2)*6,z,r,C(i),14,-12,k); s.num(i+1,358+a,-8,z,NAVY,21); A.append((358+a+(r*.6 if a>=0 else -r*.6),-6,z+r*.35))
    return s.sides(it,A)
@t('watercycle','비와 바다의 순환','되돌아오는 자연 순환 환류 자원',4,4)
def _(it,ti):
    s=Sc(); s.new(99).box(358,0,-10,340,150,10,GD); s.new(90).water(450,-10,150,120,1); s.new(40).mount(262,20,0,72,104); s.new(30).tree(330,30,0,.6); s.tree(310,-40,0,.5,kind=1); s.new(20).cloud(280,-6,150,1.15); s.cloud(442,-6,158,.95); [s.line([(262+i*13,-8,122),(258+i*13,-8,108)],'#4aa3dc',2.6) for i in range(5)]
    s.new(10).up(rot(arrowp(56,15),90),470,-30,24,'#7cc7ee',5,0); s.up(rot(arrowp(56,13),180),390,-8,160,YL,5,0); s.flat(strip(curve([(270,-22),(320,-52),(384,-34)],6),13),0,0,1,1.5,WA); A=[(478,-30,62),(424,-10,170),(282,-10,116),(322,-50,3)]
    for i,(x,y,z) in enumerate(A): s.num(i+1,x,y-1,z,NAVY,20)
    return s.sides(it,A)
@t('infinity','무한대 띠','끊임없이 이어지는 두 활동 상시 지속',4,6)
def _(it,ti):
    s=Sc(); n=len(it); f=lambda q:(358+150*math.sin(q),92*math.sin(q)*math.cos(q)*1.5); P=[f(TAU*i/72) for i in range(73)]; s.new(50).flat(strip(P[2:36],27),0,0,0,9,BLUE); s.flat(strip(P[38:72],27),0,0,0,9,TEAL); s.new(49).flat(strip(P[33:41],27),0,0,1,9,BLUE); s.flat(strip([*P[69:73],*P[1:5]],27),0,0,7,7,TEAL); A=[]
    for i in range(n): x,y=f(TAU*(i+.5)/n+.12); s.new(y-1).ball(x,y,20,15,C([1,3,5,1,3,5][i])); s.num(i+1,x,y-1,20,NAVY,18); A.append((x,y,20))
    return s.sides(it,A)
@t('ferris','대관람차','차례가 돌아오는 순번 순환 참여 기회',4,6)
def _(it,ti):
    s=Sc(); n=len(it); cz=112; s.new(60).box(358,10,-6,180,60,6,'#dfe6ec'); s.new(30); [s.rod((358+a*56,20,0),(358,14,cz),ST,8) for a in (-1,1)]; s.new(10).line([(358+90*math.cos(TAU*i/40),0,cz+90*math.sin(TAU*i/40)/CP) for i in range(41)],MID,6); s.line([(358+74*math.cos(TAU*i/40),0,cz+74*math.sin(TAU*i/40)/CP) for i in range(41)],SKY,3); A=[]
    for i in range(n):
        a=math.radians(90-360*i/n); x,z=358+90*math.cos(a),cz+90*math.sin(a)/CP; s.new(9).line([(358,0,cz),(x,0,z)],SKY,3); s.new(-1).lathe([(10,-26),(16,-20),(16,-9)],x,-4,z,C(i)); s.lathe([(17,-3),(4,6)],x,-4,z,C(i)); s.line([(x-14,-6,z-9),(x-14,-6,z-2)],INK,1.5); s.line([(x+14,-6,z-9),(x+14,-6,z-2)],INK,1.5); s.num(i+1,x,-16,z-14,NAVY,18); A.append((x,-10,z-4))
    s.new(-2).ball(358,-2,cz,12,CO); return s.sides(it,A)
@t('helix','솟는 나선','돌 때마다 높아지는 심화 반복 발전',4,6)
def _(it,ti):
    s=Sc(); n=len(it); m=60; tr=2.4; f=lambda u:(358+(118-44*u)*math.cos(-TAU*tr*u+2.2),(96-34*u)*math.sin(-TAU*tr*u+2.2),150*u); A=[]
    for i in range(m): a,b=f(i/m),f((i+1)/m); o=lambda p,k:(358+(p[0]-358)*k,p[1]*k,p[2]); s.new((a[1]+b[1])/2).face([o(a,.8),o(a,1.08),o(b,1.08),o(b,.8)],C(int(i/m*n)),(0,-.2,1)); q=[o(a,1.08),o(b,1.08)]; (s.face([q[0],q[1],(*q[1][:2],q[1][2]-7),(*q[0][:2],q[0][2]-7)],C(int(i/m*n)),(a[0]-358,a[1],0)) if a[1]<6 else 0)
    for i in range(n): x,y,z=f((i+.5)/n); s.new(y-2).ball(x*.94+358*.06,y*.94,z+12,11,WH if 0 else NAVY); s.num(i+1,x*.94+358*.06,y*.94-1,z+12,NAVY,17); A.append((x,y,z+10))
    s.new(-99).flag(358+74*math.cos(-TAU*tr+2.2)*.94,62*math.sin(-TAU*tr+2.2),150,32,CO,18); return s.sides(it,A)
@t('track','운동장 트랙','이어 달리는 한 바퀴 연중 운영 주기',4,6)
def _(it,ti):
    s=Sc(); n=len(it); s.new(99).prism(rrect(338,250,120,10),358,0,-8,8,'#e58d6d'); [s.line([(358+x,y,.4) for x,y in rrect(338-k*2,250-k*2,120-k,10)+[rrect(338-k*2,250-k*2,120-k,10)[0]]],'#ffffff',1.4) for k in (14,28)]; s.prism(rrect(254,166,80,10),358,0,0,1.5,GD); s.text(ti or '1년',358,0,2,120,17,1,NAVY); A=[]
    for i in range(n): a=math.radians(90-360*i/n); c,q=math.cos(a),math.sin(a); k=1/max(abs(c)/148,abs(q)/104)*.96 if 0 else 1; x,y=358+146*c,103*q; s.new(y).person(x,y,0,.85,C(i)); s.new(y-1); s.num(i+1,x+15,y-3,8,NAVY,17); A.append((x,y,32))
    return s.sides(it,A)
@t('polyarrow','모서리 화살표','꼭짓점에서 꼭짓점으로 삼각 순환 재사용',3,6)
def _(it,ti):
    s=Sc(); n=len(it); P=[(358+132*math.cos(math.radians(90-360*i/n)),120*math.sin(math.radians(90-360*i/n))) for i in range(n)]
    for i in range(n): a,b=P[i],P[(i+1)%n]; l=math.hypot(b[0]-a[0],b[1]-a[1]); d=math.degrees(math.atan2(b[1]-a[1],b[0]-a[0])); s.new((a[1]+b[1])/2+4).flat(rot(mv(arrowp(l-74,24),37),d),a[0],a[1],0,9,'#c3d3e0')
    for i,(x,y) in enumerate(P): s.new(y).prism(rot(rect(50,50),45),x,y,0,30,C(i)); s.num(i+1,x,y,30,NAVY,21)
    s.new(0); s.text(ti or '순환',358,0,0,90,15,1,NAVY) if n>3 else None; return s.sides(it,[(x,y,24) for x,y in P])
@t('dialcycle','큰 시계 바닥판','하루 일과 시간대 순환 근무 운영',3,6)
def _(it,ti):
    s=Sc(); n=len(it); s.new(9).cyl(358,0,0,152,12,NAVY); A=[]
    for i in range(n): a,b=90-360*(i+1)/n,90-360*i/n; m=math.radians((a+b)/2); s.face([(358+x,y,12.4) for x,y in sector(0,140,a+.6,b-.6)],mix(C(i),'#ffffff',.35)); s.num(i+1,358+100*math.cos(m),100*math.sin(m),12.4,NAVY,21); A.append((358+122*math.cos(m),122*math.sin(m),12.4))
    s.new(0).flat(rot(mv(rect(66,11),30),62),358,0,13,5,INK); s.flat(rot(mv(rect(104,7),46),-28),358,0,18,4,CO); s.cyl(358,0,13,10,12,YL); return s.sides(it,A)

grp('견줌과 선택')
@t('scale3','양팔 저울','무게를 견주는 비교 균형 공정',2,2)
def _(it,ti):
    s=Sc(); s.new(5).cyl(358,0,0,50,9,NAVY); s.lathe([(9,9),(6,20),(6,128),(9,132)],358,0,0,ST); s.ball(358,0,140,10,YL); s.new(-1).rod((222,-2,120),(494,-2,134),NAVY,8)
    for i,(x,z) in enumerate(((226,120),(490,134))): s.new(-2); [s.line([(x,0,z),(x+a,b,z-70)],'#7e8b97',1.5) for a,b in ((-44,0),(44,0),(0,-40))]; s.lathe([(20,z-82),(52,z-70)],x,0,0,C(i*3)); s.face([(x+a,b,z-69.8) for a,b in ngon(47)],mix(C(i*3),'#14233a',.15)); [s.box(x+a,0,z-70+h,26,26,20,c,30) for a,h,c in (((-14,0,YL),(16,0,TEAL),(0,20,SKY)) if i==0 else ((0,0,YL),))]
    return s.cols(it,[226,490],250)
@t('seesaw','시소','한쪽이 오르면 다른 쪽이 내리는 비교 균형',2,2)
def _(it,ti):
    s=Sc(); s.new(99).box(358,0,-6,560,90,6,GD); s.new(5).prism(rot(rect(60,60),45),358,0,0,42,YL,.15); s.new(0).up(rot(mv(rect(430,12),0,0),9),358,-16,48,WD,34,0); 
    for i,(x,z) in enumerate(((180,26),(536,80))): s.new(-1); (s.person(x-14,0,z,1.05,BLUE),s.person(x+18,-6,z+4,.95,TEAL)) if i==0 else s.person(x,0,z,1.05,CO)
    return s.cols(it,[190,526],250)
@t('fork','두 갈래 길','고르는 선택 진로 대안 결정',2,3)
def _(it,ti):
    s=Sc(); n=len(it); q=X(n,20); s.new(99).box(358,0,-6,660,190,6,GD); [s.new(98).flat(strip(curve([(358,-94),(358,-40),((358+x)/2,20),(x,84)],8),34),0,0,0,1.5,'#6b7784') for x in q]; [s.line([(358,-94+i*14,2),(358,-88+i*14,2)],'#ffffff',2) for i in range(4)]
    for i,x in enumerate(q): s.new(80).box(x,96,0,0.1,.1,.1,GD) if 0 else s.new(70).house(x+(40 if x>=358 else -40),70,0,.95,CR,C(i*3 if n==2 else i))
    s.new(-60).person(358+34,-64,0,1,CO); s.new(10).rod((358,20,0),(358,20,66),WD2,6); s.up([(0,48),(44,48),(54,56),(44,64),(0,64)],358,16,0,C(3) if n==2 else C(1),4,0); s.up([(0,30),(-44,30),(-54,38),(-44,46),(0,46)],358,16,0,C(0),4,0); return s.cols(it,q,min(230,660/n-10))
@t('beforeafter','앞뒤 섬과 화살','지금과 앞으로 달라지는 변화 전후 비교',2,2)
def _(it,ti):
    s=Sc()
    for i,x in enumerate((156,560)): s.new(9).prism(ngon(128,14,72),x,0,-14,14,'#cfd8df' if i==0 else GD,1); (s.new(5).house(x-44,14,0,1,'#dfe3e6','#9aa5ae'),s.house(x+34,-8,0,.9,'#dfe3e6','#aab4bc')) if i==0 else (s.new(5).bldg(x-54,16,0,38,34,76,BLUE,30,4,3),s.bldg(x+4,24,0,38,34,58,YL,30,3,3),s.tree(x+58,6,0,.85),s.tree(x-86,-14,0,.6),s.person(x-14,-40,0,.7,CO),s.person(x+14,-44,0,.7,TEAL))
    s.new(0).up(arrowp(104,52,42,.5),306,0,34,CO,14,0); s.text(ti or '바뀜',350,-1,34,70,14,1,INK); return s.cols(it,[156,560],290)
@t('twobldg','마주 선 두 건물','기관 대 기관 비교 대조 현재 대안',2,3)
def _(it,ti):
    s=Sc(); n=len(it); q=X(n,60)
    for i,x in enumerate(q): c=C(i*3 if n==2 else i); s.new(5).box(x,0,-6,170,110,6,'#dfe5ea'); s.bldg(x-14,10,0,64,52,76+28*(i%2),c,32,4+i%2,3); s.bldg(x+42,4,0,36,36,46,mix(c,'#ffffff',.3),32,2,2); s.tree(x-62,-14,0,.6); s.new(-1); s.num(chr(65+i),x-14,10,78+28*(i%2),NAVY,24)
    return s.cols(it,q,min(260,W/n-20))
@t('tug','줄다리기','맞서는 힘 상충 갈등 균형 조정',2,2)
def _(it,ti):
    s=Sc(); s.new(99).box(358,0,-6,640,80,6,GD); s.new(5).rod((110,-3,24),(606,-3,24),WD,5); s.new(-9).box(358,-2,14,12,3,24,CO)
    for i in range(3): s.new(-1).person(130+i*56,4,0,.95,BLUE); s.person(586-i*56,4,0,.95,CO)
    s.new(50).line([(358,-36,.4),(358,36,.4)],'#ffffff',4); return s.cols(it,[186,530],280)
@t('doors','두 개의 문','선택하면 열리는 기회 방식 비교',2,4)
def _(it,ti):
    s=Sc(); n=len(it); q=X(n,30)
    for i,x in enumerate(q): s.new(9).box(x,-10,-5,130,90,5,'#dfe5ea'); s.new(1).door(x,8,0,58,96,C(i),i%2==0); s.new(-1).person(x+46,-26,0,.8,C(i+3)); s.num(i+1,x+4,2,112,NAVY,22)
    return s.cols(it,q,min(230,W/n-20))
@t('tubes','눈금 원통 둘','얼마나 찼는지 수준 비교 달성률',2,5,1)
def _(it,ti):
    s=Sc(); n=len(it); q=X(n,20); M=max(100,max(i.f for i in it))
    for i,x in enumerate(q): h=100*it[i].f/M; s.new(5).cyl(x,0,-7,38,7,ST); s.cyl(x,0,0,30,h,C(i)) if h>1 else 0; s.new(-1).line([(x-30,0,0),(x-30,0,104)],'#9fb2c4',1.6); s.line([(x+30,0,0),(x+30,0,104)],'#9fb2c4',1.6); s.line([(x+30*math.cos(a),30*math.sin(a),104) for a in [TAU*k/30 for k in range(31)]],'#9fb2c4',1.6); [s.line([(x+16,-25.4,k*25),(x+27,-13,k*25)],'#ffffff' if h>k*25 else '#9fb2c4',1.5) for k in (1,2,3)]; s.text(it[i].v,x,0,134,90,15,1,NAVY)
    return s.cols(it,q)
@t('cliffs','벌어진 두 절벽','격차 차이 부족한 부분 현재와 목표',2,2)
def _(it,ti):
    s=Sc(); s.new(9).box(150,0,0,250,96,70,WD); s.box(150,0,70,250,96,9,GD); s.box(580,0,0,230,96,112,WD2); s.box(580,0,112,230,96,9,GD); s.new(5).tree(60,10,79,.7); s.person(228,-10,79,.95,CO); s.flag(520,0,121,46,BLUE); s.trophy(610,0,121,.72); s.new(0); [s.line([(278+i*12,-20,100+i*2.6),(284+i*12,-20,101+i*2.6)],CO,3) for i in range(16)]; s.up(rot(arrowp(22,14,14,.3),14),452,-20,136,CO,3,0); s.text(ti or '좁혀야 할 차이',370,-48,42,110,13,1,NAVY); return s.cols(it,[150,580],250)
@t('twoscreens','마주 본 두 화면','화면 전후 비교 시스템 개선 방식',2,3)
def _(it,ti):
    s=Sc(); n=len(it); q=X(n,30); w=170 if n==2 else 140
    for i,x in enumerate(q):
        c=C(i*3 if n==2 else i); s.new(5).screen(x,0,0,w,96,c,14 if i==0 else -14 if i==n-1 else 0); s.on([(-w/2+12,86),(w/2-12,86),(w/2-12,76),(-w/2+12,76)],c); [s.on([(-w/2+12+k*(w-24)/3,16),(-w/2+8+(k+1)*(w-24)/3,16),(-w/2+8+(k+1)*(w-24)/3,h),(-w/2+12+k*(w-24)/3,h)],mix(c,'#ffffff',.25+.2*k)) for k,h in enumerate((38,52,66) if i else (30,24,34))]
        if i<n-1: s.new(0).up(arrowp(34,26,20,.45),(x+q[i+1])/2-17,-8,54,YL,7,0)
    return s.cols(it,q,min(250,W/n-20))

grp('연결과 협력')
@t('bridge3','아치 다리','떨어진 곳을 잇는 연결 매개 지원',3,5)
def _(it,ti):
    s=Sc(); n=len(it); s.new(99).water(358,0,700,120,-2); s.new(9).box(38,0,-6,76,110,30,GD); s.box(678,0,-6,76,110,30,GD); q=X(n,70); w=(716-150)/n; z0=24
    for i in range(n): x=75+w*(i+.5); s.new(1).up([(-w/2,0),(-w/2,z0+16),(w/2,z0+16),(w/2,0),(w/2-9,0)]+[((w/2-9)*math.cos(math.radians(a)),z0*math.sin(math.radians(a))) for a in range(15,180,15)]+[(-w/2+9,0)],x,-22,0,C(i),44,0); s.num(i+1,x,-23,z0+7,NAVY,18)
    s.new(-1); [s.person(75+w*(i+.5),0,z0+16,.62,C(i+2)) for i in range(n)]; s.house(38,6,24,.7,CR,BLUE); s.house(678,6,24,.7,CR,CO); return s.cols(it,[75+w*(i+.5) for i in range(n)])
@t('jigsaw','맞춰지는 퍼즐','조각이 모여 하나 협력 구성 통합',3,6)
def _(it,ti):
    s=Sc(); n=len(it); g=min(104,560/n); q=[358+(i-(n-1)/2)*g for i in range(n)]
    for i,x in enumerate(q): l=i==n-1; s.new(-i).flat(puzzle(g,0 if l else 1,1 if i%2 else -1,0 if i==0 else -1,0),x+(16 if l else 0),0,16 if l else 0,14,C(i)); s.num(i+1,x+(16 if l else 0),0,30 if l else 14,NAVY,22)
    return s.cols(it,[x+(16 if i==n-1 else 0) for i,x in enumerate(q)],g-4)
@t('chain','사슬 고리','끊어지지 않는 연계 책임 이어달리기',3,6)
def _(it,ti):
    s=Sc(); n=len(it); g=640/n; q=X(n,38); L=lambda r:rrect(g*1.16-r*2,62-r*2,31-r,8)
    for i,x in enumerate(q):
        a=L(0); b=L(14); y=0; s.new(0 if i%2 else 3); s.flat(a,x,0,8*(i%2),11,C(i)); s.face([(x+u,v,8*(i%2)+11.2) for u,v in b],mix(C(i),'#14233a',.3) if 0 else '#ffffff',raw=1); s.num(i+1,x,0,8*(i%2)+11,NAVY,21)
    return s.cols(it,q)
@t('plug','플러그 연결','꽂으면 이어지는 시스템 연동 접속',2,5)
def _(it,ti):
    s=Sc(); n=len(it); s.new(5).box(600,0,0,150,60,44*n+10,NAVY); s.text(ti or '통합 시스템',600,-31,(44*n+10)/2,120,15,1,'#ffffff'); A=[]
    for i in range(n): z=44*(n-1-i)+27; s.new(-i-1).tube([(262,-30,z)]+[(262+k*30,-30-4*math.sin(k),z) for k in range(1,6)],C(i),6); s.box(466,-34,z-9,44,22,18,C(i)); s.rod((490,-34,z+4),(512,-34,z+4),ST,3.5); s.rod((490,-34,z-4),(512,-34,z-4),ST,3.5); A.append((264,-30,z))
    H=s.bbox(); g=G(H[3]-H[1]+8); s._emit(g,0,4-H[1])
    for i,(x,y,z) in enumerate(A): Y=s.P(x,y,z)[1]+4-H[1]; g.t(it[i].n,0,Y-(9 if not it[i].d else 17),246,13.2,1,'#1d2f45','right'); g.t(it[i].d,0,Y+1,246,11.4,0,'#444444','right') if it[i].d else 0
    return g.out()
@t('rowing','함께 젓는 배','한 방향으로 힘을 모으는 팀 협력 역할',3,6)
def _(it,ti):
    s=Sc(); n=len(it); s.new(99).water(358,0,712,110); L=690; q=X(n,52); s.new(5).prism([(-L/2,0),(-L/2+46,-26),(L/2-90,-26),(L/2,0),(L/2-90,26),(-L/2+46,26)],358,0,0,20,CO,1.0); s.face([(358+a,b,20.3) for a,b in sc([(-L/2,0),(-L/2+46,-26),(L/2-90,-26),(L/2,0),(L/2-90,26),(-L/2+46,26)],.96,.74)],WD)
    for i,x in enumerate(q): s.new(-1).person(x,2,14,.95,C(i if i%6!=3 else 5)); s.rod((x+10,-14,34),(x-16,-66,2),WD2,3.6); s.new(-5).prism(rot(rect(20,8),65),x-18,-70,0,2,YL)
    return s.cols(it,q)
@t('cablecar','케이블카','두 곳을 오가는 전달 연결 중계',3,5)
def _(it,ti):
    s=Sc(); n=len(it); s.new(60).mount(44,20,0,56,84); s.mount(676,20,0,52,118); s.new(5).line([(44,0,92),(358,0,86),(676,0,126)],INK,2.4); q=X(n,70)
    for i,x in enumerate(q): z=92-6*(x-44)/314 if x<358 else 86+40*(x-358)/318; s.new(-1).line([(x,0,z),(x,0,z-16)],INK,3); s.box(x,0,z-54,54,34,38,C(i),22); s.face([(x-24.6+a,-3.6+a*-.0-14+.4*(a-0)*0,z-34+b) for a,b in ()],WH) if 0 else None; s.num(i+1,x+4,-24,z-38,NAVY,20)
    return s.cols(it,q)
@t('network','그물 연결점','서로 이어진 관계망 네트워크 공동체',4,6)
def _(it,ti):
    s=Sc(); n=len(it); Q=[(-116,56),(-20,96),(112,64),(66,-52),(-60,-64),(0,8)]; P=[(358+a*1.15,b*1.25,24+(i%3)*10) for i,(a,b) in enumerate(Q[:n])]; s.new(200).face([(358+a,b,0) for a,b in ngon(164,40,130)],'#edf4f9')
    for i in range(n):
        for j in range(i): s.new(150).line([P[i],P[j]],'#a9c1d4',2.4)
    for i,(x,y,z) in enumerate(P): s.new(y).shadow(x,y,18,12); s.line([(x,y,1),(x,y,z)],'#c3d3e0',1.2); s.ball(x,y,z,19,C(i)); s.num(i+1,x,y-1,z,NAVY,18)
    return s.sides(it,P)
@t('liftup','함께 든 판','여럿이 떠받치는 공동 책임 지원 협력',3,6)
def _(it,ti):
    s=Sc(); n=len(it); q=X(n,40)
    for i,x in enumerate(q): s.new(0).shadow(x,0,18,10); s.person(x,0,0,1.15,C(i)); s.new(1); [s.rod((x+a*11,0,30),(x+a*17,0,58),SK,5) for a in (-1,1)]
    s.new(-9).box(358,0,58,650,50,27,NAVY); s.text(ti or '함께 이루는 목표',358,-25,71,420,14.5,1,'#ffffff'); s.new(-10).trophy(358,0,85,.8); s.tree(150,0,85,.6); s.house(566,0,85,.8,CR); return s.cols(it,q)
@t('relay','이어달리기','다음 사람에게 넘기는 인계 협업 전달',3,5)
def _(it,ti):
    s=Sc(); n=len(it); s.new(99).box(358,0,-6,712,76,6,'#e58d6d'); [s.line([(6,y,.3),(710,y,.3)],'#ffffff',1.5) for y in (-12,12)]; q=X(n)
    for i,x in enumerate(q):
        s.new(-1).person(x-18,0,0,1.05,C(i)); s.num(i+1,x-18,-14,12,NAVY,18)
        s.rod((x-8,-6,24),(x+14,-8,28),SK,4.5); s.rod((x+8,-9,24),(x+26,-9,34),YL,6)
        if i<n-1: s.new(40); [s.line([(x+36+k*12,8,18),(x+42+k*12,8,18)],'#ffffff',2.6) for k in range(max(1,int((W/n-90)/12)))]
    return s.cols(it,q)
@t('pulley','도르래','적은 힘으로 끌어올리는 지원 효율 역할',3,5)
def _(it,ti):
    s=Sc(); n=len(it); q=X(n,20); s.new(9).box(358,0,128,690,16,10,WD); [s.box(358+a*338,0,0,14,16,128,WD2) for a in (-1,1)]
    for i,x in enumerate(q): h=14+13*i; s.new(1).line([(x,0,128),(x,0,112)],INK,2); s.up(ngon(15,24),x,-6,108,ST,8,0); s.on(ngon(5,14),INK); s.new(0).line([(x-15,-2,108),(x-15,-2,h+36)],WD2,2.4); s.line([(x+15,-2,108),(x+15,-2,22)],WD2,2.4); s.box(x-15,-2,h,38,30,34,C(i),28); s.num(i+1,x-12,-22,h+15,NAVY,19); s.ball(x+15,-2,20,5,YL)
    return s.cols(it,q)

grp('나눔과 비율')
def _cum(it): S=sum(i.f for i in it); u=0; o=[]; [o.append((u,u:=u+i.f/S)) for i in it]; return o
@t('pie3','두꺼운 파이','차지하는 비율 구성비 예산 배분',2,6,1)
def _(it,ti):
    s=Sc(); n=len(it); A=[]; Q=_cum(it)
    for i in sorted(range(n),key=lambda i:-max(math.sin(math.radians(90-360*(Q[i][0]+(Q[i][1]-Q[i][0])*k/4))) for k in range(5)) if 0 else -math.sin(math.radians(90-180*sum(Q[i])))): a,b=90-360*Q[i][1],90-360*Q[i][0]; m=math.radians((a+b)/2); ex=12 if i==0 else 3; s.new(9).prism(sector(0,138,a,b),358+ex*math.cos(m),ex*math.sin(m),0,30,C(i)); s.text(it[i].v,358+92*math.cos(m),92*math.sin(m),30,70,14,1,'#ffffff' if dk(C(i)) else INK); A.append((i,(358+124*math.cos(m),124*math.sin(m),30)))
    return s.sides(it,[p for _,p in sorted(A)])
@t('donut3','두꺼운 고리','구성비 비율 배분 시간 예산',2,6,1)
def _(it,ti):
    s=Sc(); n=len(it); A=[]; Q=_cum(it); parts=[]
    for i in range(n):
        a0,b0=90-360*Q[i][1],90-360*Q[i][0]; k=max(1,int((b0-a0)/40)); [parts.append((i,a0+(b0-a0)*j/k,a0+(b0-a0)*(j+1)/k)) for j in range(k)]; m=math.radians((a0+b0)/2); s.new(-999); s.text(it[i].v,358+104*math.cos(m),104*math.sin(m),26,60,13.5,1,'#ffffff' if dk(C(i)) else INK); A.append((358+128*math.cos(m),128*math.sin(m),26))
    for i,a,b in parts: m=math.radians((a+b)/2); s.new(math.sin(m)*100).prism(sector(66,142,a,b),358,0,0,26,C(i))
    s.new(-999); s.text(ti or '전체',358,0,14,90,17,1,NAVY); return s.sides(it,A)
@t('cubebars','네모 기둥 그래프','크기 비교 수치 추이 막대',2,6,1)
def _(it,ti):
    s=Sc(); n=len(it); M=max(i.f for i in it); s.new(99).box(358,0,-5,680,76,5,'#e4ebf1')
    for i,x in enumerate(X(n,20)): h=max(1,112*it[i].f/M); s.new(0).box(x,0,0,46,40,h,C(i),30); s.text(it[i].v,x,0,h+26,100,14.5,1,NAVY)
    return s.cols(it,X(n,20))
@t('beakers','비커 채우기','채운 정도 달성률 실험 수준',2,6,1)
def _(it,ti):
    s=Sc(); n=len(it); M=max(100,max(i.f for i in it)) if any('%' in str(i.v) for i in it) else max(i.f for i in it)*1.25
    for i,x in enumerate(X(n)): h=max(1,72*it[i].f/M); s.new(0).lathe([(14,0),(29,0.02),(29,h)],x,0,0,C(i)); k='#8fa6b8'; [s.line([(x+a*31,0,2),(x+a*31,0,78)],k,1.8) for a in (-1,1)]; s.line([(x+31*math.cos(a),31*math.sin(a),78) for a in [TAU*j/30 for j in range(31)]],k,1.8); s.line([(x+31*math.cos(a),31*math.sin(a),0) for a in [math.pi+math.pi*j/14 for j in range(15)]],k,1.8); [s.line([(x+10,-29,j*16),(x+22,-22,j*16)],k,1.3) for j in (1,2,3,4)]; s.text(it[i].v,x,0,109,90,14.5,1,NAVY)
    return s.cols(it)
@t('coinbars','동전 탑 비교','금액 예산 비용 규모 견주기',2,6,1)
def _(it,ti):
    s=Sc(); n=len(it); M=max(i.f for i in it)
    for i,x in enumerate(X(n)): k=max(1,round(15*it[i].f/M)); s.new(0).shadow(x+4,0,34,18); s.coin(x,0,0,27,k); s.text(it[i].v,x,0,k*5.2+27,100,14.5,1,NAVY)
    return s.cols(it)
@t('risingpie','높이 다른 파이','비율과 중요도를 함께 비중 우선',3,6,1)
def _(it,ti):
    s=Sc(); n=len(it); A=[]; g=360/n; M=max(i.f for i in it)
    for i in sorted(range(n),key=lambda i:-math.sin(math.radians(90-g*(i+.5)))): m=math.radians(90-g*(i+.5)); h=max(2,88*it[i].f/M); s.new(math.sin(m)*90).prism(sector(0,130,90-g*(i+1)+1,90-g*i-1),358,0,0,h,C(i)); s.new(-300); s.text(it[i].v,358+84*math.cos(m),84*math.sin(m),h,64,14,1,'#ffffff' if dk(C(i)) else INK); A.append((i,(358+118*math.cos(m),118*math.sin(m),h)))
    return s.sides(it,[p for _,p in sorted(A)])
@t('tiles100','백 칸 타일','백 명 중 몇 명 퍼센트 비율',2,5,1)
def _(it,ti):
    s=Sc(); n=len(it); S=sum(i.f for i in it); T_=max(S,100) if S>40 else S; L=[]; [L.extend([i]*round(100*a.f/T_)) for i,a in enumerate(it)]; L=(L+[-1]*100)[:100]; A={}
    for k in range(100): r,c=divmod(k,10); x,y=rot([((c-4.5)*17,(4.5-r)*17)],45)[0]; i=L[k]; s.new(y).box(170+x,y,0,15,15,9 if i>=0 else 3,C(i) if i>=0 else '#dfe6ec',45); A.setdefault(i,(170+x,y,9))
    return s.right([It((a.n+(f'  {a.v}' if a.v else ''),a.d)) for a in it])
@t('stackcyl','한 기둥에 쌓기','전체 가운데 차지하는 몫 누적 비율',2,6,1)
def _(it,ti):
    s=Sc(); n=len(it); Q=_cum(it); H=190; A=[]; s.new(0).shadow(176,0,84,50)
    for j in range(n-1,-1,-1): a,b=Q[j]; z=H*(1-b); h=H*(b-a); s.cyl(170,0,z,66,h,C(j)); s.text(it[j].v,170,-66,z+h/2,90,14,1,'#ffffff' if dk(C(j)) else INK) if h>13 else 0; A.append((170+60,-26,z+h/2))
    return s.right(it,A[::-1])
@t('peoplerow','열 명 가운데','열 명 중 몇 명 참여율 응답 비율',2,4,1)
def _(it,ti):
    s=Sc(); n=len(it)
    for i in range(n):
        z=-i*62; k=int(it[i].f/10+.5) if it[i].f>10 or '%' in str(it[i].v) else int(it[i].f+.5)
        for j in range(10): s.new(i*-10).person(20+j*33,0,z,.92,C(i) if j<k else '#d3dbe2',skin=SK if j<k else '#e6ebef',hair='#4a3a38' if j<k else '#c7d0d8')
        s.new(-99); s.text(it[i].v,378,0,z+22,60,17,1,NAVY)
    b=s.bbox(); H=b[3]-b[1]+6; g=G(H); s._emit(g,0,3-b[1])
    for i in range(n): y=s.P(0,0,-i*62+26)[1]+3-b[1]; g.t(it[i].n,424,y-18,290,13.2,1,'#1d2f45','left'); g.t(it[i].d,424,y+1,290,11.4,0,'#444444','left') if it[i].d else 0
    return g.out()
@t('landblocks','땅 나누기 블록','넓이로 견주는 규모 비중 배분',2,5,1)
def _(it,ti):
    s=Sc(); n=len(it); S=sum(i.f for i in it); o=sorted(range(n),key=lambda i:-it[i].f); x0,y0,w,h=-88,-88,176,176; A={}; rem=S
    for k,i in enumerate(o):
        f=it[i].f/rem; last=k==n-1
        if last: R=(x0,y0,w,h)
        elif w>=h: R=(x0,y0,w*f,h); x0+=w*f; w*=1-f
        else: R=(x0,y0+h*(1-f),w,h*f); h*=1-f
        rem-=it[i].f; cx,cy=R[0]+R[2]/2,R[1]+R[3]/2; X_,Y_=rot([(cx,cy)],45)[0]; z=18; s.new(Y_).box(170+X_,Y_,0,R[2]-4,R[3]-4,z,C(i),45); A[i]=(170+X_,Y_,z); s.text(it[i].v,170+X_,Y_,z,60,13,1,'#ffffff' if dk(C(i)) else INK)
    return s.right(it)

grp('묶음과 분류')
@t('openboxes','열린 상자','종류별로 담은 꾸러미 구성품 지원',3,5)
def _(it,ti):
    s=Sc(); n=len(it); K=[lambda x:s.book(x-4,4,24,26,20,8,CO),lambda x:s.ball(x,4,38,12,YL),lambda x:s.doc(x,8,20,24,32),lambda x:s.gear(x,6,36,15,TEAL),lambda x:s.bulb(x,6,20,.5)]
    for i,x in enumerate(X(n)): b=rot(rect(56,46),35); s.new(5).face([(x+a,y,32) for a,y in b],mix(WD2,'#14233a',.35)); K[i](x); s.new(1).box(x,0,0,56,46,34,C(i),35); s.cur.pop(); 
    for i,x in enumerate(X(n)):
        b=rot(rect(56,46),35); s.new(0); q=[(x+a,y,34) for a,y in b]; o=lambda p,m,d:(p[0]+m[0]*d,p[1]+m[1]*d,p[2]-7); 
        for a,b_ in ((0,1),(3,0)): e=(q[b_][0]-q[a][0],q[b_][1]-q[a][1]); l=math.hypot(*e); m=(e[1]/l,-e[0]/l); s.face([q[a],q[b_],o(q[b_],m,15),o(q[a],m,15)],mix(C(i),'#ffffff',.3),(m[0],m[1],1.4))
        s.num(i+1,x+3,-30,12,NAVY,20)
    return s.cols(it)
@t('shelf','벽 선반','나란히 놓인 자료 갈래 목록 비치',3,5)
def _(it,ti):
    s=Sc(); n=len(it); s.new(9).box(358,26,0,700,6,112,'#eef3f7'); s.box(358,0,8,700,46,7,WD); s.box(358,0,66,700,46,6,WD); q=X(n,10)
    for i,x in enumerate(q): s.new(0); [s.stand(x-34+j*15,4,15,24,36-(j*7)%11,12,C(i+(j%2)*3)) for j in range(4)]; s.new(-1); [lambda:s.pot(x,0,72,.8,C(i)),lambda:s.trophy(x,0,72,.6),lambda:s.clock(x,0,90,17,C(i)),lambda:s.bulb(x,0,72,.55),lambda:s.gear(x,0,90,18,C(i))][i](); (s.sprout(x,0,90,.6,1) if i==0 else 0); s.num(i+1,x+34,-24,12,NAVY,18)
    return s.cols(it,q)
@t('baskets','바구니와 공','골라 담은 묶음 분류 과목 자원',3,6)
def _(it,ti):
    s=Sc(); n=len(it)
    for i,x in enumerate(X(n)): s.new(0).lathe([(24,0),(34,30)],x,0,0,WD); [s.line([(x+(24+10*h/30)*math.cos(a),(24+10*h/30)*math.sin(a),h) for a in [math.pi+math.pi*j/16 for j in range(17)]],WD2,1.6) for h in (8,16,24)]; s.face([(x+a,b,30.2) for a,b in ngon(31)],mix(WD2,'#14233a',.3)); [s.ball(x+a,b,z,11,C(i)) for a,b,z in ((-13,8,36),(13,8,36),(0,-6,37),(0,4,50))]; s.new(-1); s.num(i+1,x,-34,14,NAVY,19)
    return s.cols(it)
@t('folders3','서류철','문서 묶음 제출 서류 갈래 정리',3,5)
def _(it,ti):
    s=Sc(); n=len(it); w=min(98,W/n-34)
    for i,x in enumerate(X(n)): s.new(3).up(mv(rrect(w,62,5),0,33),x,10,0,C(i),4,-14); s.on([(-w/2+4,62),(-w/2+40,62),(-w/2+34,72),(-w/2+10,72)],tone(C(i),_L)); s.new(2); [s.up(mv(rect(w-12,58),0,34+4*j),x+3,7-3*j,0,'#eef4fa',1,-14) for j in (1,0)]; s.new(1).up(mv(rrect(w,50,5),0,26),x,-4,0,mix(C(i),'#ffffff',.12),3,-14); s.new(0); s.text(it[i].v or f'{i+1}',x+2,-8,26,w-16,15 if not it[i].v else 13,1,'#ffffff' if dk(C(i)) else INK)
    return s.cols(it)
@t('mailboxes','우편함','창구별 접수 문의 전달 소통',3,6)
def _(it,ti):
    s=Sc(); n=len(it)
    for i,x in enumerate(X(n)): s.new(1).box(x,0,0,9,9,34,WD2); s.new(0).up([(-20,0),(20,0),(20,18)]+[(20*math.cos(math.radians(a)),18+16*math.sin(math.radians(a))) for a in range(20,180,20)]+[(-20,18)],x,-16,34,C(i),34,-24); s.on(mv(rect(24,4),0,20),INK); s.up(rect_z(24,16),x+10,-20,64,'#f3f8fc',2,-24) if 0 else None; s.on([(-11,3),(11,3),(11,14),(-11,14)],'#ffffff'); s.onl([(-11,14),(0,8),(11,14)],'#8fa6b8',1.3); s.rod((x+26,-6,50),(x+26,-6,70),CO,3); s.box(x+30,-6,66,9,3,7,CO); s.num(i+1,x-6,-18,64,NAVY,17) if 0 else None
    return s.cols(it)
@t('trays','층층 쟁반','단계별로 담긴 처리함 분류 대기',3,4)
def _(it,ti):
    s=Sc(); n=len(it); A=[]
    for j in range(n): i=n-1-j; z=j*46; s.new(-j).box(170,0,z,190,110,5,C(i),20); b=rot(rect(190,110),20); s.new(-j-.5); [s.doc(120+k*40,6-k*3,z+5,30,34,WH,-24,3,C(i+k)) for k in range(4-j%2)]; s.new(-j-.8); A.append((170+88,-4,z+5)); [s.line([(170+b[k][0]*.96,b[k][1]*.96,z+5),(170+b[k][0]*.96,b[k][1]*.96,z+46)],ST,3) for k in (0,1,3)] if j<n-1 else 0
    return s.right(it,A[::-1])
@t('lunchbox','칸막이 도시락','골고루 담은 구성 영역 균형 편성',3,6)
def _(it,ti):
    s=Sc(); n=len(it); s.new(99).prism(rrect(336,190,24),358,0,0,24,WD); s.face([(358+a,b,24.2) for a,b in rrect(318,172,18)],mix(WD2,'#14233a',.2)); A=[]; r=[(n+1)//2,n//2]; k=0
    for j,m in enumerate(r):
        for i in range(m): w=306/m; x,y=358-153+w*(i+.5),42 if j==0 else -42; s.new(y).prism(rrect(w-8,74,10),x,y,18,9,mix(C(k),'#ffffff',.45)); [s.ball(x+a*min(20,w*.2),y+b*13,30,8.5,C(k)) for a,b in ((-1,1),(1,1),(0,-.2),(-1.3,-1),(1.3,-1))]; s.num(k+1,x,y-1,40,NAVY,18); A.append((x,y-24 if j else y+24,28)); k+=1
    return s.sides(it,A)
@t('gardenbeds','텃밭 이랑','가꾸는 영역 지역별 과제 돌봄',3,5)
def _(it,ti):
    s=Sc(); n=len(it); w=W/n-24
    for i,x in enumerate(X(n)): s.new(5).box(x,0,0,w,66,13,WD); s.box(x,0,13,w-9,56,1.5,'#7a5234'); s.new(0); [[(s.sprout(x+(a-1)*w*.28,14-28*b,14,.55,2) if i%3==0 else s.ball(x+(a-1)*w*.28,14-28*b,20,8.5,[CO,GR,ORG][i%3]) if i%3==1 else (s.rod((x+(a-1)*w*.28,14-28*b,14),(x+(a-1)*w*.28,14-28*b,30),'#4f9a43',2.4),s.ball(x+(a-1)*w*.28,14-28*b,33,6.5,C(i+a)))) for a in range(3)] for b in range(2)]; s.new(-1).rod((x-w*.42,-34,0),(x-w*.42,-34,28),WD2,3); s.box(x-w*.42,-35,20,26,2,14,CR); s.num(i+1,x-w*.42,-37,27,NAVY,15)
    return s.cols(it)
@t('lockers','사물함','개인별 구역별 배정 보관 구분',3,6)
def _(it,ti):
    s=Sc(); n=len(it); w=640/n; s.new(9).box(358,20,-6,652,46,6,NAVY)
    for i,x in enumerate(X(n,38)): s.new(3).box(x,20,0,w-2,42,104,C(i)); f=-1.3; [s.line([(x-w*.22,f,z),(x+w*.22,f,z)],mix(C(i),'#14233a',.4),2) for z in (90,84,78)]; s.box(x+w*.32,-2,42,4,3,13,ST); s.num(i+1,x,-2,58,NAVY,21)
    return s.cols(it,X(n,38))
@t('jars','유리병 저장고','모아 두는 자료 저장 재료 비축',3,6)
def _(it,ti):
    s=Sc(); n=len(it); s.new(20).box(358,0,-8,700,64,8,WD)
    for i,x in enumerate(X(n)): s.new(0).lathe([(24,0),(28,6),(28,44)],x,0,0,mix(C(i),'#ffffff',.25)); [s.ball(x+a,-16,z,7,C(i)) for a,z in ((-12,12),(4,10),(14,20),(-4,26),(-14,32),(10,36))]; k='#9fb2c4'; s.line([(x-30,0,0),(x-31,0,50),(x-22,0,58),(x-22,0,62)],k,1.8); s.line([(x+30,0,0),(x+31,0,50),(x+22,0,58),(x+22,0,62)],k,1.8); s.cyl(x,0,60,24,9,C(i+1)); s.num(i+1,x,0,69,NAVY,18)
    return s.cols(it)

grp('거르기와 모으기')
def bands(s,pr,x,cs): [s.lathe([a,b],x,0,0,c) for a,b,c in zip(pr,pr[1:],cs)]
@t('funnel3','깔때기','걸러서 남기는 선발 모집 전환 단계별 인원',3,5)
def _(it,ti):
    s=Sc(); n=len(it); H=176; R=lambda u:24+110*u; s.new(0).lathe([(13,-26),(15,0)],170,0,0,ST); A=[]
    for j in range(n): i=n-1-j; z0,z1=H*j/n+(3 if j else 0),H*(j+1)/n; s.lathe([(R(j/n),z0),(R((j+1)/n),z1)],170,0,0,C(i)); A.append((170+R((j+.6)/n)*.93,-20,z0+(z1-z0)*.55))
    s.face([(170+a,b,H+.2) for a,b in ngon(120)],mix(C(0),'#14233a',.4)); [s.ball(170+a,b,H+6+c,9,C(k+1)) for k,(a,b,c) in enumerate(((-50,20,0),(-20,-20,4),(30,10,2),(58,-24,0),(4,30,16)))]; s.new(-1).ball(170,-6,-40,9,YL); return s.right(it,A[::-1])
@t('sieves','겹친 체','점점 촘촘하게 거르는 심사 검수 단계',3,4)
def _(it,ti):
    s=Sc(); n=len(it); A=[]; W_=6
    for j in range(n):
        i=n-1-j; z=j*56; r=92; s.new(-j*2).lathe([(r,z),(r,z+16)],170,0,0,C(i)); s.face([(170+a,b,z+16.2) for a,b in ngon(r-5)],mix(C(i),'#ffffff',.62)); m=4+i*2
        for k in range(1,m): u=-1+2*k/m; h=(r-6)*math.sqrt(1-u*u); s.line([(170+u*(r-6),-h,z+16.6),(170+u*(r-6),h,z+16.6)],mix(C(i),'#14233a',.12),1.1); s.line([(170-h,u*(r-6),z+16.6),(170+h,u*(r-6),z+16.6)],mix(C(i),'#14233a',.12),1.1)
        s.new(-j*2-1); [s.ball(170+a,b,z+16+(12-2.4*i),12-2.6*i,YL) for a,b in [(-40,16),(30,28),(-6,-14),(44,-20),(-46,-32),(4,44)][:6-i]]; A.append((170+r*.9,-24,z+9))
    return s.right(it,A[::-1])
@t('dam','댐과 수문','모아 두었다 내보내는 관리 조절 예산',3,5)
def _(it,ti):
    s=Sc(); n=len(it); s.new(90).water(358,86,680,100,58); s.new(50).box(358,20,0,690,30,86,ST); q=X(n,40)
    for i,x in enumerate(q): s.new(20).box(x,2,26,56,8,34,C(i)); s.new(19).face([(x-22,-3,28),(x+22,-3,28),(x+30,-34,2),(x-30,-34,2)],WA,(0,-.8,.6)); [s.line([(x+a,-4,26),(x+a*1.3,-32,4)],'#ffffff',1.5) for a in (-12,2,14)]; s.num(i+1,x,-3,48,NAVY,20)
    s.new(18).water(358,-62,690,64); return s.cols(it,q)
@t('streams','모이는 물줄기','여러 갈래가 하나로 합쳐지는 통합 의견 수렴',3,5)
def _(it,ti):
    s=Sc(); n=len(it); s.new(99).box(170,10,-10,320,250,10,GD); A=[]
    for i in range(n): x=170+(i-(n-1)/2)*(270/(n-1)); s.new(90).flat(strip(curve([(x,128),(x*.8+34,70),(170+(x-170)*.25,20),(170,-20)],8),17),0,0,-1,2,WA); s.new(60).cyl(x,112,0,17,9,C(i)); s.num(i+1,x,112,9,NAVY,18); A.append((x,104,9))
    s.new(50).prism(ngon(74,30,52),170,-52,-1,2,WA); [s.line([(130+k*28,-52+6*(k%2),1.4),(148+k*28,-50+6*(k%2),1.4)],'#ffffff',2) for k in range(3)]; s.new(-60).ship(176,-60,0,.62,CO); s.new(0).tree(44,-60,0,.7); s.tree(300,-50,0,.7,kind=1); s.text(ti or '',170,-52,2,100,13); return s.right(it)
@t('lens','돋보기 살피기','자세히 들여다보는 분석 진단 조사',3,5)
def _(it,ti):
    s=Sc(); n=len(it); K=[lambda x,z:s.up(sc(CHECK,14),x,-9,z,GR,2,0),lambda x,z:[s.up(mv(rect(7,8+k*8),-11+k*11,-14+(8+k*8)/2),x,-9,z,C(k),2,0) for k in range(3)],lambda x,z:s.person(x,-10,z-22,.72,TEAL),lambda x,z:s.up(star(15),x,-9,z,YL,2,0),lambda x,z:s.up(sc(HEART,14),x,-9,z,CO,2,0)]
    for i,x in enumerate(X(n)): s.new(5).shadow(x+4,0,32,14); s.new(0).glass(x-6,0,58,31,C(i)); s.new(-1); K[i](x-6,57)
    return s.cols(it)
@t('hourglass','모래시계','남은 시간 기한 마감 단계별 소요',3,4)
def _(it,ti):
    s=Sc(); n=len(it); s.new(0); [s.rod((170+a,b,8),(170+a,b,186),WD,6) for a,b in ((-62,20),(62,20))]; s.cyl(170,0,0,76,10,WD2); s.lathe([(56,10),(56,34),(40,68),(7,96)],170,0,0,'#e3f2fb'); s.lathe([(50,12),(30,38),(4,56)],170,0,0,YL); s.line([(170,-6,56),(170,-6,98)],YL,3); s.lathe([(7,96),(40,124),(56,158),(56,182)],170,0,0,'#e3f2fb'); s.lathe([(6,99),(37,126),(48,150)],170,0,0,YL); s.cyl(170,0,182,76,10,WD2); s.rod((170-66,-30,10),(170-66,-30,184),WD,6); s.rod((170+66,-30,10),(170+66,-30,184),WD,6); A=[(170+30,-30,166),(170+22,-20,128),(170+3,-7,84),(170+22,-26,32)]; A=[A[0],A[2],A[3]] if n==3 else A; return s.right(it,A)
@t('gates','개찰구','통과 조건 확인 입장 자격 심사',3,5)
def _(it,ti):
    s=Sc(); n=len(it); s.new(99).box(358,0,-6,704,120,6,'#dfe6ec'); w=704/n
    for i,x in enumerate(X(n)):
        s.new(9).box(x-w*.32,0,0,22,84,46,C(i)); s.box(x-w*.32,-30,46,18,18,4,NAVY); s.new(1).face([(x-w*.32+12,6,12),(x-w*.32+12+w*.3,6,12),(x-w*.32+12+w*.3,6,38),(x-w*.32+12,6,38)],mix(C(i),'#ffffff',.55),(0,-1,0)); s.num(i+1,x-w*.32,-43,24,NAVY,19); s.new(-5 if i%2 else 30).person(x+w*.12,-26 if i%2 else 34,0,.95,C(i+3))
    return s.cols(it)
@t('magnetpull','자석으로 끌기','끌어모으는 유입 관심 참여 모집',3,5)
def _(it,ti):
    s=Sc(); n=len(it); s.new(0).up(rot([(27*1.7,-34*1.7)]+[(27*1.7*math.cos(a),27*1.7*math.sin(a)) for a in [math.pi*k/14 for k in range(15)]]+[(-27*1.7,-34*1.7),(-13*1.7,-34*1.7)]+[(13*1.7*math.cos(a),13*1.7*math.sin(a)) for a in [math.pi*(1-k/14) for k in range(15)]]+[(13*1.7,-34*1.7)],90),74,0,70,CO,18,0); [s.on(rot([(a*22,-58),(a*46,-58),(a*46,-42),(a*22,-42)],90),'#dfe5ea') for a in (1,-1)]; A=[]
    for i in range(n): x=176+36*(i%2)+30*(i//2) if 0 else 190+(i%2)*78; z=128-i*(112/(n-1)); s.new(-i).ball(x,0,z,15,C(i) if i!=3 else C(5)); s.num(i+1,x,-1,z,NAVY,18); [s.line([(x-24-k*9,0,z+a),(x-20-k*9,0,z+a)],'#9fb2c4',2) for k in (0,1) for a in (-5,5)]; A.append((x+12,-3,z))
    return s.right(it,A)
@t('narrowroad','좁아지는 길','넓게 듣고 좁혀 정하는 의견 수렴 결정 후보 압축',3,5)
def _(it,ti):
    s=Sc(); n=len(it); w=640/n; D_=lambda x:150-118*x/640; q=[22+w*(i+.5) for i in range(n)]
    for i,x in enumerate(q):
        a,b=w*i,w*(i+1)-4; s.new(200).flat([(22+a,-D_(a)/2),(22+b,-D_(b)/2),(22+b,D_(b)/2),(22+a,D_(a)/2)],0,0,0,8,C(i)); s.num(i+1,x+w*.3,-D_(a+w*.8)/2+13,8,NAVY,18); m=max(1,round(9*(1-i/(n-1))**1.4)+0); d=D_(a+w*.4)-34
        for k in range(m): c,r=k//3,k%3; R_=min(3,m-c*3); y=(r-(R_-1)/2)*(d/3); xx=x-w*.14+(c-(math.ceil(m/3)-1)/2)*26; s.new(y).person(xx,y,8,.6 if m>1 else .95,C(i+k+1))
    s.new(-90).flag(676,0,0,60,CO); s.new(-91); return s.cols(it,q)
@t('sorter','갈라 담는 분류기','한 곳에서 나누어 보내는 접수 배정 분기',3,5)
def _(it,ti):
    s=Sc(); n=len(it); q=X(n,30); s.new(90).box(358,96,44,120,52,54,NAVY); s.text(ti or '접수',358,69,70,100,15,1,'#ffffff'); s.new(95).doc(338,120,92,26,30,WH,0,2); s.doc(368,124,92,26,30,WH,0,2,CO)
    for i,x in enumerate(q): s.new(60).face([(358+(x-358)*.14-9,69,46),(358+(x-358)*.14+9,69,46),(x+18,-4,26),(x-18,-4,26)],mix(C(i),'#ffffff',.35),(0,-.4,1)); s.new(0).box(x,-26,0,64,44,30,C(i)); s.face([(x+a*28,-26+b*18,30.3) for a,b in ((-1,-1),(1,-1),(1,1),(-1,1))],mix(C(i),'#14233a',.4)); s.box(x,-30,24,30,20,8,WH,20); s.num(i+1,x,-49,14,NAVY,20)
    return s.cols(it,q)

grp('기준과 판정')
@t('traffic','신호등','초록 노랑 빨강 판정 상태 경보 기준',3,3)
def _(it,ti):
    s=Sc(); s.new(5).box(170,14,-6,120,70,6,'#dfe5ea'); s.rod((170,14,0),(170,14,40),ST,12); s.new(0).up(mv(rrect(78,196,16),0,98),170,0,34,INK,26,-14); A=[]
    for i,c in enumerate(('#5aa83a','#e0b000','#d9534f')): z=196-32-i*66; s.on(mv(ngon(27,30),0,z),'#0f1c2b'); s.on(mv(ngon(23,30),0,z),tone(c,(0,-.7,.5))); s.on(mv(ngon(9,20,6),-8,z+10),mix(c,'#ffffff',.6)); p=s.F((20,z)); A.append(p)
    return s.right(it,A,cs=['#5aa83a','#e0b000','#d9534f'])
@t('gauge','계기판','지금 어디쯤인지 수준 측정 점수 구간',3,5)
def _(it,ti):
    s=Sc(); n=len(it); s.new(0).up([(-150,-14),(150,-14)]+[(150*math.cos(a),150*math.sin(a)) for a in [math.pi*k/30 for k in range(31)]],170,0,20,WH if 0 else '#eef3f7',14,0); A=[]
    for i in range(n): b,a=180-180*i/n,180-180*(i+1)/n; s.on(sector(88,140,a+.8,b-.8),tone(C(i),(-.2,-.8,.45))); m=math.radians((a+b)/2); s.num(i+1,170+114*math.cos(m),-1,20+114*math.sin(m),NAVY,20); A.append((170+138*math.cos(m),-1,20+138*math.sin(m)))
    k=math.radians(180-180*(n-.6)/n); s.new(-1).up([(8*math.sin(k),-8*math.cos(k)),(104*math.cos(k),104*math.sin(k)),(-8*math.sin(k),8*math.cos(k))],170,-4,20,CO,4,0); s.up(ngon(14,24),170,-6,20,INK,5,0); s.text(ti or '',170,-2,2,100,13,1,NAVY); return s.right(it)
@t('bullseye','누운 과녁','가까울수록 중요한 목표 핵심 범위 대상',3,5)
def _(it,ti):
    s=Sc(); n=len(it); s.new(0).cyl(170,0,0,160,12,ST); A=[]
    for j in range(n): i=n-1-j; r=156*(1-j/n); s.face([(170+a,b,12.2+j*.1) for a,b in ngon(r,40)],C(i)); A.append((170+(r-78/n)*.86,-(r-78/n)*.5,13))
    s.new(-1).rod((170,0,14),(214,30,96),WD2,5); [s.face([(214,30,96),(214+a,30+4,96+b),(224+a,37,112+b),(222,36,112)],CO,(0,-1,.3)) for a,b in ((14,2),(-10,6))]; return s.right(it,A[::-1])
@t('rulers','긴 자','길이로 재는 척도 단계 등급 구간',3,6)
def _(it,ti):
    s=Sc(); n=len(it); w=690/n; s.new(5)
    for i,x in enumerate(X(n,13)): s.box(x,0,0,w,54,14,C(i)); [s.line([(x-w/2+w*k/5,-27,14.3),(x-w/2+w*k/5,-27+(20 if k==0 else 11),14.3)],INK,1.8 if k==0 else 1.2) for k in range(5)]; s.num(i+1,x,8,14,NAVY,20)
    s.new(-1).pencil(X(n,13)[-1]-24,-30,18,96,YL,38,6); return s.cols(it,X(n,13))
@t('thermo','온도계','열기와 만족 수준 정도 상태 단계',3,5)
def _(it,ti):
    s=Sc(); n=len(it); s.new(5).up(mv(rrect(150,226,18),0,113),170,12,0,'#e9f0f6',8,0); s.new(0).lathe([(17,40),(17,196),(12,206),(2,210)],150,0,0,'#f7fbfe'); A=[]; h=150/n
    for j in range(n): i=n-1-j; s.lathe([(10,46+j*h),(10,46+(j+1)*h)],150,-9,0,C(i)); s.new(-1).line([(172,-10,46+(j+1)*h),(190,-10,46+(j+1)*h)],INK,1.6); s.line([(172,-10,46+(j+.5)*h),(182,-10,46+(j+.5)*h)],INK,1.2); A.append((186,-10,46+(j+.5)*h))
    s.ball(150,-8,28,27,CO); return s.right(it,A[::-1])
@t('podium3','시상대','일이삼 순위 우선순위 우수 선정',3,3)
def _(it,ti):
    s=Sc(); s.new(9).box(358,0,-6,520,96,6,'#dfe6ec'); q=[358,206,510]
    for i,(x,h) in enumerate(zip(q,(84,58,40))): s.new(0).box(x,0,0,148,76,h,[YL,ST,ORG][i]); s.text(str(i+1),x,-38,h/2,60,30,1,INK); s.new(-1).person(x,0,h,1.05,C([0,2,3][i])); s.trophy(x+36,6,h,.6) if i==0 else s.flag(x+34,4,h,40,C([0,2,3][i]),18)
    d=[it[1],it[0],it[2]]; return s.cols(d,[206,358,510],148)
@t('clipboard','점검판','빠짐없이 확인하는 체크리스트 점검 항목',3,6)
def _(it,ti):
    s=Sc(); n=len(it); H=36*n+36; s.new(0).shadow(180,10,100,30); s.up(mv(rrect(190,H,10),0,H/2),170,0,0,WD,9,-14); s.on(mv(rect(168,H-26),0,H/2-4),'#ffffff'); s.up(mv(rrect(66,20,5),0,H-4),170,-3,0,ST,6,-14); A=[]; s.new(-1); s.F=lambda q,d=0,co=math.cos(math.radians(-14)),si=math.sin(math.radians(-14)):(170+q[0]*co-d*si,-1+q[0]*si+d*co,q[1])
    for i in range(n): z=H-46-i*36; s.on(mv(rect(22,22),-62,z),tone(C(i),(-.2,-.8,.4))); s.on(mv(sc(CHECK,9),-62,z),'#ffffff'); s.onl([(-40,z+5),(62-(i%3)*14,z+5)],'#8fa6b8',3); s.onl([(-40,z-6),(40-(i%2)*18,z-6)],'#cfdae3',2.4); A.append(s.F((70,z)))
    return s.right(it,A)
@t('stampdoc','도장 찍는 문서','승인 결재 확정 검수 완료 절차',3,5)
def _(it,ti):
    s=Sc(); n=len(it)
    for i,x in enumerate(X(n)): s.new(9).box(x,0,0,78,72,5,'#eaf1f7',18); s.box(x+1,-1,5,66,60,1,WH,18); s.face([(x-6+a,-4+b,6.4) for a,b in ngon(20,28)],mix(C(i),'#ffffff',.6)); s.new(0).cyl(x-6,-4,16+(i%2)*6,17,8,C(i)); s.lathe([(8,24+(i%2)*6),(6,38+(i%2)*6)],x-6,-4,0,WD2); s.ball(x-6,-4,46+(i%2)*6,10,WD); s.num(i+1,x+24,-22,7,NAVY,18)
    return s.cols(it)
@t('starpoles','별점 기둥','별 개수로 매기는 평가 등급 만족도',3,6)
def _(it,ti):
    s=Sc(); n=len(it)
    for i,x in enumerate(X(n)): k=int(it[i].f) if 1<=it[i].f<=5 and '%' not in str(it[i].v) else min(5,i+1); s.new(0).cyl(x,0,0,28,9,C(i)); s.rod((x,0,9),(x,0,20+k*22),ST,4); [s.up(star(12.5),x,-4,24+j*22,YL if j<k else ST,5,-10) for j in range(k)]
    return s.cols(it)
@t('highjump','높이뛰기 바','단계마다 올라가는 통과 기준 목표치',3,5)
def _(it,ti):
    s=Sc(); n=len(it); w=W/n
    for i,x in enumerate(X(n)): h=26+19*i; s.new(5).box(x,16,0,w-34,34,9,mix(C(i),'#ffffff',.3)); [s.rod((x+a*(w/2-22),-6,0),(x+a*(w/2-22),-6,h+14),ST,4) for a in (-1,1)]; s.new(0).rod((x-w/2+18,-9,h),(x+w/2-18,-9,h),C(i),6); s.num(i+1,x,-10,h,NAVY,19); (s.new(-3).person(x,-26,0,.72,C(i+3)) if i==0 else s.up(rot(arrowp(20,13),90),x,0,h+14,'#c3d3e0',3,0))
    return s.cols(it)

grp('안전과 위험 대비')
@t('shields','줄지은 방패','지키는 보안 보호 장치 안전',3,6)
def _(it,ti):
    s=Sc(); n=len(it)
    for i,x in enumerate(X(n)): s.new(1).shadow(x+4,4,28,12); s.new(0).shield(x,0,0,1.06,C(i),0); s.num(i+1,x,-2,38,NAVY,24)
    return s.cols(it)
@t('umbrella3','큰 우산','비를 막아 주는 보호 지원 보험 대책',3,6)
def _(it,ti):
    s=Sc(); n=len(it); s.new(99).prism(ngon(150,40,80),358,-10,-5,5,'#dfe9f0'); s.new(0).rod((358,0,0),(358,0,140),WD2,6); m=n*2; A=[]
    s.new(-90); pr=[(158,104),(140,128),(98,150),(46,162),(4,166)]
    for k in range(n): a0,a1=360-180*k/n-0,360-180*(k+1)/n; ps=[(358+r*math.cos(math.radians(a)),r*.8*math.sin(math.radians(a)),z) for r,z in pr for a in ()]; L=[(358+r*math.cos(math.radians(a0)),r*.7*math.sin(math.radians(a0)),z) for r,z in pr]; R_=[(358+r*math.cos(math.radians(a1)),r*.7*math.sin(math.radians(a1)),z) for r,z in pr]; mm=math.radians((a0+a1)/2); E=[(358+152*math.cos(math.radians(a)),152*.7*math.sin(math.radians(a)),104+5*math.sin(math.pi*(a0-a)/(a0-a1))) for a in [a1+(a0-a1)*j/8 for j in range(1,8)]]; s.face(L[::-1]+E[::-1]+R_,C(n-1-k),(math.cos(mm),math.sin(mm),1)); A.append((358+104*math.cos(mm),104*.7*math.sin(mm),142))
    s.new(98).face([(358+158*math.cos(a),158*.7*math.sin(a),104) for a in [TAU*k/40 for k in range(40)]],mix(NAVY,'#ffffff',.25)); s.new(-1); [s.person(358+a,b,0,.82,C(k)) for k,(a,b) in enumerate(((-64,-20),(-26,-44),(32,-40),(70,-16)))]; s.new(-95); [s.line([(358+x,-60,z),(358+x-5,-60,z-15)],'#4aa3dc',2.4) for x,z in ((-160,210),(-110,230),(-40,238),(40,236),(112,226),(164,206))]
    A=A[::-1]; [s.num(i+1,*A[i],NAVY,19) for i in range(n)]; return s.sides(it,A)
@t('castle','성벽','겹겹이 막는 방어 보안 체계 관문',3,5)
def _(it,ti):
    s=Sc(); n=len(it); w=640/n; q=X(n,38); s.new(60).bldg(358,60,0,70,50,104,YL,0,3,3,roof=CO); s.flag(358,60,104,40,CO)
    for i,x in enumerate(q): s.new(5).box(x,0,0,w,30,56,mix(C(i),'#dfe5ea',.35)); [s.box(x-w/2+w*(k+.5)/4,-8,56,w/4*.56,14,10,mix(C(i),'#dfe5ea',.35)) for k in range(4)]; s.num(i+1,x,-16,30,NAVY,22)
    [s.new(0).cyl(38+k*w,-4,0,17,72,ST) and s.cone(38+k*w,-4,72,21,22,C(k)) for k in range(n+1)]; return s.cols(it,q)
@t('safetynet','안전망','떨어져도 받아 주는 대비 단계 보완',3,4)
def _(it,ti):
    s=Sc(); n=len(it); H=60+48*n; A=[]; s.new(60); [s.rod((170+a,20,0),(170+a,20,H),WD2,8) for a in (-138,138)]; s.new(-5).line([(32,20,H-4),(170,0,H-12),(308,20,H-4)],INK,2.6); s.new(-6).person(170,0,H-12,.95,CO); s.rod((122,-2,H+12),(218,-2,H+12),YL,3.6)
    for i in range(n): z=H-62-48*i; s.new(-i); P=lambda u,v:(170+u*136,v*46+10,z-16*(1-u*u)); s.face([P(-1,-1),*[P(k/5,-1) for k in range(-4,5)],P(1,-1),P(1,1),*[P(k/5,1) for k in range(4,-5,-1)],P(-1,1)],mix(C(i),'#ffffff',.55)); [s.line([P(k/6,-1),P(k/6,1)],C(i),1.3) for k in range(-6,7)]; [s.line([P(k/6,v) for k in range(-6,7)],C(i),1.3) for v in (-1,-.33,.33,1)]; A.append(P(.85,-.4))
    return s.right(it,A)
@t('conesrow','안전 고깔','주의할 곳 표시 위험 구간 예방 수칙',3,6)
def _(it,ti):
    s=Sc(); n=len(it); s.new(99).box(358,0,-6,706,72,6,'#66737f'); [s.box(20+i*48,-26,0,26,4,.5,YL) for i in range(15)]; q=X(n)
    for i,x in enumerate(q): s.new(0).cone_t(x,0,0,1.75); s.num(i+1,x,-16,10,NAVY,20); (s.new(1).tube([(x+8,0,46),((x+q[i+1])/2,-2,34),(q[i+1]-8,0,46)],CO,3.4) if i<n-1 else 0)
    return s.cols(it)
@t('vault','금고 문','단단히 잠근 개인정보 자료 보관 통제',3,5)
def _(it,ti):
    s=Sc(); n=len(it); s.new(9).box(170,20,-8,210,120,8,'#dfe5ea'); s.box(170,20,0,190,90,184,ST); s.new(0).up(ngon(78,40),170,-26,92,NAVY,10,0); s.on(ngon(66,40),mix(NAVY,'#ffffff',.25)); s.on(ngon(58,40),mix(NAVY,'#ffffff',.42)); A=[]
    for i in range(n): a=math.radians(90-360*(i+.5)/n); s.on(mv(ngon(13,24),44*math.cos(a),44*math.sin(a)),tone(C(i),(-.2,-.7,.5))); s.num(i+1,170+44*math.cos(a),-37,92+44*math.sin(a),NAVY,18); A.append((170+44*math.cos(a)+8,-37,92+44*math.sin(a)))
    s.new(-1); [s.rod((170,-38,92),(170+30*math.cos(a),-38,92+30*math.sin(a)),YL,5) for a in (.5,2.6,4.7)]; s.ball(170,-39,92,10,YL); return s.sides(it,A)
@t('breakwater','방파제와 등대','밀려오는 위험을 막는 대응 단계 완충',3,5)
def _(it,ti):
    s=Sc(); n=len(it); s.new(99).water(300,0,590,150); q=X(n,70); s.new(98).box(648,0,-6,134,150,16,GD); s.new(5).house(646,14,10,1,CR); s.lathe([(13,10),(9,64)],690,30,0,WH); s.lathe([(9,64),(9,72)],690,30,0,YL); s.cone(690,30,72,12,12,CO)
    for i,x in enumerate(q): xx=70+(500/n)*(i+.5); s.new(0).box(xx,0,-2,32,84,20+7*i,C(i)); s.num(i+1,xx,-42,8+3*i,NAVY,19); k=1-i/(n+.5); [s.new(-1).line([(xx-44+9*math.cos(t),y+0,3+14*k*math.sin(t)) for t in [math.pi*j/8 for j in range(9)]],'#ffffff',3*k+.8) for y in (-30,20)]
    return s.cols(it,[70+(500/n)*(i+.5) for i in range(n)],500/n-6)
@t('riskcubes','위험 높이 지도','가능성과 영향 위험도 매트릭스 관리',3,5)
def _(it,ti):
    s=Sc(); n=len(it); s.new(0); Q=[(3,3),(2,1),(1,3),(3,1),(1,1)]; A=[0]*n; cs=['#5aa83a','#e0b000','#d9534f']
    for r in range(3,0,-1):
        for c in range(1,4):
            v=r*c; x,y=rot([((c-2)*56,(r-2)*56)],45)[0]; h=8+v*7; k=cs[0] if v<3 else cs[1] if v<5 else cs[2]; s.new(y).box(170+x,y,0,52,52,h,mix(k,'#ffffff',.25),45); s.new(y-.5)
            if (r,c) in Q[:n]: i=Q.index((r,c)); s.num(i+1,170+x,y,h,NAVY,21); A[i]=(170+x+14,y,h)
    s.new(-200); s.text('가능성 →',170-70,-74,-16,80,11.5,1,'#444444'); s.text('영향 →',170+72,-74,-16,80,11.5,1,'#444444'); return s.right(it,A)
@t('dome','투명한 돔','안심하고 지내는 보호 환경 울타리',3,5)
def _(it,ti):
    s=Sc(); n=len(it); s.new(99).cyl(358,0,-8,156,8,GD); P=ring(n,92,84,90 if n%2 else 45); s.new(0); 
    for i,(x,y) in enumerate(P): s.new(y); [lambda:s.bldg(x,y,0,34,30,56,C(i),32,3,2),lambda:s.house(x,y,0,.95,CR,C(i)),lambda:s.tree(x,y,0,.95),lambda:(s.person(x-10,y,0,.8,C(i)),s.person(x+12,y-4,0,.75,YL)),lambda:s.up(star(17),x,y,24,YL,6)][i%5]()
    s.new(-300); k='#7fb6dc'; R=150; [s.line([s_ for s_ in [(358+R*math.cos(f)*math.cos(t),R*.96*math.cos(f)*math.sin(t),128*math.sin(f)) for f in [math.pi/2*j/14 for j in range(15)]]],k,1.8) for t in [math.pi+math.pi*j/5 for j in range(6)]]; [s.line([(358+R*math.cos(f)*math.cos(t),R*.96*math.cos(f)*math.sin(t),128*math.sin(f)) for t in [math.pi+math.pi*j/24 for j in range(25)]],k,1.8) for f in (0,.5,1.0)]; [s.num(i+1,x,y-8,2,NAVY,18) for i,(x,y) in enumerate(P)]; return s.sides(it,[(x+(16 if x>=358 else -16),y,20) for x,y in P])
@t('lifebuoys','구명튜브','빠진 사람을 건지는 이탈 방지 지원',3,6)
def _(it,ti):
    s=Sc(); n=len(it); s.new(99).water(358,0,712,120); g=W/n
    for i,x in enumerate(X(n)):
        y=14 if i%2 else -14; s.new(y); m=8; R=min(40,g*.4)
        for k in sorted(range(m),key=lambda k:-math.sin(TAU*(k+.5)/m)): s.prism(sector(R*.52,R,360*k/m,360*(k+1)/m,4),x,y,0,11,C(i) if k%2 else '#f4f8fb')
        s.new(y-60); s.num(i+1,x,y,4,NAVY,20)
    return s.cols(it)

grp('사람과 역할')
@t('orgtree','조직 단상','총괄과 팀 구성 조직도 보고 체계',3,5)
def _(it,ti):
    s=Sc(); n=len(it); q=X(n,20); s.new(99).cyl(358,70,62,64,24,NAVY); s.person(358,76,86,1.1,YL); s.text(ti or '총괄',358,6,73,100,14,1,'#ffffff')
    for i,x in enumerate(q): s.new(50).tube([(358,40,24),((358+x)/2,30,14),(x,14,6)],'#b9c9d6',5); s.new(0).cyl(x,-24,0,46,11,C(i)); [s.person(x+a,-20-b,11,.74,C(i)) for a,b in ((-16,0),(16,0),(0,12))]
    return s.cols(it,q)
@t('teamisles','팀 섬','팀마다 맡은 일 독립 운영 협업 구역',3,6)
def _(it,ti):
    s=Sc(); n=len(it); P=ring(n,126,116,90 if n%2 else 60); s.new(200).line([(x,y,1) for x,y in P+[P[0]]],'#b9c9d6',4)
    for i,(x,y) in enumerate(P): s.new(y).prism(ngon(44,14),x,y,0,10,C(i)); s.desk(x,y+4,10,34,16,10); s.person(x-14,y-10,10,.62,C(i+1)); s.person(x+14,y-12,10,.62,C(i+3)); s.num(i+1,x,y+6,28,NAVY,17)
    return s.sides(it,[(x+(34 if x>=358 else -34),y,8) for x,y in P])
@t('stagecrew','무대와 조명','드러나는 주역과 받치는 지원 발표 행사',3,5)
def _(it,ti):
    s=Sc(); n=len(it); s.new(99).box(358,50,0,640,6,120,NAVY); s.new(90).box(358,0,0,660,96,16,WD); q=X(n,40)
    for i,x in enumerate(q): s.new(80).up([(-6,92),(6,92),(38,0),(-38,0)],x,30,18,mix(YL,'#ffffff',.45),1,0); s.prism(ngon(34),x,10,16,1,mix(YL,'#ffffff',.55)); s.new(79).box(x,34,108,18,12,12,ST); s.new(0).person(x,4,17,1.2,C(i)); s.num(i+1,x,-48,8,NAVY,17)
    return s.cols(it,q)
@t('humanpyr','사람 탑','받쳐 주는 사람들 신뢰 팀워크 단계',3,3)
def _(it,ti):
    s=Sc(); s.new(99).cyl(170,0,-7,120,7,GD); A=[]
    for r,m in ((2,3),(1,2),(0,1)): [s.new(-(2-r)).person(170+(k-(m-1)/2)*52,-(2-r)*2,(2-r)*50,1.25,C(r)) for k in range(m)]; A.append((170+((m-1)/2)*52+12,-4,(2-r)*50+18))
    return s.right(it,A[::-1])
@t('lineup','이름표 단 사람들','전담 인력 담당자 소개 역할 분담',3,6)
def _(it,ti):
    s=Sc(); n=len(it); w=min(96,W/n-14)
    for i,x in enumerate(X(n)): s.new(1).shadow(x,2,24,12); s.person(x,0,0,1.6,C(i),hair=['#4a3a38','#2f3440','#6b4a33'][i%3]); s.new(0).box(x,-20,0,w,8,20,WH if 0 else mix(C(i),'#ffffff',.8)); s.text(it[i].v or f'{i+1}팀',x,-25,10,w-6,12.5,1,INK)
    return s.cols(it)
@t('counter','상담 창구','묻고 답하는 민원 헬프데스크 창구',3,5)
def _(it,ti):
    s=Sc(); n=len(it); q=X(n,16); w=684/n
    for i,x in enumerate(q): s.new(9).person(x,34,0,1.3,C(i)); s.new(5).box(x,0,0,w,32,38,mix(C(i),'#ffffff',.25)); s.box(x,0,38,w,38,4,WD); s.new(1).screen(x-26,2,42,26,18,NAVY,0,'#e8f4fd',0); s.num(i+1,x,-17,20,NAVY,21); s.new(-9).person(x+w*.27,-40,0,.95,C(i+3))
    return s.cols(it,q)
@t('mentors','이끄는 계단','선배가 후배를 돕는 멘토링 동반 성장',3,5)
def _(it,ti):
    s=Sc(); n=len(it); q=X(n,26); w=664/n
    for i,x in enumerate(q): h=14+20*i; s.new(3).box(x,0,0,w,66,h,C(i)); s.new(0).person(x-15,0,h,.92,C(i+3)); s.person(x+17,4,h,1.12,C(i+1)); s.rod((x-6,-6,h+18),(x+8,-4,h+20),SK,4); s.num(i+1,x,-33,h/2,NAVY,18)
    return s.cols(it,q)
@t('orchestra','지휘자와 연주자','조율하는 총괄 화음 협업 파트',3,6)
def _(it,ti):
    s=Sc(); n=len(it); s.new(300).prism(sector(0,166,0,180,20),358,-40,-6,6,WD); A=[]; g=180/n
    for i in range(n): a0,a1=180-g*i,180-g*(i+1); m=math.radians((a0+a1)/2); s.new(100+math.sin(m)*60).prism(sector(70,156,a1+2,a0-2),358,-40,0,8+6*0,mix(C(i),'#ffffff',.3)); [s.new(math.sin(math.radians(d))*r-40).person(358+r*math.cos(math.radians(d)),r*math.sin(math.radians(d))-40,8,.66,C(i)) for d,r in ((a1+g*.3,134),(a1+g*.7,134),((a0+a1)/2,96))]; A.append((358+146*math.cos(m),146*math.sin(m)-40,10)); s.new(-900); s.num(i+1,358+78*math.cos(m),78*math.sin(m)-40,9,NAVY,17)
    s.new(-60).cyl(358,-50,0,24,12,NAVY); s.person(358,-50,12,1.1,INK); s.rod((366,-60,38),(390,-62,58),WD,3); return s.sides(it,A)
@t('sharedbus','함께 탄 버스','같은 방향으로 가는 공동체 구성원',3,5)
def _(it,ti):
    s=Sc(); n=len(it); s.new(99).box(358,0,-6,712,96,6,'#66737f'); [s.box(30+i*60,-34,0,32,4,.6,WH) for i in range(12)]; s.new(0).box(352,0,14,610,56,84,YL); s.box(352,0,98,590,48,5,WH); w=520/n; q=[352-290+w*(i+.5)+14 for i in range(n)]
    for i,x in enumerate(q): f=-28.4; s.new(-1).face([(x-w*.42,f,46),(x+w*.42,f,46),(x+w*.42,f,88),(x-w*.42,f,88)],'#dff1fb',raw=1); s.person(x,-30,45,.93,C(i if i!=1 else 5)); s.num(i+1,x,-29,30,NAVY,19)
    s.new(-1).face([(600,-28.4,40),(646,-28.4,40),(646,-28.4,88),(600,-28.4,88)],'#dff1fb',raw=1); [s.cur.append(([(s.P(x,-30,12)[0]+a,s.P(x,-30,12)[1]+b) for a,b in ngon(r)],c,None,.4)) for x in (150,560) for r,c in ((18,INK),(8,'#cfd8e0'))]; return s.cols(it,q)
@t('speechrow','말풍선과 사람','현장의 목소리 의견 요구 인터뷰',3,5)
def _(it,ti):
    s=Sc(); n=len(it); w=W/n-14
    for i,x in enumerate(X(n)): s.new(1).shadow(x-w*.3,2,18,9); s.person(x-w*.3,0,0,1.15,C(i)); s.new(0).up([(-w*.3,6),(-w*.2,20),(w*.46,20),(w*.46,78),(-w*.36,78),(-w*.36,20),(-w*.32,20)],x,10,46,mix(C(i),'#ffffff',.72),7,0); s.new(-1); s.text(it[i].v if it[i].v and '%' not in str(it[i].v) else it[i].d or it[i].n,x+w*.05,8,95,w*.76,12,1,INK)
    return s.cols([It((a.n,)) for a in it])

grp('수업과 학교')
@t('classroom','교실','수업 장면 교사 학생 강의실 역할',3,4)
def _(it,ti):
    s=Sc(); n=len(it); s.new(200).box(358,0,-6,336,230,6,'#f0e2c8'); s.new(150).box(358,112,0,336,6,104,'#eef4f8'); s.up(mv(rrect(170,64,4),0,58),358,108,0,WD2,3,0); s.on(mv(rect(160,54),0,58),'#2f6b57'); s.text(ti or '오늘의 주제',358,107,60,150,14,1,'#fffffe'); s.new(80).person(276,84,0,1.25,CO); s.new(70).desk(430,70,0,52,26,22); s.laptop(430,70,26,28,ST)
    for r in range(2):
        for c in range(4): x,y=246+c*75,4-r*66; s.new(y+8).desk(x,y+8,0,42,20,17); s.box(x,y+8,21,17,11,1.5,WH); s.new(y-12).person(x,y-14,0,.86,C(r*4+c),hair=['#4a3a38','#2f3440','#6b4a33'][(r+c)%3])
    return s.sides(it,[(262,84,34),(430,60,26),(246,4,20),(471,-60,20)][:n],left=[0,2])
@t('popupbook','펼친 책 위 마을','이야기에서 현실로 독서 인문 상상 확장',3,5)
def _(it,ti):
    s=Sc(); n=len(it); s.new(99).obook(358,0,0,320,170,BLUE,CR); A=[]; q=[358+(i-(n-1)/2)*(272/n) for i in range(n)]
    for i,x in enumerate(q): y=22 if i%2 else -8; s.new(y); [lambda:s.tree(x,y,13,1.35),lambda:s.house(x,y,13,1.3,CR,CO),lambda:s.bulb(x,y,13,1.05),lambda:s.bldg(x,y,13,38,32,66,BLUE,32,3,2),lambda:s.rocket(x,y,13,.85)][i](); A.append((x,y-4,38)); s.num(i+1,x,y-30,16,NAVY,18)
    s.new(60).cloud(250,60,120,.7); s.cloud(470,60,130,.6); return s.sides(it,A)
@t('blackboard','칠판 앞 수업안','한눈에 보는 수업 흐름 차시 계획',3,5)
def _(it,ti):
    s=Sc(); n=len(it); w=600/n; s.new(5).up(mv(rrect(680,122,8),0,75),358,10,0,WD,10,0); s.on(mv(rect(656,100),0,76),'#2f6b57'); 
    for i,x in enumerate(X(n,32)): s.new(1).up(mv(rrect(w-22,56,6),0,76),x,6,0,mix(C(i),'#ffffff',.2),4,-4 if i%2 else 4); s.new(0); s.text(it[i].v or f'{i+1}차시',x,4,76,w-30,15,1,'#ffffff' if dk(C(i)) else INK); (s.new(1).up(arrowp(17,14),x+w/2-9,4,76,YL,3,0) if i<n-1 else 0)
    s.new(0).box(358,2,10,640,10,5,WD); [s.box(150+k*30,-2,15,18,4,4,c) for k,c in enumerate((WH,YL,CO))]; s.box(590,-2,15,34,8,9,NAVY); s.new(-20).person(30,-24,0,1.25,CO); return s.cols(it,X(n,32))
@t('pencilroad','연필이 그린 길','배우며 만들어 가는 학습 경로 교육과정',3,5)
def _(it,ti):
    s=Sc(); n=len(it); q=X(n,14); s.new(99).box(358,0,-5,712,130,5,'#fbfdff'); [s.line([(8,-52+k*20,.4),(708,-52+k*20,.4)],'#d5e3ee',1) for k in range(6)]; c=curve([(12,-20)]+[(x,(26 if i%2 else -22)) for i,x in enumerate(q)],8); s.new(90).flat(strip(c,11),0,0,.5,1.2,CO)
    for i,x in enumerate(q[:-1]): y=26 if i%2 else -22; s.new(y).cyl(x,y,0,20,8,C(i)); s.num(i+1,x,y,8,NAVY,20)
    x,y=q[-1],26 if (n-1)%2 else -22; s.new(-90).cyl(x,y,0,20,8,C(n-1)); s.num(n,x-6,y-4,8,NAVY,20); s.pencil(x+4,y-6,12,120,YL,52,8); return s.cols(it,q)
@t('gradsteps','학사모 계단','배움을 마치는 이수 인증 자격 과정',3,5)
def _(it,ti):
    s=Sc(); n=len(it); w=640/n; q=X(n,38)
    for i,x in enumerate(q): [s.new(3).book(x,0,j*17,w-16,58,16,C(i+j),4) for j in range(i+1)]; h=17*(i+1); (s.new(0).person(x,0,h,1.05,NAVY,cap=INK) if i==n-1 else s.person(x,0,h,.86,C(i+3))); s.num(i+1,x+w*.28,-20,h,NAVY,18)
    return s.cols(it,q)
@t('backpack','책가방','챙겨 주는 꾸러미 준비물 학습 지원',3,5)
def _(it,ti):
    s=Sc(); n=len(it); s.new(9).shadow(358,0,96,46); K=[lambda x:s.doc(x,16,96,34,48,WH,-10,4),lambda x:s.pencil(x,16,92,62,YL,80,6),lambda x:s.stand(x,20,92,30,50,16,CO,-10),lambda x:s.up(mv(rrect(22,64,3),0,32),x,18,88,GR,4,8),lambda x:s.bulb(x,18,96,.7)]; q=[358-46,358-18,358+10,358+34,358+58]; s.new(5); [K[i](q[i]) for i in range(n)]
    s.new(0).tube([(358-20,20,120),(358-14,20,140),(358+14,20,140),(358+20,20,120)],INK,5) if n<4 else None; s.prism(rrect(150,78,30),358,0,0,112,BLUE,.94); s.up(mv(rrect(104,58,12),0,34),358,-42,0,mix(BLUE,'#ffffff',.2),9,0); s.line([(312,-43,52),(404,-43,52)],YL,3); s.box(358,-44,76,20,4,15,YL); [s.tube([(358+a*78,-6,18),(358+a*88,-10,50),(358+a*76,-4,92)],NAVY,7) for a in (-1,1)]; return s.sides(it,[(x,14,132) for x in q[:n]])
@t('flasks','실험 기구','실험하고 확인하는 탐구 과학 시범 검증',3,5)
def _(it,ti):
    s=Sc(); n=len(it); s.new(30).box(358,0,-8,704,70,8,WD)
    for i,x in enumerate(X(n)): c=mix(C(i),'#ffffff',.12); s.new(0); (s.lathe([(30,0),(30,4),(18,26)],x,0,0,c),s.lathe([(18,26),(9,44),(9,62),(12,64)],x,0,0,'#e3f2fb')) if i%3==0 else (s.ball(x,0,26,25,c),s.lathe([(10,46),(9,66),(12,68)],x,0,0,'#e3f2fb')) if i%3==1 else (s.lathe([(11,0),(13,6),(13,40)],x-14,0,0,c),s.lathe([(13,40),(13,62),(15,64)],x-14,0,0,'#e3f2fb'),s.lathe([(11,0),(13,6),(13,28)],x+16,0,0,C(i+1)),s.lathe([(13,28),(13,62),(15,64)],x+16,0,0,'#e3f2fb')); [s.ball(x+a,-4,z,r,mix(C(i),'#ffffff',.5)) for a,z,r in ((-4,76,4),(5,86,5.5),(-2,98,3.5))]; s.num(i+1,x,-30,12,NAVY,19)
    return s.cols(it)
@t('globe','지구본','세계로 넓히는 국제 교류 시야 다문화',3,5)
def _(it,ti):
    s=Sc(); n=len(it); s.new(5).cyl(170,0,0,56,8,WD2); s.lathe([(10,8),(6,26)],170,0,0,WD2); R=78; cz=118; s.line([(170+(R+10)*math.cos(math.radians(a)),0,cz+(R+10)*math.sin(math.radians(a))/CP) for a in range(-100,81,9)],WD,7); s.new(0).ball(170,0,cz,R,'#5db4e6'); X_,Y_=s.P(170,0,cz)
    for pts in (((-52,-30),(-34,-52),(-8,-58),(2,-42),(-14,-30),(-10,-12),(-28,-2),(-40,-12)),((-26,6),(-6,10),(2,28),(-8,54),(-20,40),(-28,22)),((18,-46),(44,-46),(62,-24),(56,-6),(38,-10),(30,-26),(16,-30)),((26,4),(48,4),(52,24),(38,48),(26,30))): s.cur.append(([(X_+a,Y_+b) for a,b in pts],tone(GD,(-.2,-.5,.7)),None,.5))
    A=[(170-20,-60,cz+34),(170+36,-60,cz+26),(170-14,-70,cz-26),(170+40,-66,cz-22),(170+4,-74,cz+4)][:n]; s.new(-1); [s.pin(x,y,z-6,.62,C([3,1,2,0,5][i])) for i,(x,y,z) in enumerate(A)]; return s.right(it,[(x,y,z+11) for x,y,z in A])
@t('spines','책등에 쓴 목록','한 권씩 꽂힌 과정 목록 교재 시리즈',3,6)
def _(it,ti):
    s=Sc(); n=len(it); s.new(20).box(358,0,-8,704,74,8,WD); w=min(94,600/n-10)
    for i,x in enumerate(X(n)): h=96+14*((i*2)%3); s.new(-i).box(x,0,0,w,56,h,C(i)); s.face([(x-w/2+4,28,h+.2),(x+w/2-4,28,h+.2),(x+w/2-4,-24,h+.2),(x-w/2+4,-24,h+.2)],CR); [s.face([(x-w/2,-28.2,z),(x+w/2,-28.2,z),(x+w/2,-28.2,z+5),(x-w/2,-28.2,z+5)],mix(C(i),'#ffffff',.55),(0,-1,0)) for z in (14,h-20)]; s.new(-i-.5); s.text(it[i].v or f'{i+1}권',x,-28,h/2,w-12,15,1,'#ffffff' if dk(C(i)) else INK)
    return s.cols(it)
@t('tabnote','색인 공책','갈피마다 정리한 기록 포트폴리오 매뉴얼',3,6)
def _(it,ti):
    s=Sc(); n=len(it); s.new(9).book(170,0,0,216,160,26,NAVY,0); s.new(5).box(174,-2,26,200,150,2,WH); [s.line([(92,54-k*20,28.4),(230-(k%3)*22,54-k*20,28.4)],'#b9c9d6',2.4) for k in range(7)]; [s.tube([(76,64-k*19,20),(68,64-k*19,34),(80,64-k*19,32)],ST,3) for k in range(8)]; A=[]
    for i in range(n): y=66-i*(136/n); s.new(4-i*.1).prism(rrect(38,min(24,120/n),5),288,y,20,6,C(i)); A.append((302,y,24))
    s.new(-1).pencil(120,-40,40,104,YL,28,7); return s.right(it,A)

grp('디지털과 시스템')
@t('laptoppop','노트북에서 솟는 기능','플랫폼 기능 온라인 서비스 화면 구성',3,5)
def _(it,ti):
    s=Sc(); n=len(it); s.new(50).laptop(358,-16,0,186,ST); Q=[(-116,118),(116,118),(-128,58),(128,58),(0,156)]; A=[]; K=[lambda x,z:s.up(sc(CHECK,14),x,-11,z,WH,2,-10),lambda x,z:[s.up(mv(rect(7,9+k*8),-11+k*11,-13+(9+k*8)/2),x,-11,z,WH,2,-10) for k in range(3)],lambda x,z:s.up(sc(HEART,14),x,-11,z,WH,2,-10),lambda x,z:s.up(star(15),x,-11,z,WH,2,-10),lambda x,z:s.up(sc(CLOUD,15,13),x,-11,z,WH,2,-10)]
    for i in range(n): a,z=Q[i]; x=358+a; s.new(3).line([(358+a*.3,20,64+(z-64)*.3),(x,0,z)],'#b9c9d6',2); s.new(-1).up(rrect(48,48,11),x,-4,z,C(i),10,-10); K[i](x,z); A.append((x,-8,z))
    s.new(-2); s.text(ti or '학습 플랫폼',358,30,62,130,15,1,NAVY); return s.sides(it,A)
@t('tablets','세운 태블릿','화면별 기능 앱 단계 이용 방법',3,5)
def _(it,ti):
    s=Sc(); n=len(it)
    for i,x in enumerate(X(n)): s.new(1).shadow(x+4,8,40,14); s.up(mv(rrect(74,98,8),0,50),x,0,0,NAVY,7,-18); s.on(mv(rrect(64,84,4),0,51),tone('#eaf4fc',_L)); s.on(mv(rect(64,17),0,84.5),C(i)); s.on(mv(ngon(13,24),0,58),mix(C(i),'#ffffff',.25)); s.on([(-4,51),(8,58),(-4,65)] if i%2==0 else mv(sc(CHECK,8),0,58),'#ffffff'); [s.onl([(-24,36-k*9),(24-k*12,36-k*9)],'#a9bccd',3) for k in range(3)]; s.num(i+1,x+32,-16,100,NAVY,19)
    return s.cols(it)
@t('servers','서버 층','안정된 전산 기반 저장 처리 보안 장비',3,5)
def _(it,ti):
    s=Sc(); n=len(it); A=[]
    for j in range(n):
        i=n-1-j; z=j*44; s.new(-j).box(170,0,z,150,104,32,mix(C(i),'#dfe5ea',.12),24); b=rot(rect(150,104),24); a0,a1=b[0],b[1]; f=lambda u,v:(170+a0[0]+(a1[0]-a0[0])*u,a0[1]+(a1[1]-a0[1])*u-.4,z+v); s.face([f(.05,6),f(.95,6),f(.95,26),f(.05,26)],INK,raw=1); [s.cur.append(([(s.P(*f(.12+k*.09,16))[0]+p,s.P(*f(.12+k*.09,16))[1]+q) for p,q in ngon(3.2,12)],('#7cc242',YL,'#7cc242')[k],None,.3)) for k in range(3)]; [s.line([f(.46+k*.06,11),f(.46+k*.06,21)],'#66788a',2.2) for k in range(8)]; A.append((170+b[1][0]+6,b[1][1]+20,z+16)); s.line([(170,0,z+32),(170,0,z+44)],ST,9) if j<n-1 else 0
    return s.right(it,A[::-1])
@t('cloudlink','구름과 기기','어디서나 접속하는 클라우드 연동 공유',3,5)
def _(it,ti):
    s=Sc(); n=len(it); q=X(n,20); s.new(50).cloud(358,20,142,2.3,'#cfe6f7'); s.text(ti or '함께 쓰는 자료',358,18,140,150,15,1,NAVY)
    for i,x in enumerate(q): s.new(49).tube([(358+(x-358)*.22,16,112),(358+(x-358)*.62,8,92),(x,0,82)],mix(C(i),'#ffffff',.35),4); s.new(0); [lambda:s.laptop(x,0,0,66,ST),lambda:s.screen(x,0,0,70,44,NAVY,0),lambda:(s.up(mv(rrect(34,60,6),0,31),x,0,0,NAVY,6,-16),s.on(mv(rect(27,47),0,31),'#e8f4fd')),lambda:(s.up(mv(rrect(58,46,5),0,24),x,0,0,NAVY,5,-16),s.on(mv(rect(49,37),0,24),'#e8f4fd')),lambda:(s.box(x,0,0,44,36,60,ST,28),s.box(x,0,60,44,36,5,NAVY,28))][i](); s.new(-1); s.num(i+1,x,-12,70,NAVY,19)
    return s.cols(it,q)
@t('apptiles','누운 앱 타일','기능 모음 메뉴 서비스 목록 모듈',4,6)
def _(it,ti):
    s=Sc(); n=len(it); s.new(200).prism(rot(rrect(196,196,22),45),170,0,-14,14,NAVY); A=[0]*n; m=9; pos=[(-1,1),(0,1),(1,1),(-1,0),(0,0),(1,0)]
    for k in range(9): c,r=k%3-1,1-k//3; x,y=rot([(c*60,r*60)],45)[0]; on=k<n; s.new(y).prism(rot(rrect(50,50,11),45),170+x,y,0,17 if on else 7,C(k) if on else '#cfdbe6'); (s.num(k+1,170+x,y,17,NAVY,21),A.__setitem__(k,(170+x+12,y,17))) if on else 0
    return s.right(it)
@t('datapipe','자료 기둥 흐름','모으고 다듬어 쓰는 데이터 수집 분석 활용',3,5)
def _(it,ti):
    s=Sc(); n=len(it)
    for i,x in enumerate(X(n)):
        s.new(0); [(s.cyl(x,0,j*20,29,16,C(i)),s.line([(x+29*math.cos(a),29*math.sin(a),j*20+17) for a in [math.pi+math.pi*k/14 for k in range(15)]],mix(C(i),'#14233a',.3),1.4)) for j in range(1+(i+1)//1 if i<4 else 5)][:0]; s.o[-1][2].clear(); [s.cyl(x,0,j*19,29,17,mix(C(i),'#ffffff',.12*(j%2))) for j in range(min(4,i+1))]; s.num(i+1,x,-29,9,NAVY,20)
        if i<n-1: [s.new(3).box(x+W/n/2-11+k*11,0,5+(k%2)*5,7,7,7,C(i),30) for k in range(3)]
    return s.cols(it)
@t('robot','도우미 로봇','인공지능 도움 자동화 챗봇 안내',3,5)
def _(it,ti):
    s=Sc(); n=len(it); s.new(5).shadow(358,0,60,28); s.new(0); [s.box(358+a,0,0,22,26,16,NAVY) for a in (-20,20)]; s.prism(rrect(86,50,14),358,0,16,58,mix(BLUE,'#ffffff',.72)); s.up(mv(rrect(48,28,6),0,0),358,-27,46,BLUE,2,0); [s.on(mv(rect(6,7+k*6),-12+k*12,-9+(7+k*6)/2),'#ffffff') for k in range(3)]; [s.tube([(358+a*46,-4,64),(358+a*64,-8,54),(358+a*(70),-14,74 if a>0 else 36)],ST,8) for a in (-1,1)]; [s.ball(358+a*70,-14,76 if a>0 else 34,8,NAVY) for a in (-1,1)]; s.cyl(358,0,74,14,7,ST); s.prism(rrect(100,56,20),358,0,81,56,mix(BLUE,'#ffffff',.72)); s.up(rrect(76,38,14),358,-30,109,INK,2,0); [s.on(mv(ngon(6.5,20),a,2),'#7fe0ff') for a in (-17,17)]; s.onl([(-8,-9),(0,-12),(8,-9)],'#7fe0ff',2.4); s.rod((358,0,137),(358,0,152),ST,4); s.ball(358,0,156,7,CO)
    Q=[(-128,112),(128,112),(-134,44),(134,44),(0,192)]; A=[]
    for i in range(n): a,z=Q[i]; s.new(-1).up([(-24,-15),(24,-15),(24,17),(-24,17)] if a==0 else ([(-24,-15),(24,-15),(24,-6),(33,0),(24,5),(24,17),(-24,17)] if a<0 else [(-24,-15),(24,-15),(24,17),(-24,17),(-24,5),(-33,0),(-24,-6)]),358+a,-6,z,C(i),5,0); s.num(i+1,358+a,-8,z+1,NAVY,19); A.append((358+a+(0 if a==0 else (-14 if a<0 else 14)),-8,z+10))
    return s.sides(it,A)
@t('wallscreens','관제 화면 벽','한눈에 살피는 모니터링 현황판 관리',4,6)
def _(it,ti):
    s=Sc(); n=len(it); r=[(n+1)//2,n//2]; A=[]; k=0; s.new(20).box(358,30,0,330,10,186,'#dfe7ee')
    for j,m in enumerate(r):
        for i in range(m):
            w=312/m-10; x=358-156+(312/m)*(i+.5); z=104 if j==0 else 26; s.new(5).up(mv(rrect(w,64,5),0,32),x,10,z,NAVY,6,0); s.on(mv(rect(w-9,55),0,32),'#eaf4fc'); q=k%3; u=(w-26)/5; c=C(k)
            (s.onl([(-w/2+13+u*e*1.25,16+v) for e,v in enumerate((4,16,10,26,32))],c,3) if q==0 else [s.on(mv(rect(u*.75,8+7*((e*3)%4)),-w/2+15+u*(e+.5),12+(8+7*((e*3)%4))/2),mix(c,'#ffffff',.12*e)) for e in range(5)] if q==1 else [s.on(sector(8,19,a,b),mix(c,'#ffffff',f)) if 0 else s.on(mv(sector(9,20,a,b),0,32),mix(c,'#ffffff',f)) for a,b,f in ((90,330,0),(330,400,.4),(400,450,.7))]); s.new(4); s.num(k+1,x-w/2+13,3,z+53,NAVY,17); A.append((x+(w*.34 if x>358 else -w*.2 if x<358 else 0),3,z+20)); k+=1
    s.new(-40).desk(358,-34,0,200,30,20,ST); s.new(-60); [s.person(358+a,-62,0,.9,C(b)) for a,b in ((-40,0),(40,3))]; return s.sides(it,A)
@t('playclip','영상 재생 틀','영상 콘텐츠 제작 차시 구간 원격 강의',3,6)
def _(it,ti):
    s=Sc(); n=len(it); H=112; s.new(5).screen(358,12,0,300,H+46,NAVY,0,'#dcebf7',1); s.on(mv(ngon(30,34),0,H/2+34),mix(BLUE,'#ffffff',.1)); s.on(mv([(-9,-14),(17,0),(-9,14)],0,H/2+34),'#ffffff'); z=14+22; w=258/n
    for i in range(n): x=358-129+w*(i+.5); s.new(1).up(mv(rrect(w-4,13,4),0,0),x,8,z,C(i),4,0)
    s.new(0).ball(358-129+w*.98,4,z,9,YL); b=s.bbox(); return s.cols(it,None,None,14,1)
@t('chatphone','대화하는 휴대폰','문자 상담 알림 소통 응대 절차',3,5)
def _(it,ti):
    s=Sc(); n=len(it); H=44*n+44; s.new(9).shadow(176,10,80,24); s.new(5).up(mv(rrect(150,H,18),0,H/2),170,0,0,NAVY,10,-12); s.on(mv(rrect(134,H-28,8),0,H/2),'#f2f8fc'); A=[]
    for i in range(n): z=H-42-i*44; a=-14 if i%2==0 else 14; s.on(mv(rrect(94,30,9),a,z),tone(C(i),(-.2,-.8,.5))); s.onl([(a-34,z+5),(a+30,z+5)],'#ffffff',2.6); s.onl([(a-34,z-5),(a+8,z-5)],'#ffffff',2.6); p=s.F((a+46,z)); A.append((p[0],p[1]-1,p[2]))
    return s.right(it,A)

grp('자원과 돈')
@t('coinsteps','동전 계단','아낀 만큼 늘어나는 예산 절감 누적 효율',3,6)
def _(it,ti):
    s=Sc(); n=len(it)
    for i,x in enumerate(X(n)): k=2+i*3; s.new(3).box(x,0,-6,W/n-14,62,6,C(i)); s.new(0); [s.coin(x+a,b,0,17,max(1,k-d)) for a,b,d in ((-19,8,1),(19,8,0),(0,-14,2))]
    s.new(-9).sprout(X(n)[-1]+19,8,(2+(n-1)*3)*5.2,.62,2); return s.cols(it)
@t('piggy','돼지 저금통','모으는 재원 적립 기금 저축 참여',3,5)
def _(it,ti):
    s=Sc(); n=len(it); p='#f7a8b8'; NATURE.add(p); s.new(9).shadow(170,0,92,40); s.new(5); [s.cyl(170+a,b,0,11,26,p) for a,b in ((-44,20),(44,20),(-40,-16),(40,-16))]; s.ball(170,0,62,60,p); s.new(4).cyl(170+56,-30,60,1,1,p); X_,Y_=s.P(170+48,-20,60); [s.cur.append(([(X_+a*k,Y_+b*k+d) for a,b in ngon(1,24,.8)],c,None,.4)) for k,c,d in ((19,tone(p,(.4,-.8,.1)),2),(18,tone(p,(-.1,-.7,.6)),0))]; [s.cur.append(([(X_+e+a,Y_+b) for a,b in ngon(3,12,4)],_mixd(p),None,.3)) for e in (-6,6)]; [s.cur.append(([(X_+e+a,Y_-24+b) for a,b in ngon(3.4,14)],INK,None,.3)) for e in (-16,14)]; [s.up([(0,0),(18,4),(4,22)],170+a,-8,108,p,5,0) for a in (12,44)]; s.box(158,0,118,34,5,4,INK); s.coin(158,0,142,15) if 0 else s.up(ngon(17,28),156,0,138,YL,4,-14); A=[]
    for i in range(n): z=30+(n-1-i)*34; s.new(-1).up(ngon(15,26),272,-14,z,YL,5,-20); s.num(i+1,272,-18,z,NAVY,17); A.append((284,-16,z))
    return s.right(it)
def _mixd(c): return mix(c,'#7a2f42',.45)
@t('safe','칸칸이 든 금고','용도별로 나눈 예산 관리 항목 집행',3,4)
def _(it,ti):
    s=Sc(); n=len(it); h=170; s.new(9).box(170,20,0,200,100,h+16,NAVY); s.new(5).face([(80,-30.5,8),(260,-30.5,8),(260,-30.5,h+8),(80,-30.5,h+8)],mix(NAVY,'#14233a',.55),raw=1); g=h/n; A=[]
    for i in range(n): z=8+g*(n-1-i); s.box(170,-24,z,180,12,3,ST); m=5-i; [s.coin(100+k*30,-32,z+3,12,max(1,m-(k%3)),YL) if (i+k)%2==0 else s.box(100+k*30,-32,z+3,22,12,12+4*(k%2),C(i)) for k in range(5)]; A.append((252,-32,z+g*.45))
    s.new(-1).face([(70,-31,0),(18,-92,0),(18,-92,h+16),(70,-31,h+16)],mix(NAVY,'#ffffff',.18),(-.5,-.8,0)); s.line([(34,-74,70),(34,-74,100)],YL,5); return s.right(it,A)
@t('tanks','물탱크와 관','나누어 보내는 재원 배분 공급 지원',3,5)
def _(it,ti):
    s=Sc(); n=len(it); q=X(n,20); [s.new(80).rod((358+a,60,0),(358+a,60,96),ST,7) for a in (-46,46)]; s.new(70).cyl(358,60,92,64,50,SKY); s.lathe([(64,142),(8,164)],358,60,0,NAVY); s.text(ti or '총예산',358,-4,117,100,15,1,INK)
    for i,x in enumerate(q): s.new(71).tube([(358+(x-358)*.12,30,92),(358+(x-358)*.12,24,74),(x,14,66),(x,8,40)],mix(C(i),'#ffffff',.2),8); s.new(0).cyl(x,0,0,28,32,C(i)); s.face([(x+a,b,32.2) for a,b in ngon(22)],WA); s.num(i+1,x,-28,15,NAVY,20)
    return s.cols(it,q)
@t('batteries','충전되는 배터리','채워 가는 역량 준비 정도 여력 회복',3,6)
def _(it,ti):
    s=Sc(); n=len(it)
    for i,x in enumerate(X(n)): k=i+1; s.new(0).lathe([(24,0),(24,7)],x,0,0,INK); [s.lathe([(24,7+j*(72/n)),(24,7+(j+1)*(72/n)-1.5)],x,0,0,C(i) if j<k else '#dbe4ec') for j in range(n)]; s.lathe([(24,79),(24,85)],x,0,0,INK); s.lathe([(10,85),(10,91)],x,0,0,ST); s.up(sc(BOLT,14),x,-26,44,YL if i!=1 else WH,2,0) if i==n-1 else None
    return s.cols(it)
@t('convoy','줄지은 화물차','실어 나르는 배송 전달 공급 물류',3,4)
def _(it,ti):
    s=Sc(); n=len(it); s.new(99).box(358,0,-6,712,86,6,'#66737f'); [s.box(24+i*52,-32,0,28,4,.6,WH) for i in range(14)]; k=min(1.35,W/n/96)
    for i,x in enumerate(X(n)): s.new(-1).truck(x-10,0,0,k,C(i),YL if i%6!=1 else CO); s.new(-2); s.text(it[i].v if it[i].v and '%' not in str(it[i].v) else str(i+1),x-10-10*k,-14*k,25*k,46*k,17,1,'#ffffff' if dk(C(i)) else INK)
    return s.cols(it)
@t('treasure','보물 상자','찾아낸 가치 강점 자산 혜택',3,5)
def _(it,ti):
    s=Sc(); n=len(it); s.new(90).shadow(170,0,110,50); s.new(0).box(170,34,44,150,5,46,WD); s.face([(95,31,48),(245,31,48),(245,31,86),(95,31,86)],mix(WD2,'#14233a',.3)); s.box(170,0,0,150,68,46,WD); s.face([(170+a*70,b*30,46.3) for a,b in ((-1,-1),(1,-1),(1,1),(-1,1))],mix(WD2,'#14233a',.5)); [s.coin(170+a,b,46+c,12,1) for a,b,c in ((-50,4,0),(-24,16,0),(6,18,0),(34,12,0),(54,0,0),(-36,-12,2),(-6,-8,3),(24,-12,2),(48,-18,1),(-10,8,7),(18,2,7))]; [s.box(170+a,-34.5,0,10,2,46,YL) for a in (-52,52)]; s.up(mv(rrect(26,24,5),0,34),170,-36,0,YL,3,0); s.on(mv(ngon(3.6,14),0,36),INK); A=[]; Q=[(-58,104),(-20,132),(20,112),(58,136),(0,166)]
    for i in range(n): a,z=Q[i]; s.new(-2).up([(0,-17),(16,3),(9,13),(-9,13),(-16,3)],170+a,-4,z,C(i if i!=1 else 5),7,-10); s.on([(0,-17),(-6,3),(6,3)],mix(tone(C(i if i!=1 else 5),_L),'#ffffff',.35)); s.num(i+1,170+a,-6,z+1,NAVY,16); A.append((170+a+12,-6,z))
    return s.right(it)
@t('moneytree','돈나무','투자가 자라 돌아오는 효과 환원 가치',3,5)
def _(it,ti):
    s=Sc(); n=len(it); s.new(9).shadow(358,0,56,26); s.new(5).pot(358,0,0,2.2,CO); s.tube([(358,0,46),(356,0,80),(360,0,116),(358,0,150)],'#4f9a43',8); Q=[(-74,88),(74,102),(-60,136),(62,150),(0,178)]; Q=[(-74,100),(74,118),(0,170)] if n==3 else Q; A=[]
    for i in range(n): a,z=Q[i]; s.new(4).tube([(358,0,z-26 if a else 150),(358+a*.5,0,z-10),(358+a,0,z)],'#4f9a43',4.5); s.leaf(358+a*.55,-1,z-10,60 if a>=0 else 120,24); s.leaf(358+a*.4,-1,z-14,-30 if a>=0 else 210,20); s.new(-1).up(ngon(20,30),358+a,-5,z,YL,6,-14); s.on(ngon(15.5,28),mix(YL,'#c98a00',.22)); s.num(i+1,358+a,-9,z,NAVY,18); A.append((358+a,-8,z))
    return s.sides(it,A)
@t('pallets','창고 선반','비축한 교재 물품 재고 보관 준비',3,5)
def _(it,ti):
    s=Sc(); n=len(it); q=X(n,16); w=684/n; s.new(30); [s.rod((16+w*k,24,0),(16+w*k,24,126),BLUE,6) for k in range(n+1)]
    for z in (6,66): s.new(20).box(358,6,z,690,50,5,ORG); [[s.new(0).box(x-w*.2+w*.2*c,2-4*(c%2),z+5,w*.17,26,18+7*((c+i)%3),[WD,mix(WD,'#ffffff',.25),C(i)][(c+i)%3],0) for c in range(3)] for i,x in enumerate(q)]
    s.new(-30); [s.rod((16+w*k,-20,0),(16+w*k,-20,126),BLUE,6) for k in range(n+1)]; s.new(-31); [s.num(i+1,x,-20,69,NAVY,20) for i,x in enumerate(q)]; return s.cols(it,q)
@t('envelopes','나눈 봉투','목적별로 떼어 둔 경비 수당 지급',3,6)
def _(it,ti):
    s=Sc(); n=len(it); w=min(92,W/n-26)
    for i,x in enumerate(X(n)): s.new(5).up(mv(rect(w-14,46),0,42),x,6,0,'#cfe8c6',2,-14); s.on(mv(ngon(9,20),0,54),'#8fc67d'); s.new(3).up(mv(rrect(w,54,4),0,27),x,2,0,C(i),6,-14); s.on([(-w/2,54),(w/2,54),(0,24)],mix(tone(C(i),(-.2,-.8,.5)),'#14233a',.14)); s.on(mv(ngon(8,20),0,26),tone(YL if i%6!=1 else CO,_L)); s.new(1); s.text(it[i].v,x+w*.22,-4,11,w*.6,12,1,'#ffffff' if dk(C(i)) else INK) if it[i].v else 0
    return s.cols(it)

grp('문제와 해결')
@t('keylock','열쇠와 자물쇠','꼭 맞는 해법 문제 해결 대응 매칭',2,4)
def _(it,ti):
    s=Sc(); n=len(it)
    for i,x in enumerate(X(n)): s.new(1).shadow(x+16,4,28,12); s.lock(x+18,0,0,1.25,C(i)); s.new(-1).key(x-56,-10,20,.9,C(i)); s.num(i+1,x+18,-20,50,NAVY,18)
    return s.cols(it)
@t('maze','미로와 길잡이','복잡한 과정에서 길을 찾는 안내 해결 경로',3,4)
def _(it,ti):
    s=Sc(); n=len(it); g=['#########','#S..#...#','###.#.#.#','#...#.#.#','#.###.#.#','#.....#.#','#.#####.#','#.......E','#########']; c=26; o=lambda r,k:(358+(k-4)*c,(4-r)*c); s.new(400).box(358,0,-6,9*c+16,9*c+16,6,'#e9eff4')
    P=[(1,1),(1,3),(3,3),(3,1),(5,1),(5,5),(1,5),(1,7),(7,7),(7,8)]; s.new(390).line([(*o(r,k),1) for r,k in P],CO,6)
    for r in range(9):
        k=0
        while k<9:
            if g[r][k]=='#':
                j=k
                while j+1<9 and g[r][j+1]=='#': j+=1
                x0,y=o(r,k); x1,_=o(r,j); s.new(y).box((x0+x1)/2,y,0,x1-x0+c*.44,c*.44 if j>k else c,9,NAVY if (r in(0,8)) else BLUE); k=j
            k+=1
    A=[(1,1),(5,3),(1,6),(7,7)] if n==4 else [(1,1),(5,3),(7,7)]; Q=[]
    for i,(r,k) in enumerate(A): x,y=o(r,k); s.new(y-c*.4); (s.person(x,y,0,.62,C(i+1)) if i==0 else s.pin(x,y,2,.72,C(i))); Q.append((x,y,18))
    x,y=o(7,8); s.new(y-3).flag(x+8,y,0,42,'#5aa83a'); return s.sides(it,Q)
@t('roottree','문제 뿌리 나무','드러난 현상과 뿌리 원인 진단 분석',4,6)
def _(it,ti):
    s=Sc(); n=len(it); k=n//2; A=[]; s.new(40).box(358,24,-4,330,56,4,GD); s.new(5).lathe([(17,0),(11,18),(11,60)],358,0,0,WD2); [s.ball(358+a,6,z,r,c) for a,z,r,c in ((-52,96,34,'#6dbb5b'),(52,96,34,'#6dbb5b'),(0,120,42,'#78c566'))]
    s.new(30).face([(193,-4,0),(523,-4,0),(523,-4,-104),(193,-4,-104)],WD,(0,-1,0)); m=n-k
    for i in range(k): x=358+(i-(k-1)/2)*(118/max(1,k-1) if k>1 else 0); z=100+(14 if k==3 and i==1 else 0); s.new(-1).ball(x,-44,z-14,14,C([3,1,2][i])); s.num(i+1,x,-45,z-14,NAVY,17); A.append((x,-44,z-14))
    for i in range(m): a=(i-(m-1)/2); x=358+a*(230/max(1,m-1)); z=-62-22*(abs(a)<1); s.new(-1).tube(curve([(358+a*7,-6,2),(358+a*46,-7,-22),(x,-8,z)],6),mix(WD2,'#14233a',.25),8); s.cyl(x,-10,z-9,17,11,C(k+i)); s.num(k+i+1,x,-10,z+3,NAVY,18); A.append((x,-12,z-2))
    return s.sides(it,A)
@t('boulders','길 위의 바위','걸림돌 장애 요인 극복 치우기',3,5)
def _(it,ti):
    s=Sc(); n=len(it); s.new(99).box(358,0,-6,712,84,6,'#66737f'); [s.box(24+i*52,0,0,28,4,.6,WH) for i in range(14)]; q=[120+(560/n)*(i+.5) for i in range(n)]
    for i,x in enumerate(q): r=37-i*(17/max(1,n-1)); s.new(0).shadow(x,0,r*1.1,r*.5); b=[(r*(1+.16*math.sin(j*2.4+i))*math.cos(TAU*j/9),r*.8*(1+.12*math.cos(j*1.7))*math.sin(TAU*j/9)) for j in range(9)]; s.prism(sc(b,.94),x,0,0,r*.6,mix(ST,C(i),.35),1.06); s.prism(b,x,0,r*.6,r*.55,mix(ST,C(i),.35),.55); s.num(i+1,x,-r*.8,r*.45,NAVY,20)
    s.new(-9).box(48,0,8,50,34,26,YL); s.box(36,0,34,24,26,20,YL); s.face([(27,-13.3,37),(45,-13.3,37),(45,-13.3,51),(27,-13.3,51)],'#dff1fb',raw=1); s.up([(0,0),(12,0),(5,26),(0,26)],78,-20,2,ORG,40,0); [s.cur.append(([(s.P(x,-18,8)[0]+a,s.P(x,-18,8)[1]+b) for a,b in ngon(r)],c,None,.4)) for x in (32,64) for r,c in ((9.5,INK),(4,'#cfd8e0'))]; return s.cols(it,q)
@t('missing','빈칸 채우는 퍼즐','부족한 하나를 채우는 보완 대안 제안',3,5)
def _(it,ti):
    s=Sc(); n=len(it); g=56; s.new(5); A=[]; sh=lambda r,c:puzzle(g,0 if c==2 else 1,0 if r==0 else 1,0 if c==0 else -1,0 if r==2 else -1); hole=(1,2); cells=[(0,0),(1,1),(2,2),(0,2),hole]; use=(cells[:n-1]+[hole]); k=0
    for r in range(3):
        for c in range(3):
            x,z=170+(c-1)*g-18,g*(2-r)+32
            if (r,c)==hole: continue
            i=use.index((r,c)) if (r,c) in use else -1; s.up(sh(r,c),x,6,z,C(i) if i>=0 else '#d3dfe9',9,0)
    for i,(r,c) in enumerate(use): x,z=170+(c-1)*g-18,g*(2-r)+32; (s.new(-2).up(sh(r,c),x+50,-24,z+10,C(5),10,-10),A.append((x+50,-32,z+10))) if (r,c)==hole else A.append((x,5,z)); s.num(i+1,A[-1][0],A[-1][1]-3,A[-1][2],NAVY,19)
    return s.right(it,A)
@t('climbwall','벽을 넘는 사다리','한계를 넘는 단계 지원 장벽 해소',3,5)
def _(it,ti):
    s=Sc(); n=len(it); H=176; s.new(60).box(186,30,0,250,34,H,mix(CO,'#8a4a3a',.35)); [[s.face([(63+b*42+(20 if r%2 else 0),12.6,r*22+3),(63+b*42+(20 if r%2 else 0)+37,12.6,r*22+3),(63+b*42+(20 if r%2 else 0)+37,12.6,r*22+20),(63+b*42+(20 if r%2 else 0),12.6,r*22+20)],mix(CO,'#ffffff',.18+.05*((r+b)%3)),(0,-1,.2)) for b in range(6 if r%2==0 else 5)] for r in range(8)]; s.new(20); [s.rod((186+a,-40,0),(186+a,10,H+22),WD,7) for a in (-26,26)]; A=[]
    for i in range(n): u=(n-1-i+.6)/n; z=H*u; y=-40+50*u*.9; s.box(186,y-3,z,54,12,8,C(i)); A.append((210,y-8,z+4)); s.num(i+1,186,y-10,z+4,NAVY,17)
    s.new(-60).person(120,-60,0,1,BLUE); s.new(59).flag(280,30,H,36,YL); return s.right(it,A)
@t('gapfill','끊긴 다리 잇기','빈 구간을 메우는 보완 연결 공백 해소',3,5)
def _(it,ti):
    s=Sc(); n=len(it); s.new(99).water(358,0,712,110,-46); w=360/n; [s.new(20).box(x,0,-60,176,76,60,ST) and s.box(x,0,0,176,76,12,'#dfe5ea') for x in (92,624)]; q=[180+w*(i+.5) for i in range(n)]
    for i,x in enumerate(q): z=0 if i%2==0 else 18; s.new(-1).box(x,0,z,w-5,76,12,C(i)); s.num(i+1,x,-38,z+6,NAVY,19); (s.line([(x,-39,z-3),(x,-39,2-10)],'#7b8b9a',1.4) if z else 0)
    s.new(-50).person(70,-8,12,1,CO); s.person(120,8,12,.95,BLUE); s.flag(640,0,12,48,'#5aa83a'); return s.cols(it,q,w-2 if n>3 else None)
@t('compass','나침반','방향을 잡아 주는 기준 원칙 전략 방향',4,4)
def _(it,ti):
    s=Sc(); s.new(5).cyl(358,0,0,140,18,NAVY); s.face([(358+a,b,18.3) for a,b in ngon(124,40)],'#f4f8fb'); A=[]
    for i,a in enumerate((90,0,-90,180)): m=math.radians(a); s.face([(358+x,y,18.6) for x,y in sector(74,118,a-34,a+34)],mix(C(i),'#ffffff',.25)); s.num(i+1,358+97*math.cos(m),97*math.sin(m),18.6,NAVY,21); A.append((358+112*math.cos(m-(.35 if a in(90,) else 0)),112*math.sin(m-(.35 if a==90 else -.35 if a==-90 else 0)),18.6))
    s.new(0); d=62; u=lambda r,g:(358+r*math.cos(math.radians(g)),r*math.sin(math.radians(g)),24); s.face([u(68,d),u(12,d+90),u(12,d-90)],CO); s.face([u(68,d+180),u(12,d-90),u(12,d+90)],'#c5d0da'); s.cyl(358,0,20,9,12,YL); return s.sides(it,A)
@t('toolbox','공구함','준비된 해결 수단 지원 도구 방법 모음',3,5)
def _(it,ti):
    s=Sc(); n=len(it); q=[358+(i-(n-1)/2)*(196/n) for i in range(n)]; s.new(9).shadow(358,0,136,56); s.new(5).box(358,22,0,230,40,66,CO); A=[]
    K=[lambda x:(s.rod((x,0,44),(x,0,96),WD,8),s.box(x,0,96,40,14,16,ST)),lambda x:(s.rod((x,0,44),(x,0,74),YL,11),s.rod((x,0,74),(x,0,118),ST,5)),lambda x:(s.rod((x,0,44),(x,0,92),ST,9),s.up(sector(8,17,-235,55),x,-2,106,ST,6,0)),lambda x:s.pencil(x,0,48,68,GR,90,7),lambda x:(s.box(x,0,44,18,6,76,YL),[s.line([(x-9,-3.5,54+j*10),(x-(1 if j%2 else 4),-3.5,54+j*10)],INK,1.3) for j in range(7)])]
    for i,x in enumerate(q): s.new(3); K[i](x); A.append((x,-6,88+(14 if i%2 else 0)))
    s.new(0).box(358,-14,0,230,46,58,CO); s.cur[-1:]=[]; s.face([(243,-37.4,46),(473,-37.4,46),(473,-37.4,58),(243,-37.4,58)],mix(CO,'#14233a',.12),(0,-1,.2)); s.box(358,-38,30,34,4,22,YL); s.text(ti or '해결 도구',358,-39,14,190,14,1,INK); return s.sides(it,A)
@t('bulbrow','켜지는 전구','떠오른 해법 아이디어 하나씩 실현',3,6)
def _(it,ti):
    s=Sc(); n=len(it)
    for i,x in enumerate(X(n)): s.new(0).cyl(x,0,0,24,6,NAVY); s.bulb(x,0,6,1.02,C(i)); [s.line([(x+27*math.cos(math.radians(a)),0,45+27*math.sin(math.radians(a))/CP),(x+35*math.cos(math.radians(a)),0,45+35*math.sin(math.radians(a))/CP)],YL,3) for a in (-10,30,70,110,150,190)]; s.new(-1); s.num(i+1,x,-20,36,NAVY,19)
    return s.cols(it)

grp('확산과 성과')
@t('mega','확성기','널리 알리는 홍보 안내 전파 소식',3,5)
def _(it,ti):
    s=Sc(); n=len(it); s.new(0).horn(80,0,72,2.05,CO); A=[]
    for j,r in enumerate((36,58,80)): s.new(20).line([(128+r*math.cos(a),0,72+r*math.sin(a)/CP) for a in [-.75+1.5*k/12 for k in range(13)]],mix(CO,'#ffffff',.2+.2*j),5-j)
    for i in range(n): z=132-i*(120/(n-1)); x=250+(24 if i%2 else 0); s.new(-1).up([(-26,-13),(26,-13),(26,13),(-26,13),(-26,5),(-35,0),(-26,-5)],x,-4,z,C(i),6,0); s.num(i+1,x,-6,z,NAVY,18); A.append((x+26,-4,z))
    return s.right(it,A)
@t('ripples','물결 파문','한 점에서 퍼져 나가는 파급 확산 영향',3,5)
def _(it,ti):
    s=Sc(); n=len(it); s.new(99).cyl(170,0,-10,166,10,WA); A=[]
    for j in range(n): i=n-1-j; r0,r1=(158*(i)/n)+4,158*(i+1)/n; s.new(90-j).face([(170+x,y,.5+(n-i)*0) for x,y in ngon(r1,40)],mix(C(i),'#ffffff',.42 if i else .1)); s.line([(170+r1*math.cos(TAU*k/40),r1*math.sin(TAU*k/40),1) for k in range(41)],'#ffffff',3); A.append((170+(r0+r1)/2*.8,-(r0+r1)/2*.6,1))
    s.new(0).ball(170,0,46,16,CO); [s.line([(170+a,0,66+abs(a)*0),(170+a,0,80)],'#9fb2c4',2) for a in (-8,0,8)]; return s.right(it,A[::-1])
@t('peaks','깃발 꽂은 봉우리','이루어 낸 목표 연차별 성과 정복',3,5)
def _(it,ti):
    s=Sc(); n=len(it)
    for i,x in enumerate(X(n)): h=48+24*i; r=min(74,W/n*.52); s.new(20-i).mount(x,0,0,r,h,['#8cc48a','#7fb77e','#a9d3a5'][i%3],i>=n//2,9,.3+i); s.flag(x,-2,h-2,32,C(i),20); s.new(-9); s.num(i+1,x,-r*.45,h*.3,NAVY,20)
    return s.cols(it)
@t('trophies','트로피 진열','수상 성과 우수 사례 인정 결과',3,5)
def _(it,ti):
    s=Sc(); n=len(it)
    for i,x in enumerate(X(n)): s.new(9).shadow(x,0,40,18); s.new(0).box(x,0,0,64,46,26,C(i),0); s.num(i+1,x,-23.4,13,NAVY,20); [lambda:s.trophy(x,0,26,1.05),lambda:(s.box(x,0,26,28,20,7,WD2),s.rod((x,0,33),(x,0,48),YL,7),s.up(star(24),x,-2,66,YL,8,-14)),lambda:(s.up([(-16,0),(-4,0),(0,22),(-12,26)],x-2,4,26,BLUE,3,0),s.up([(4,0),(16,0),(12,26),(0,22)],x+2,4,26,BLUE,3,0),s.up(gearp(25,14,.88),x,0,64,YL,7,-10),s.on(ngon(15,24),mix(YL,'#ffffff',.55)))][i%3]()
    return s.cols(it)
@t('dandelion','민들레 씨앗','바람 타고 번지는 나눔 전파 자발적 확산',3,6)
def _(it,ti):
    s=Sc(); n=len(it); s.new(60).box(170,20,-6,320,70,6,GD); s.new(5).tube(curve([(52,0,0),(60,0,50),(52,0,104)],6),'#5aa83a',5); s.leaf(54,0,2,20,38); s.leaf(50,0,2,160,34); s.ball(52,0,112,30,'#eef4f9'); [s.line([(52,-20,112),(52+27*math.cos(TAU*k/16),-20,112+27*math.sin(TAU*k/16)/CP)],'#b9c9d6',1.2) for k in range(16)]; Q=[(118,150),(158,104),(206,158),(238,96),(286,142),(300,60)]; A=[]
    for i in range(n): x,z=Q[i]; s.new(-1).line([(x,-2,z-26),(x,-2,z)],'#8d98a3',1.6); s.ball(x,-2,z-28,4.5,WD2); [s.line([(x,-3,z),(x+19*math.cos(math.radians(a)),-3,z+19*math.sin(math.radians(a))/CP)],C(i),2) for a in range(0,181,30)]; [s.ball(x+19*math.cos(math.radians(a)),-3,z+19*math.sin(math.radians(a))/CP,3,C(i)) for a in range(0,181,30)]; s.num(i+1,x,-4,z,NAVY,17); A.append((x+8,-4,z+3))
    return s.right(it)
@t('billboard','큰 전광판','한눈에 알리는 핵심 성과 수치 공표',3,5)
def _(it,ti):
    s=Sc(); n=len(it); s.new(30); [s.box(358+a,20,0,16,16,46,ST) for a in (-230,230)]; s.new(5).up(mv(rrect(660,118,8),0,59),358,10,40,NAVY,14,0); w=640/n
    for i,x in enumerate(X(n,38)): s.on(mv(rect(w-10,96),x-358,59),mix(NAVY,'#ffffff',.12)); s.on(mv(rect(w-10,6),x-358,14),C(i)); s.text(it[i].v or f'{i+1}',x,8,104,w-16,26 if len(str(it[i].v or 1))<6 else 17,1,'#fffffe')
    s.new(0); [s.ball(60+k*42.5,4,162,4,YL) for k in range(15)]; [s.new(-10).person(x,-30,0,.7,C(i+1)) for i,x in enumerate((250,290,420,462))]; return s.cols(it,X(n,38))
@t('fireworks','밤하늘 불꽃','축하하는 순간 행사 성과 공유 피날레',3,5)
def _(it,ti):
    s=Sc(); n=len(it); s.new(99).up([(-350,-20),(350,-20),(350,150),(-350,150)],358,30,0,mix(NAVY,'#14233a',.3),2,0); s.new(60); [s.bldg(24+k*49,20,-8,34,28,18+((k*17)%26),mix(NAVY,'#ffffff',.18+.05*(k%3)),0,2,3,win=YL) for k in range(15)]
    for i,x in enumerate(X(n,20)): z=106+(18 if i%2 else -8); c=C(i) if i%6 not in(0,2) else [SKY,None,'#7fe0c3'][i%6]; s.new(0); [s.line([(x+a*math.cos(TAU*k/14),0,z+a*math.sin(TAU*k/14)/CP) for a in (12,24+8*(k%2))],c,2.6) for k in range(14)]; [s.ball(x+(30+8*(k%2))*math.cos(TAU*k/14),0,z+(30+8*(k%2))*math.sin(TAU*k/14)/CP,2.6,c) for k in range(14)]; s.line([(x,0,30),(x,0,z-34)],mix(c,'#14233a',.4),1.4); s.num(i+1,x,-1,z,NAVY,19)
    return s.cols(it,X(n,20))
@t('fieldrows','늘어나는 밭이랑','해마다 넓어지는 보급 학교 수 참여 확대',3,5)
def _(it,ti):
    s=Sc(); n=len(it)
    for i,x in enumerate(X(n)): w=min(W/n-14,50+18*i); d=40+16*i; s.new(5).box(x,0,-7,w,d,7,WD); m=i+1; [[s.new(y).sprout(x+(a-(m-1)/2)*(w/(m+.3)),y,0,.62,1) for a in range(m)] for y in [(b-(m-1)/2)*(d/(m+.2)) for b in range(m)]]
    return s.cols(it)
@t('snowball','굴러 커지는 눈덩이','갈수록 커지는 참여 확산 누적 효과',3,5)
def _(it,ti):
    s=Sc(); n=len(it); q=X(n); H=lambda x:112*(1-x/716)**1.15; pts=[(-358+k*35.8,H(k*35.8)) for k in range(21)]; s.new(50).up([(-358,-14),(358,-14)]+pts[::-1],358,-26,0,'#e6f1f9',60,0); s.new(60).tree(40,40,H(40),.7,kind=1)
    for i,x in enumerate(q): r=12+7*i; s.new(-1).ball(x,0,H(x)+r-1,r,mix(C(i),'#ffffff',.3)); s.num(i+1,x,-1,H(x)+r-1,NAVY,18); (s.line([(x+r+6,0,H(x)+r+8),(x+r+20,0,H(x)+r+2)],'#9fb2c4',2) if i<n-1 else 0)
    return s.cols(it)
@t('tower','송신탑','전파로 보내는 방송 알림 연결 전국 확산',3,5)
def _(it,ti):
    s=Sc(); n=len(it); s.new(99).prism(ngon(160,40,140),358,0,-7,7,GD); s.new(0); H=170; [s.rod((358+a*30,b*22,0),(358+a*4,b*3,H),CO if 0 else ST,5) for a,b in ((-1,1),(1,1),(-1,-1),(1,-1))]; [s.line([(358-30*(1-u)-4*u,-22*(1-u)-3*u,H*u),(358+30*(1-v)+4*v,-22*(1-v)-3*v,H*v)],'#8d98a3',2.4) for u,v in ((.08,.3),(.3,.08),(.34,.55),(.55,.34),(.6,.8),(.8,.6))]; s.ball(358,0,H+8,9,CO); [s.line([(358+k*r*math.cos(a),0,H+8+r*math.sin(a)/CP) for a in [-.7+1.4*j/10 for j in range(11)]],CO,3) for r in (20,33,46) for k in (1,-1)]
    P=ring(n,118,104,90 if n%2 else 60); 
    for i,(x,y) in enumerate(P): s.new(y).house(x,y,0,.95,CR,C(i)); s.new(y-1); s.num(i+1,x+2,y-14,-2,NAVY,18)
    return s.sides(it,[(x+(16 if x>=358 else -16),y,26) for x,y in P])

grp('공간과 배치')
@t('campus','캠퍼스 지도','시설 배치 공간 구성 안내 동선',3,5)
def _(it,ti):
    s=Sc(); n=len(it); s.new(300).box(358,0,-8,340,250,8,GD); s.new(290).flat(strip([(188,-30),(528,-30)],18),0,0,0,1,CR); s.flat(strip([(358,-125),(358,125)],18),0,0,0,1.2,CR); Q=[(250,56),(462,58),(258,-86),(456,-84),(358,-30)]; A=[]
    for i in range(n): x,y=Q[i]; s.new(y); [lambda:(s.bldg(x,y,0,92,40,50,C(i),0,3,6)),lambda:(s.box(x,y,0,90,56,26,C(i)),s.up([(-45,0),(45,0),(0,22)],x,y-28,26,C(i),56,0)),lambda:(s.prism(rrect(104,60,28),x,y,0,1.5,'#e58d6d'),s.prism(rrect(76,36,17),x,y,1.5,1,GD)),lambda:(s.bldg(x,y,0,60,36,40,C(i),0,2,4),s.flag(x,y,40,26,CO,16)),lambda:(s.cyl(x,y,0,26,6,ST),s.face([(x+a,y+b,6.3) for a,b in ngon(21)],WA),s.tube([(x,y,6),(x,y,26)],SKY,4))][i](); s.num(i+1,x+(0 if i!=2 else 0),y-(22 if i in (0,3) else 30 if i==1 else 0),12 if i!=4 else 16,NAVY,18); A.append((x+(26 if x>358 else -26 if x<358 else 6),y-10,12))
    [s.new(y).tree(x,y,0,.5,kind=k) for x,y,k in ((330,90,0),(386,96,1),(330,-70,0),(390,-100,0),(200,0,1),(516,4,0),(334,30,0))]; return s.sides(it,A)
@t('venue','행사장 평면','연수 행사 자리 배치 접수 강의장 준비',3,4)
def _(it,ti):
    s=Sc(); n=len(it); s.new(300).box(358,0,-6,336,236,6,'#efe4cf'); s.new(200).box(358,116,0,336,5,52,'#dfe8ef'); s.box(190,0,0,5,232,30,'#dfe8ef'); s.new(120).box(380,86,0,130,34,8,WD); s.person(350,88,8,.85,CO); s.up(mv(rect(64,34),0,17),400,100,16,NAVY,3,0); s.on(mv(rect(57,28),0,17),'#e8f4fd')
    for r in range(3):
        for c in range(4): x,y=300+c*48,38-r*34; s.new(y).box(x,y,0,17,15,8,C(1)); s.person(x,y,7,.42,C(c+r))
    s.new(-40).desk(248,-78,0,70,20,17); s.person(236,-66,0,.7,BLUE); s.person(264,-66,0,.7,TEAL); s.new(-60).cyl(420,-84,0,20,18,WH); s.cyl(478,-84,0,20,18,WH); [s.cyl(x+a,-84+b,18,4,7,c) for x in (420,478) for a,b,c in ((-7,2,CO),(6,5,YL),(2,-7,GR))]; Q=[(248,-88,12),(380,70,6),(444,4,8),(478,-96,14)]; [s.num(i+1,*Q[i],NAVY,18) for i in range(n)]; return s.sides(it,Q[:n])
@t('booths','줄지은 부스','체험 전시 박람회 참여 공간 운영',3,5)
def _(it,ti):
    s=Sc(); n=len(it); w=W/n-24
    for i,x in enumerate(X(n)):
        s.new(9).box(x,24,0,w,4,66,mix(C(i),'#ffffff',.7)); [s.rod((x+a*(w/2-3),-22,0),(x+a*(w/2-3),-22,62),ST,4) for a in (-1,1)]; s.new(5).person(x-12,8,0,.85,C(i+3)); s.new(0).box(x,-16,0,w-14,16,24,C(i)); m=6; [s.new(-3).face([(x-w/2+w*k/m,26,84),(x-w/2+w*(k+1)/m,26,84),(x-w/2+w*(k+1)/m,-34,62),(x-w/2+w*k/m,-34,62)],C(i) if k%2==0 else '#ffffff',(0,-.5,.8)) for k in range(m)]; [s.prism(sector(0,w/m/2,180,360,6),x-w/2+w*(k+.5)/m,-34,60,2,C(i) if k%2==0 else '#ffffff') for k in range(m)]; s.num(i+1,x,-25,12,NAVY,19)
    return s.cols(it)
@t('dollhouse','집 단면','층과 방마다 다른 쓰임 공간별 활동',4,4)
def _(it,ti):
    s=Sc(); w,h=132,74; A=[]; s.new(50).box(358,24,-7,2*w+26,74,7,ST)
    for k in range(4): c,r=k%2,1-k//2; x=358+(c-.5)*w; z=r*h; s.new(40).box(x,54,z,w,4,h,mix(C(k),'#ffffff',.62)); s.face([(x-w/2,-10,z+.5),(x+w/2,-10,z+.5),(x+w/2,52,z+.5),(x-w/2,52,z+.5)],WD); A.append((x+(c-.5)*60,0,z+26)); s.new(10); [lambda:(s.desk(x-14,20,z,44,20,16),s.laptop(x-14,20,z+20,24,ST),s.person(x+24,14,z,.8,CO)),lambda:(s.shelfmini(x,z) if 0 else [s.stand(x-34+j*13,30,z,20,34-(j*5)%9,10,C(j)) for j in range(4)],s.person(x+34,10,z,.8,BLUE)),lambda:(s.table(x,20,z,24,WD2,15),s.person(x-32,20,z,.75,TEAL),s.person(x+32,20,z,.75,YL)),lambda:(s.screen(x+16,34,z+4,52,32,NAVY,0),s.person(x-26,10,z,.8,CO))][k](); s.new(9); s.num(k+1,x-w/2+16,-10,z+13,NAVY,18)
    s.new(5); [s.box(358+a*w,22,0,5,66,2*h,WH if 0 else '#eef3f7') for a in (-1,0,1)]; s.box(358,22,h-2,2*w,66,4,'#dfe6ec') if 0 else None; s.new(0).up([(-w-14,0),(w+14,0),(0,62)],358,-12,2*h,CO,70,0); s.up(ngon(11,20),358,-13,2*h+24,WH,2,0); return s.sides(it,A)
@t('cityblocks','도시 블록','구역별 특성 지구 지역 사업 배치',4,6)
def _(it,ti):
    s=Sc(); n=len(it); s.new(300).box(170,0,-7,232,176,7,'#66737f',45) if 0 else s.new(300).prism(rot(rect(206,142 if n>4 else 142),45),170,0,-7,7,'#66737f'); A=[]
    for k in range(6):
        c,r=k%3-1,.5-k//3; x,y=rot([(c*66,r*66)],45)[0]; on=k<n; s.new(y+1).prism(rot(rrect(54,54,6),45),170+x,y,0,4,C(k) if on else GD); s.new(y)
        if on: [lambda:s.bldg(170+x,y,4,28,26,60,C(k),45,4,2),lambda:(s.house(170+x-8,y+4,4,.66,CR,C(k)),s.tree(170+x+15,y-4,4,.4)),lambda:(s.tree(170+x-10,y+6,4,.6),s.tree(170+x+10,y,4,.5,kind=1),s.tree(170+x-4,y-12,4,.42)),lambda:(s.box(170+x,y,4,34,30,20,C(k),45),s.cyl(170+x+4,y+6,24,5,24,ST)),lambda:(s.bldg(170+x-6,y+6,4,22,20,40,C(k),45,3,2),s.bldg(170+x+10,y-8,4,18,18,26,YL,45,2,2)),lambda:(s.cyl(170+x,y,4,22,12,C(k)),s.prism(ngon(22),170+x,y,16,14,WH if 0 else mix(C(k),'#ffffff',.4),.35))][k](); s.new(y-20); s.num(k+1,170+x,y-27,5,NAVY,17)
        else: s.tree(170+x,y,4,.6)
    return s.right(it)
@t('park','쉼터 공원','쉬고 만나는 휴식 교류 공간 여건 조성',3,5)
def _(it,ti):
    s=Sc(); n=len(it); s.new(300).prism(rrect(340,236,90),358,0,-7,7,GD); s.new(290).flat(strip(curve([(196,-10),(280,-46),(380,-20),(450,30),(520,20)],8),16),0,0,0,1,CR); Q=[(268,58),(446,-62),(290,-88),(462,82),(372,30)]; K=[lambda x,y:(s.prism(ngon(46,24,32),x,y,0,1.5,WA),s.ship(x,y-2,1,.34)),lambda x,y:(s.cyl(x,y,0,34,5,WD),[s.rod((x+a,y+b,5),(x+a,y+b,40),WH if 0 else ST,4) for a,b in ((-24,14),(24,14),(-24,-14),(24,-14))],s.new(y-20).lathe([(40,40),(3,62)],x,y,0,CO)),lambda x,y:(s.box(x,y,8,46,14,4,WD),s.box(x,y+8,12,46,3,15,WD),[s.box(x+a,y,0,4,12,8,ST) for a in (-18,18)],s.person(x+8,y-3,8,.62,BLUE)),lambda x,y:(s.rod((x-24,y,0),(x-24,y,46),ST,4),s.rod((x+24,y,0),(x+24,y,46),ST,4),s.rod((x-24,y,46),(x+24,y,46),CO,5),s.line([(x-7,y,46),(x-7,y,14)],INK,1.3),s.line([(x+7,y,46),(x+7,y,14)],INK,1.3),s.box(x,y,12,18,8,3,YL)),lambda x,y:(s.cyl(x,y,0,20,8,ST),s.up(star(15),x,y,26,YL,5))]
    for i in range(n): x,y=Q[i]; s.new(y); K[i](x,y); s.new(y-22); s.num(i+1,x,y-24,2,NAVY,17)
    [s.new(y).tree(x,y,0,.62,kind=k) for x,y,k in ((214,24,0),(330,96,1),(398,96,0),(508,-20,0),(224,-56,1),(364,-92,0),(500,52,1))]; return s.sides(it,[(Q[i][0]+(16 if Q[i][0]>358 else -16),Q[i][1],10) for i in range(n)])
@t('crossroad','네거리','만나는 지점 역할이 교차하는 조율 접점',4,4)
def _(it,ti):
    s=Sc(); s.new(300).box(358,0,-7,336,250,7,GD); s.new(290).box(358,0,0,336,58,.8,'#66737f'); s.box(358,0,0,70,250,1,'#66737f'); [s.box(358+a,0,1,18,4,.5,WH) for a in (-150,-116,-82,82,116,150)]; [s.box(358,b,1,4,16,.5,WH) for b in (-108,-80,-52,52,80,108)]; [s.box(358+a*46,-22+j*11,1,14,6,.5,WH) for a in (-1,1) for j in range(5)]; Q=[(260,80),(456,80),(260,-78),(456,-78)]
    for i,(x,y) in enumerate(Q): s.new(y); [lambda:s.bldg(x,y,0,56,42,60,C(0),0,3,4),lambda:(s.house(x-20,y,0,1.05,CR,C(1)),s.tree(x+30,y,0,.7)),lambda:(s.box(x,y,0,74,44,26,C(2)),s.box(x,y,26,78,48,5,WH if 0 else mix(C(2),'#ffffff',.5))),lambda:(s.tree(x-20,y+6,0,.8),s.tree(x+18,y,0,.7,kind=1),s.person(x,y-20,0,.7,CO))][i](); s.new(y-30); s.num(i+1,x,y-26,10,NAVY,18)
    s.new(-14).bus(300,-14,1,58,YL); s.new(-60).cyl(366,-70,1,1,1,ST); s.truck(424,14,1,.62,CO); return s.sides(it,[(x+(30 if x>358 else -30),y,16) for x,y in Q])
@t('hextiles','육각 구역판','권역별 거점 지역 나눔 맞춤 운영',3,6)
def _(it,ti):
    s=Sc(); n=len(it); R=56; Q=[(0,0),(1,0),(.5,-1),(-.5,-1),(-1,0),(-.5,1),(.5,1)]; A=[0]*n; T_=[3,6,1,2,4,5] if 0 else [5,6,1,2,3,4]
    for k,(a,b) in enumerate(Q):
        x,y=170+a*R*1.78,b*R*1.54; i=T_.index(k) if k in T_ else -1; on=0<=i<n; h=(12+6*(i%3)) if on else 8; s.new(y).prism(ngon(R,6,None,math.pi/6),x,y,0,h,C(i) if on else (NAVY if k==0 else '#d6e0e8')); 
        if on: s.num(i+1,x,y-6,h,NAVY,20); [lambda:s.house(x,y+14,h,.55,CR,CO),lambda:s.tree(x,y+16,h,.5),lambda:s.bldg(x,y+16,h,20,18,28,YL,32,2,2)][i%3](); A[i]=(x,y,h)
        elif k==0: s.text(ti or '본부',x,y,h,70,14,1,'#ffffff')
    return s.right(it)
@t('harbor','항구와 부두','들어오고 나가는 창구 공급 교류 거점',3,5)
def _(it,ti):
    s=Sc(); n=len(it); s.new(99).water(358,-16,712,150); s.new(60).box(358,76,-6,700,56,16,ST); [s.new(50).box(90+k*110,80,10,64,30,22,C(k+1)) for k in range(6)]; s.rod((652,70,10),(652,70,92),ORG,7); s.rod((652,70,90),(566,62,90),ORG,5); s.line([(580,62,90),(580,62,54)],INK,1.5)
    for i,x in enumerate(X(n)): s.new(20).box(x-38,14,-4,16,76,9,WD); s.new(0).ship(x+14,-18,0,.92,C(i)); s.new(-1); s.num(i+1,x+14,-34,5,NAVY,18)
    return s.cols(it)
@t('weekgrid','요일 블록 판','요일 시간대 배치 시간표 편성 운영표',3,5)
def _(it,ti):
    s=Sc(); n=len(it); D_='월화수목금'; s.new(300).box(170,0,-7,316,200,7,'#e3eaf0'); H_=[(0,1),(1,2),(2,0),(3,1),(4,2),(1,0),(3,2),(0,2),(4,0),(2,2)]
    for r in range(3):
        for c in range(5): x,y=170+(c-2)*60,62-r*56-6; i=H_.index((c,r)) if (c,r) in H_ else -1; on=i>=0; k=i%n; h=10+7*((i*3)%4) if on else 4; s.new(y).box(x,y,0,52,44,h,C(k) if on else '#f7fafc'); s.num(k+1,x,y,h,NAVY,17) if on else 0
    s.new(301); [s.text(D_[c],170+(c-2)*60,-112,-7,40,13,1,NAVY) for c in range(5)]; return s.right(it)

# ── 200종 뒤에 조금씩 더한 도식. 제안서를 만들 때마다 1~3종을 여기에 잇는다(묶음 이름을 into 로 정한다) ──
def into(n): assert n in GROUP,n; _g[0]=n
into('연결과 협력')
@t('handover','인수인계 책상','인수인계 넘겨주기 자료 이관 종료 뒤 전달',2,5)
def _(it,ti):
    s=Sc(); n=len(it); s.new(60).desk(358,10,0,520,64,34); q=[358+(i-(n-1)/2)*(470/n) for i in range(n)]
    for i,x in enumerate(q): s.new(-4).box(x-6,10,38,56,40,24,[WD,YL,SKY,GR,CO][i],14); s.on; s.new(-6).doc(x-4,6,62,26,32,WH,-18,3,C(i)); s.num(i+1,x-4,-26,50,NAVY,19)
    s.new(20).person(56,14,0,1.75,C(0)); s.person(660,14,0,1.75,C(3)); s.new(-60); go(s,358,-62,0,150,26,YL,4); return s.cols(it,q)
into('안전과 위험 대비')
@t('datalife','개인정보의 한살이','개인정보 수집 보관 이용 파기 보안 자료 폐기',3,5)
def _(it,ti):
    s=Sc(); n=len(it); q=X(n); O={3:(0,1,4),4:(0,1,2,4),5:(0,1,2,3,4)}[n]
    def shred(x): s.box(x,0,26,58,34,22,NAVY); s.box(x,0,0,50,28,26,'#dfe7ee'); s.doc(x,4,46,30,30,WH,-14,2,CO); [s.face([(x-20+k*8,-14.4,4),(x-16+k*8,-14.4,4),(x-16+k*8,-14.4,24),(x-20+k*8,-14.4,24)],WH,raw=1) for k in range(6)]
    F=[lambda x:s.doc(x,0,0,46,62,WH,-20,5,BLUE),lambda x:s.lock(x,0,2,1.35,YL),lambda x:(s.screen(x,0,0,72,50,TEAL),0),lambda x:s.shield(x,0,0,1.05,GR),shred]
    for i,x in enumerate(q): s.new(9).shadow(x+3,2,38,18); s.new(0); F[O[i]](x); s.num(i+1,x-40,-10,62,C(i),20); (go(s.new(5),x+W/n/2-2,0,0,30,20,ST,3) if i<n-1 else 0)
    return s.cols(it,q)
into('디지털과 시스템')
@t('filmstrip','필름 띠','영상 제작 촬영 편집 검수 콘텐츠 개발 순서',3,6)
def _(it,ti):
    s=Sc(); n=len(it); w=684/n; q=X(n,16); s.new(5).up(mv(rect(704,104),0,56),358,0,0,'#2c3a4d',9,0)
    [s.on(mv(rrect(11,7,2),-340+k*20,z),'#ffffff') for k in range(35) for z in (10.5,101.5)]
    for i,x in enumerate(q):
        a=x-358; c=C(i); s.on(mv(rrect(w-12,72,5),a,56),mix(c,'#ffffff',.72)); k=i%6
        if k==0: s.on(mv(rrect(38,46,3),a,56),'#ffffff'); [s.on(mv(rect(26-6*(j%2),3.4),a-3*(j%2),68-j*8),c) for j in range(4)]
        elif k==1: s.on(mv(rrect(40,28,5),a-5,54),c); s.on(mv(ngon(9,20),a-5,54),'#ffffff'); s.on([(a+17,50),(a+30,43),(a+30,65),(a+17,58)],c)
        elif k==2: [s.on(mv(rect(l,6.5),a+o,72-j*11),mix(c,'#ffffff',.2*j)) for j,(l,o) in enumerate(((48,0),(30,-9),(40,-4),(22,8)))]
        elif k==3: s.on(mv(ngon(20,24),a,56),c); s.on(mv(sc(CHECK,12),a,56),'#ffffff')
        elif k==4: s.on(mv(ngon(20,24),a,56),c); s.on([(a-6,46),(a+11,56),(a-6,66)],'#ffffff')
        else: s.on(mv(star(21),a,56),c)
        s.num(i+1,x-w/2+17,-2,84,NAVY,17)
    return s.cols(it,q)
into('사람과 역할')
@t('deskstairs','층층이 상담 창구','문의 민원 상담 1차 2차 단계별 해결 이관 고객지원',2,4)
def _(it,ti):
    s=Sc(); n=len(it); w=640/n; q=X(n,38)
    for i,x in enumerate(q):
        z=16+30*i; s.new(-i).box(x,0,0,w,96,z,mix(C(i),'#ffffff',.1)); s.new(-i-.2).person(x+4,16,z,1.3,C(i+1)); s.new(-i-.4).desk(x+16,-10,z,74,24,14); s.laptop(x+38,-10,z+18,20,ST); s.num(i+1,x+w/2-20,-48.5,z/2,NAVY,20)
        if i==0: s.new(-9).person(x-w*.3,-12,z,1.05,CO)
        if i<n-1: s.new(-9.5); X0=x+w/2; s.line([(X0-24,-34,z+6),(X0-6,-34,z+34),(X0+16,-34,z+36)],CO,3); s.face([(X0+14,-34,z+30),(X0+25,-34,z+36),(X0+14,-34,z+42)],CO,raw=1)
    return s.cols(it,q)
into('수업과 학교')
@t('passport','도장 모으는 여권','이수 인증 참여 기록 도장 수료 활동 확인',3,6)
def _(it,ti):
    s=Sc(); n=len(it); A=[None]*n; L=(n+1)//2; s.new(50).shadow(358,0,176,40)
    def side(x,rr,a,m,o):
        s.new(0 if x<358 else -1).up(mv(rrect(172,172,8),0,86),x,0,0,NAVY,7,rr); s.on(mv(rrect(158,158,5),0,86),CR); y=lambda k:86+(0 if m==1 else 48-k*(96/(m-1))); q=30 if m<3 else 23
        for k in range(m):
            c=C(a+k); u=o*(24 if k%2 else -18); v=y(k); s.on(mv(ngon(q,30),u,v),c); s.on(mv(ngon(q-3,30),u,v),CR); s.on(mv(ngon(q-6,30),u,v),mix(c,'#ffffff',.6)); [s.on(mv(rect(w,3),-u*1.6,v+d),'#e6d8bd') for w,d in ((44,6),(30,-6))]
            P=s.F((u,v),-.6); s.num(a+k+1,*P,c,18); A[a+k]=s.F((u-o*0+(-q if x<358 else q),v),-.6)
    side(270,12,0,L,1); side(446,-12,L,n-L,-1); return s.sides(it,A,left=list(range(L)))
WORDS=lambda q:[w for w in re.split(r'[^0-9A-Za-z가-힣]+',q) if len(w)>1]
def find(q,n=6,items=0,exclude=()):
    """하고 싶은 말로 도식 찾기. 이름·묶음·쓰임 낱말과 앞 두 글자까지 견준다(AI 없음)"""
    W_=WORDS(q); o=[]
    for i,m in enumerate(T.values()):
        if m['id'] in exclude or (items and not m['lo']<=items<=m['hi']): continue
        K=WORDS(m['name']+' '+m['g']+' '+m['kw']); v=sum(max([3 if w==k else 2 if w.startswith(k) or k.startswith(w) else 1 if w[:2]==k[:2] else 0 for k in K]) for w in W_)
        if v: o.append((-v,i,m['id']))
    return [k for _,_,k in sorted(o)[:n]]
def plan(name,items=0):
    """사업 이름마다 묶음별로 먼저 쓸 도식의 순서를 달리한다"""
    s=int(hashlib.sha1(name.encode()).hexdigest(),16); o={}
    for i,g in enumerate(GROUP): v=[k for k in T if T[k]['g']==g and (not items or T[k]['lo']<=items<=T[k]['hi'])]; k=(s>>(i*5))%max(1,len(v)); o[g]=v[k:]+v[:k]
    return o
if __name__=='__main__':
    q=' '.join(sys.argv[1:])
    for k in find(q,8) if q else T: m=T[k]; print(f"{k:12} {m['name']} · {m['g']} · 항목 {m['lo']}~{m['hi']}개"+(' · 숫자 필요' if m['v'] else ''))
