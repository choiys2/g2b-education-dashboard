"""입체 도식 엔진. 3차원 물체를 계산해 draw.io 도형(stencil) 하나하나로 바꾼다. 물체마다 따로 옮기고 키울 수 있다.
눈높이는 30도에서 내려다본 모습으로 고정한다: x 오른쪽, y 깊이(클수록 멀다), z 위. 단위는 픽셀이고 폭은 716.
도식 200종은 iso_types.py, 견본은 iso_samples.py."""
import base64,math,re,zlib
from urllib.parse import quote
from .figs import _tw,NAVY,BLUE,MID,SKY,TEAL,RED,GRAY,ORG
from .dio import NAT,G,wrap,LOOK,INK,LT,PALE,YL,CO,GR,dark
W=716; SP,CP=.5,.866; TAU=math.tau
WD,WD2,ST,WH,GD,CR='#c98f56','#a86f3c','#aeb9c4','#ffffff','#a9d18e','#fff4dc' # 나무 짙은나무 돌 흰색 풀 종이
WA,SK='#8fd0f2','#f3c9a5' # 물 살색
C6=[BLUE,YL,TEAL,CO,MID,'#9a7ff0']
def _mix(a,b,k):
    A,B=[[int(x[i:i+2],16) for i in (1,3,5)] for x in (a,b)]; return '#'+''.join(f'{max(0,min(255,round(p+(q-p)*k))):02x}' for p,q in zip(A,B))
def mix(a,b,k):
    o=_mix(a,b,k)
    if a.lower() in NATURE: NATURE.add(o); NAT.add(o[1:])
    return o
_L=(-.42,-.52,.74); _q=lambda v:round(v/.075)*.075
# 나무·풀·물·살색처럼 자연의 색은 테마를 입혀도 바꾸지 않는다
NATURE={c.lower() for c in (WD,WD2,GD,WA,SK,GR,CR,'#6dbb5b','#78c566','#8cc48a','#a9d3a5','#7fb77e','#4f9a43','#e0b67c','#b98a5a','#f0d9a0','#e9dcc0','#f7d9b8','#7a5234','#4a3a38','#5aa83a','#d9534f','#e0b000')}
lk=lambda:'line' if LOOK[0]=='sketch' else LOOK[0]
def dk(c):
    """이 색으로 칠한 면이 지금 그림풍에서 흰 글자를 얹을 만큼 짙은가"""
    return dark({'line':lambda:_mix(c,'#ffffff',.78),'soft':lambda:_mix(c,'#ffffff',.38)}.get(lk(),lambda:c)())
def tone(c,n):
    """면의 방향에 따라 밝기를 정한다"""
    o=_tone(c,n)
    if c.lower() in NATURE: NAT.add(o[1:])
    return o
def _tone(c,n):
    if lk()=='line': c=_mix(c,'#ffffff',.78)
    elif lk()=='soft': c=_mix(c,'#ffffff',.38)
    l=math.sqrt(sum(v*v for v in n)) or 1; k=_q(sum(a*b for a,b in zip(n,_L))/l-.55)
    if lk()=='line': k*=.45
    return _mix(c,'#ffffff',min(.5,k*.9)) if k>0 else _mix(c,'#14233a',min(.42,-k*.46))
def ngon(r,n=28,ry=None,a0=0): return [(r*math.cos(a0+TAU*i/n),(ry or r)*math.sin(a0+TAU*i/n)) for i in range(n)]
def rect(w,d): return [(-w/2,-d/2),(w/2,-d/2),(w/2,d/2),(-w/2,d/2)]
def rrect(w,d,r,n=5):
    o=[]
    for cx,cy,a in ((w/2-r,-d/2+r,-90),(w/2-r,d/2-r,0),(-w/2+r,d/2-r,90),(-w/2+r,-d/2+r,180)): o+=[(cx+r*math.cos(math.radians(a+90*i/n)),cy+r*math.sin(math.radians(a+90*i/n))) for i in range(n+1)]
    return o
def rot(p,d): c,s=math.cos(math.radians(d)),math.sin(math.radians(d)); return [(x*c-y*s,x*s+y*c) for x,y in p]
def sc(p,k,ky=None): return [(x*k,y*(ky or k)) for x,y in p]
def mv(p,dx,dy=0): return [(x+dx,y+dy) for x,y in p]
def star(r,n=5,k=.45): return [((r if i%2==0 else r*k)*math.sin(TAU*i/2/n),(r if i%2==0 else r*k)*math.cos(TAU*i/2/n)) for i in range(2*n)][::-1]
def gearp(r,n=10,k=.8):
    o=[]
    for i in range(n):
        for a,q in ((-.27,k),(-.17,1),(.17,1),(.27,k)): t=TAU*(i+a)/n; o.append((r*q*math.cos(t),r*q*math.sin(t)))
    return o
def arrowp(l,w,h=None,k=.5): h=h or w*.9; return [(0,-w*k/2),(l-h,-w*k/2),(l-h,-w/2),(l,0),(l-h,w/2),(l-h,w*k/2),(0,w*k/2)]
def sector(r0,r1,a,b,n=None,ky=1): # 각도(도), 반시계
    n=n or max(3,int(abs(b-a)/9)); t=[math.radians(a+(b-a)*i/n) for i in range(n+1)]; return [(r1*math.cos(q),r1*math.sin(q)*ky) for q in t]+([(r0*math.cos(q),r0*math.sin(q)*ky) for q in reversed(t)] if r0 else [(0,0)])
def arcarrow(r,w,a,b,head=14):
    """둥근 화살표(바닥용). a→b 도, b 쪽이 화살촉"""
    s=1 if b>a else -1; m=b-s*head; p=sector(r-w/2,r+w/2,a,m); n=len(p)//2; q=lambda R,d:(R*math.cos(math.radians(d)),R*math.sin(math.radians(d)))
    o=p[:n]+[q(r+w,m),q(r,b),q(r-w,m)]+p[n:]; return o if s>0 else o[::-1]
def strip(pts,w):
    """꺾은 길을 폭 있는 띠로"""
    L,R=[],[]
    for i,(x,y) in enumerate(pts):
        a=pts[max(0,i-1)]; b=pts[min(len(pts)-1,i+1)]; dx,dy=b[0]-a[0],b[1]-a[1]; l=math.hypot(dx,dy) or 1; nx,ny=-dy/l*w/2,dx/l*w/2; L.append((x+nx,y+ny)); R.append((x-nx,y-ny))
    return R+L[::-1]
def curve(pts,n=8):
    """점을 지나는 부드러운 길"""
    P=[pts[0]]+list(pts)+[pts[-1]]; o=[]
    for i in range(1,len(P)-2):
        for j in range(n):
            t=j/n; o.append(tuple(.5*(2*P[i][k]+(P[i+1][k]-P[i-1][k])*t+(2*P[i-1][k]-5*P[i][k]+4*P[i+1][k]-P[i+2][k])*t*t+(3*P[i][k]-P[i-1][k]-3*P[i+1][k]+P[i+2][k])*t**3) for k in range(len(P[1]))))
    return o+[tuple(pts[-1])]
def ccw(p): return p if sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(p,p[1:]+p[:1]))>0 else p[::-1]
HEART=[(16*math.sin(t)**3/17,(13*math.cos(t)-5*math.cos(2*t)-2*math.cos(3*t)-math.cos(4*t))/17) for t in [TAU*i/30 for i in range(30)]]
SHIELD=[(0,-1),(.45,-.72),(.75,-.3),(.82,.2),(.82,.75),(.4,.82),(0,1),(-.4,.82),(-.82,.75),(-.82,.2),(-.75,-.3),(-.45,-.72)]
CHECK=[(-.8,0),(-.55,.27),(-.2,-.1),(.6,.75),(.88,.48),(-.2,-.7)]
CROSS=[(-.28,-.9),(.28,-.9),(.28,-.28),(.9,-.28),(.9,.28),(.28,.28),(.28,.9),(-.28,.9),(-.28,.28),(-.9,.28),(-.9,-.28),(-.28,-.28)]
CLOUD=[(-1,-.4),(.95,-.4)]+[(cx+r*math.cos(math.radians(a)),cy+r*math.sin(math.radians(a))) for cx,cy,r,f,t in ((.9,-.05,.36,-60,80),(.45,.28,.42,20,130),(-.18,.42,.5,30,165),(-.8,.0,.42,100,240)) for a in range(f,t+1,20)]
BOLT=[(-.1,-1),(.5,.15),(.1,.15),(.35,1),(-.45,-.1),(-.05,-.1)]
def puzzle(s,r=1,t=1,l=-1,b=-1):
    """퍼즐 조각. 변마다 1 볼록 -1 오목 0 곧음 (오른쪽 위 왼쪽 아래)"""
    h=s/2; o=[]
    for k,ang in ((b,0),(r,90),(t,180),(l,270)):
        e=[(-h,-h)]
        if k: e+=[(-s*.09,-h)]+[(s*.15*math.cos(math.radians(a)),-h-k*(s*.13+s*.15*math.sin(math.radians(a)))) for a in range(-150+360,-31,-30) if 0]+[(q*s*.15*math.cos(math.radians(a)),-h-k*(s*.11+s*.14*math.sin(math.radians(a)))) for q in (1,) for a in (215,180,145,110,70,35,0,-35)]+[(s*.09,-h)]
        o+=rot(e,ang)
    return o
class Sc:
    """장면. 물체를 놓고 마지막에 이름표를 붙이면 높이가 저절로 정해진다"""
    def __init__(s): s.o=[]; s.tx=[]; s.ln=[]; s.cur=None
    P=staticmethod(lambda x,y,z=0:(x,-y*SP-z*CP))
    def new(s,y=0): s.cur=[]; s.o.append((y,len(s.o),s.cur)); return s
    def face(s,p3,c,n=None,k=None,w=.7,raw=0): s.cur.append((([s.P(*p) for p in p3]),c if raw else tone(c,n or (0,0,1)),k,w)); return s
    def line(s,p3,c=INK,w=1.4): s.cur.append(([s.P(*p) for p in p3],None,c,w)); return s
    # ── 기본 덩어리
    def prism(s,b,x,y,z,h,c,top=1,tc=None,cap=1,top_xy=(0,0)):
        """바닥 모양 b 를 위로 h 만큼. top=윗면 비율(0 이면 뿔)"""
        b=ccw(b); n=len(b); q=[]
        for i in range(n):
            (ax,ay),(bx,by)=b[i],b[(i+1)%n]; ex,ey=bx-ax,by-ay; l=math.hypot(ex,ey)
            if l<1e-6: q.append(None); continue
            nx,ny=ey/l,-ex/l; d=((ax+bx)/2*nx+(ay+by)/2*ny)*(1-top); nn=(nx,ny,d/h if h else 0); q.append(tone(c,nn) if -.866*nn[1]+.5*nn[2]>.004 else None)
        i0=next((i for i in range(n) if q[i] is None),0); runs=[]; i=0
        while i<n:
            a=(i0+i)%n; col=q[a]; j=i
            while j+1<n and q[(i0+j+1)%n]==col: j+=1
            if col: runs.append(([(i0+k)%n for k in range(i,j+2)],col))
            i=j+1
        U=lambda p:(x+p[0]*top+top_xy[0],y+p[1]*top+top_xy[1],z+h); D=lambda p:(x+p[0],y+p[1],z)
        runs.sort(key=lambda r:-sum(b[k][1] for k in r[0])/len(r[0]))
        sm=lk()=='line' and n>=16 and len(runs)>1
        for ix,col in runs: s.cur.append(([s.P(*D(b[k])) for k in ix]+[s.P(*U(b[k])) for k in reversed(ix)],col,col if sm else None,.7))
        if sm: # 선 그림풍에서 둥근 옆면은 바깥 테두리만 긋는다
            V=[i%n for i in range(i0,i0+n+1) if q[i%n] or q[(i-1)%n]]; V=list(dict.fromkeys(V)); L=[s.P(*D(b[k])) for k in V]+[s.P(*U(b[k])) for k in reversed(V)]; s.cur.append((L+L[:1],None,INK,1))
        if cap and top>.01: s.face([U(p) for p in b],tc or c,(0,0,1))
        return s
    def up(s,p,x,y,z,c,t=8,r=-24,fc=None):
        """세운 판. p=(가로,높이) 모양을 뒤로 t 만큼 두껍게, r 도 돌려 세운다"""
        p=ccw(p); n=len(p); co,si=math.cos(math.radians(r)),math.sin(math.radians(r)); F=lambda q,d=0:(x+q[0]*co-d*si,y+q[0]*si+d*co,z+q[1]); q=[]
        for i in range(n):
            (ax,az),(bx,bz)=p[i],p[(i+1)%n]; l=math.hypot(bx-ax,bz-az) or 1; nx,nz=(bz-az)/l,-(bx-ax)/l; nn=(nx*co,nx*si,nz); q.append(tone(c,nn) if -.866*nn[1]+.5*nn[2]>.004 else None)
        for i in range(n):
            if q[i]: s.cur.append(([s.P(*F(p[i])),s.P(*F(p[(i+1)%n])),s.P(*F(p[(i+1)%n],t)),s.P(*F(p[i],t))],q[i],None,.7))
        s.cur.append(([s.P(*F(v)) for v in p],tone(fc or c,(si,-co,.35)),None,.7)); s.F=F; return s
    def on(s,p,c,raw=1,k=None,w=.7): s.cur.append(([s.P(*s.F(v,-.4)) for v in p],c,k,w)); return s # 방금 세운 판의 앞면에 그린다
    def onl(s,p,c,w=1.4): s.cur.append(([s.P(*s.F(v,-.4)) for v in p],None,c,w)); return s
    def lathe(s,pr,x,y,z,c,n=28):
        """돌려 깎기. pr=[(반지름,높이)] 아래에서 위로"""
        for (r0,z0),(r1,z1) in zip(pr,pr[1:]):
            if z1-z0<.01: continue
            if r0<.01: s.prism(ngon(r1,n),x,y,z+z1-.01,.01,c) if 0 else s._inv(x,y,z+z0,r1,z1-z0,c,n)
            else: s.prism(ngon(r0,n),x,y,z+z0,z1-z0,c,r1/r0,cap=0)
        r,h=pr[-1]
        if r>.5: s.face([(x+a,y+b,z+h) for a,b in ngon(r,n)],c)
        return s
    def _inv(s,x,y,z,r,h,c,n): return s.prism(ngon(.5,n),x,y,z,h,c,r/.5,cap=0)
    def ball(s,x,y,z,r,c):
        """공. z 는 공의 가운데 높이"""
        X,Y=s.P(x,y,z); q=lambda k,dx,dy,col:s.cur.append(([(X+dx+r*k*math.cos(TAU*i/30),Y+dy+r*k*math.sin(TAU*i/30)) for i in range(30)],col,None,.4))
        q(1,0,0,tone(c,(.5,-.6,-.35))); q(.86,-r*.11,-r*.12,tone(c,(0,-.8,.35))); q(.6,-r*.24,-r*.27,tone(c,(-.3,-.5,.8))); 
        if lk()!='line' and r>7: q(.17,-r*.4,-r*.45,mix(tone(c,_L),'#ffffff',.6))
        return s
    def box(s,x,y,z,w,d,h,c,r=0,tc=None): return s.prism(rot(rect(w,d),r),x,y,z,h,c,tc=tc)
    def cyl(s,x,y,z,r,h,c,tc=None,top=1): return s.prism(ngon(r),x,y,z,h,c,top,tc)
    def cone(s,x,y,z,r,h,c): return s.prism(ngon(r),x,y,z,h,c,0)
    def flat(s,p,x,y,z,h,c,tc=None): return s.prism(p,x,y,z,h,c,tc=tc)
    def shadow(s,x,y,r,ry=None): return s.face([(x+a,y+b,0) for a,b in ngon(r,28,ry or r)],'#dbe3ea',raw=1)
    def rod(s,a,b,c,w=5): # 막대. 밝은 줄 하나로 둥글게
        p,q=s.P(*a),s.P(*b); s.cur+=[([p,q],None,tone(c,(.4,-.7,0)),w),([(p[0]-w*.16,p[1]-w*.12),(q[0]-w*.16,q[1]-w*.12)],None,tone(c,(-.4,-.4,.8)),w*.42)]; return s
    def tube(s,p3,c,w=10):
        P=[s.P(*p) for p in p3]; s.cur+=[(P,None,tone(c,(.5,-.6,-.2)),w),([(a-w*.08,b-w*.12) for a,b in P],None,tone(c,(-.2,-.6,.6)),w*.62),([(a-w*.12,b-w*.24) for a,b in P],None,mix(tone(c,_L),'#ffffff',.35),w*.18)]; return s
    # ── 물건
    def person(s,x,y,z=0,k=1,c=BLUE,cap=None,skin=SK,hair='#4a3a38'):
        s.lathe([(10*k,0),(11.5*k,3*k),(9.5*k,17*k),(8.5*k,24*k),(3.4*k,30*k)],x,y,z,c); s.ball(x,y,z+39*k,9.6*k,skin)
        X,Y=s.P(x,y,z+39*k); r=9.6*k; s.cur.append(([(X+r*1.03*math.cos(math.radians(a)),Y+r*1.03*math.sin(math.radians(a))) for a in range(172,379,12)]+[(X+r*.55,Y-r*.42),(X-r*.2,Y-r*.52),(X-r*.75,Y-r*.2)],tone(hair,(0,-.5,.8)),None,.4))
        if cap: s.flat(rot(rect(24*k,24*k),45),x,y,z+48*k,2.4*k,cap); s.line([(x,y,z+51*k),(x+13*k,y-4*k,z+50*k),(x+13*k,y-4*k,z+42*k)],YL,1.6)
        return s
    def tree(s,x,y,z=0,k=1,c='#6dbb5b',kind=0):
        s.cyl(x,y,z,3.6*k,14*k,WD2)
        if kind: [s.cone(x,y,z+(10+i*12)*k,(17-4*i)*k,22*k,c) for i in range(3)]
        else: s.ball(x+7*k,y,z+24*k,11*k,c); s.ball(x-7*k,y,z+25*k,12*k,c); s.ball(x,y-1,z+35*k,13*k,c)
        return s
    def bldg(s,x,y,z,w,d,h,c,r=35,rows=3,cols=3,win=WH,roof=None):
        b=rot(rect(w,d),r); s.prism(b,x,y,z,h,c,tc=roof)
        for (ax,ay),(bx,by),m in ((b[0],b[1],cols),(b[3],b[0],max(1,round(cols*d/w)))):
            ex,ey=bx-ax,by-ay; l=math.hypot(ex,ey); nn=(ey/l,-ex/l,0)
            if -.866*nn[1]<=.05: continue
            for i in range(rows):
                for j in range(m):
                    u0,u1=(j+.24)/m,(j+.76)/m; v0,v1=z+h*(i+.3)/(rows+.1),z+h*(i+.78)/(rows+.1); s.face([(x+ax+ex*u,y+ay+ey*u,v) for u,v in ((u0,v0),(u1,v0),(u1,v1),(u0,v1))],mix(tone(win,nn),'#bfe3f7',.35),raw=1,w=.2)
        return s
    def house(s,x,y,z,k,c,rc=CO,r=32):
        w,d,h=34*k,28*k,24*k; s.box(x,y,z,w,d,h,c,r); q=lambda a,b,e:(x+rot([(a,b)],r)[0][0],y+rot([(a,b)],r)[0][1],z+e); u=w/2+3*k; v=d/2+3*k; t=h+17*k; nf=rot([(0,-1)],r)[0]; ns=rot([(-1,0)],r)[0]
        s.face([q(-w/2,-d/2,h),q(-w/2,d/2,h),q(-w/2,0,t)],c,(*ns,0)); s.face([q(-u,-v,h-1),q(u,-v,h-1),q(u,0,t+2),q(-u,0,t+2)],rc,(nf[0],nf[1],.9))
        s.face([q(-6*k,-d/2-.3,0),q(2*k,-d/2-.3,0),q(2*k,-d/2-.3,14*k),q(-6*k,-d/2-.3,14*k)],WD2,(*nf,0)); s.face([q(6*k,-d/2-.3,8*k),q(13*k,-d/2-.3,8*k),q(13*k,-d/2-.3,16*k),q(6*k,-d/2-.3,16*k)],'#dff1fb',raw=1); return s
    def book(s,x,y,z,w,d,h,c,r=20):
        """눕힌 책"""
        t=min(3,h*.2); s.box(x,y,z,w,d,t,c,r); a,b=rot([(1.5,2)],r)[0]; s.prism(rot(rect(w-5,d-5),r),x+a,y+b,z+t,h-2*t,CR); s.box(x,y,z+h-t,w,d,t,c,r); e=rot([(-w/2,-d/2),(-w/2,d/2)],r); s.prism(rot(mv(rect(3,d),-w/2+1.5),r),x,y,z,h,c); return s
    def stand(s,x,y,z,w,h,t,c,r=-24):
        """세운 책(책등이 앞)"""
        s.up(rect_z(t,h),x,y,z,c,w,r); s.on([(-t/2,h*.74),(t/2,h*.74),(t/2,h*.86),(-t/2,h*.86)],mix(tone(c,_L),'#ffffff',.55)); return s
    def obook(s,x,y,z,w,d,c,pg=WH):
        """펼친 책"""
        s.box(x,y,z,w+8,d+7,4,c)
        for g in (1,-1):
            q=[(x+g*w/2*u,z+4+7*math.sin(math.pi*min(1,u*1.05))**.7*(1-u*.35)+2) for u in [i/8 for i in range(9)]]; s.face([(a,y-d/2,z+4) for a in (x,x+g*w/2)]+[(a,y-d/2,b) for a,b in reversed(q)],pg,(0,-1,0)); s.face([(a,y-d/2,b) for a,b in q]+[(a,y+d/2,b) for a,b in reversed(q)],pg,(-g*.25,-.2,1))
            for j in range(4): v=y-d/2+d*(.2+.18*j); s.line([(a,v,b+.4) for a,b in q[2:8]],'#c5d2dd',1.3)
        return s.line([(x,y-d/2,z+7),(x,y+d/2,z+7)],'#9fb2c4',1.2)
    def screen(s,x,y,z,w,h,c,r=0,fc='#e8f4fd',stand=1):
        if stand: s.cyl(x,y+4,z,w*.2,3,ST); s.box(x,y+5,z+3,7,5,13,ST); z+=14
        s.up(mv(rrect(w,h,5),0,h/2),x,y,z,c,6,r); s.on(mv(rect(w-9,h-9),0,h/2),tone(fc,_L)); return s
    def laptop(s,x,y,z,w,c,fc='#e8f4fd'):
        h=w*.62; s.up(mv(rrect(w,h,5),0,h/2),x,y+w*.32,z+3,c,4,0); s.on(mv(rect(w-9,h-9),0,h/2),tone(fc,_L)); s.new(y-1); s.flat(rrect(w+8,w*.66,6),x,y-1,z,4,ST); s.face([(x+a*w*.42,y+b,z+4.2) for a,b in ((-1,w*.24),(1,w*.24),(1,-w*.06),(-1,-w*.06))],'#66727f'); s.face([(x+a*w*.13,y+b,z+4.2) for a,b in ((-1,-w*.12),(1,-w*.12),(1,-w*.27),(-1,-w*.27))],'#d5dde4'); return s
    def doc(s,x,y,z,w,h,c=WH,r=-24,lines=4,k=BLUE):
        s.up([(-w/2,0),(w/2,0),(w/2,h-w*.24),(w/2-w*.24,h),(-w/2,h)],x,y,z,'#b9c9d8',3,r,fc='#fbfdff'); s.onl([(-w/2,0),(-w/2,h),(w/2-w*.24,h),(w/2,h-w*.24),(w/2,0),(-w/2,0)],'#a9bccd',1); s.on([(w/2-w*.24,h),(w/2-w*.24,h-w*.24),(w/2,h-w*.24)],'#d5e0ea'); s.on([(-w*.36,h*.8),(w*.12,h*.8),(w*.12,h*.88),(-w*.36,h*.88)],k)
        for i in range(lines): v=h*(.66-.15*i); s.onl([(-w*.36,v),(w*(.36 if i%2==0 else .2),v)],'#aebdca',max(1.3,h*.035))
        return s
    def gear(s,x,y,z,r,c,t=9,rr=-24,n=10): s.up(gearp(r,n),x,y,z,c,t,rr); s.on(ngon(r*.36,20),tone(mix(c,'#14233a',.3),(0,-1,0))); s.on(mv(ngon(r*.36,20),-r*.05,-r*.06) if 0 else ngon(r*.27,20),tone(WH,_L)); return s
    def fgear(s,x,y,z,r,c,h=12,n=10,a0=0): s.prism(rot(gearp(r,n),a0),x,y,z,h,c); s.face([(x+a,y+b,z+h+.1) for a,b in ngon(r*.36,22)],mix(c,'#14233a',.32)); s.face([(x+a,y+b-r*.05,z+h+.1) for a,b in ngon(r*.29,22)],WH); return s
    def bulb(s,x,y,z,k=1,c=YL): s.lathe([(8*k,0),(8*k,13*k)],x,y,z,ST); [s.line([(x+8.2*k*math.cos(t),y+8.2*k*math.sin(t),z+q*k) for t in [math.pi+math.pi*i/8 for i in range(9)]],'#7e8b97',1.3) for q in (4,8)]; s.lathe([(8*k,13*k),(12*k,20*k),(19*k,30*k)],x,y,z,c); s.ball(x,y,z+38*k,20.5*k,c); return s
    def flag(s,x,y,z,h,c,w=24): s.rod((x,y,z),(x,y,z+h),ST,3); s.up([(0,h-17),(w,h-15),(w*.78,h-8.5),(w,h-1),(0,h)],x+1.5,y,z,c,2,0); return s
    def pin(s,x,y,z,k,c): s.lathe([(.6,0),(4*k,9*k),(9.5*k,19*k)],x,y,z,c); s.ball(x,y,z+27*k,12*k,c); X,Y=s.P(x,y,z+27*k); s.cur.append(([(X+a,Y+b) for a,b in ngon(4.8*k,20)],'#ffffff',None,.3)); return s
    def coin(s,x,y,z,r,n=1,c=YL):
        for i in range(n): s.cyl(x+(i%2)*1.2,y,z+i*5.2,r,4.6,c)
        s.face([(x+((n-1)%2)*1.2+a,y+b,z+n*5.2-.4) for a,b in ngon(r*.68)],mix(c,'#c98a00',.28)); return s
    def trophy(s,x,y,z,k=1,c=YL): s.box(x,y,z,26*k,20*k,9*k,WD2); s.tube([(x-15*k,y,z+46*k),(x-25*k,y,z+42*k),(x-19*k,y,z+29*k),(x-8*k,y,z+26*k)],c,4*k); s.tube([(x+15*k,y,z+46*k),(x+25*k,y,z+42*k),(x+19*k,y,z+29*k),(x+8*k,y,z+26*k)],c,4*k); s.lathe([(9*k,9*k),(3.5*k,14*k),(3.5*k,20*k),(12*k,27*k),(17*k,38*k),(18*k,52*k)],x,y,z,c); s.face([(x+a,y+b,z+52.2*k) for a,b in ngon(14.5*k)],mix(c,'#8a6200',.4)); return s
    def target(s,x,y,z,r,c=CO,rr=-24):
        s.rod((x-r*.55,y+10,z),(x-r*.2,y+6,z+r*1.2),WD2,4); s.rod((x+r*.55,y+10,z),(x+r*.2,y+6,z+r*1.2),WD2,4); s.up(mv(ngon(r,32),0,r*1.15),x,y,z,WH,7,rr)
        for k,q in ((.98,c),(.76,WH),(.54,c),(.32,WH),(.15,c)): s.on(mv(ngon(r*k,30),0,r*1.15),tone(q,(-.3,-.8,.4)))
        return s
    def glass(s,x,y,z,r,c=NAVY): # 돋보기
        s.rod((x+r*.75,y-2,z-r*.75),(x+r*1.75,y-4,z-r*1.75),WD2,max(5,r*.26)); s.up(ngon(r*1.16,32),x,y,z,c,6,0); s.on(ngon(r*.93,30),'#e4f4fd'); s.on([(-r*.62,r*.1),(-r*.35,r*.58),(r*.05,r*.72),(-r*.2,r*.45),(-r*.45,r*.05)],'#ffffff'); return s
    def lock(s,x,y,z,k=1,c=YL): s.tube([(x-10*k,y+3,z+22*k),(x-10*k,y+3,z+36*k),(x-6*k,y+3,z+43*k),(x+2*k,y+3,z+45*k),(x+8*k,y+3,z+41*k),(x+11*k,y+3,z+35*k),(x+11*k,y+3,z+22*k)],ST,6*k); s.up(mv(rrect(38*k,30*k,5*k),0,15*k),x,y-5,z,c,15*k,-20); s.on(mv(ngon(4.6*k,18),0,18*k),INK); s.on([(-2*k,16*k),(2*k,16*k),(3.2*k,6*k),(-3.2*k,6*k)],INK); return s
    def key(s,x,y,z,k=1,c=YL): s.up(rrect(48*k,7*k,2*k) and [(6*k,-3.5*k),(50*k,-3.5*k),(50*k,-13*k),(44*k,-13*k),(44*k,-7*k),(39*k,-7*k),(39*k,-11*k),(33*k,-11*k),(33*k,-3.5*k),(33*k,3.5*k),(6*k,3.5*k)][::-1],x,y,z,c,6,-18); s.up(ngon(13*k,26),x-4*k,y,z,c,6,-18); s.on(mv(ngon(5*k,18),-1*k,0),tone(WH,_L)); return s
    def shield(s,x,y,z,k,c,mark=1): s.up(sc(SHIELD,30*k,33*k),x,y,z+33*k,c,8,-20); s.on(sc(SHIELD,24*k,27*k),mix(tone(c,_L),'#ffffff',.3)); s.on(sc(CHECK,14*k),'#ffffff') if mark else 0; return s
    def chest(s,x,y,z,k,c=WD,lid=YL): s.box(x,y+17*k,z+22*k,56*k,3,22*k,c); s.box(x,y,z,56*k,34*k,24*k,c); s.face([(x+a*25*k,y+b*14*k,z+24.2*k) for a,b in ((-1,-1),(1,-1),(1,1),(-1,1))],mix(c,'#14233a',.55),raw=1); s.up(mv(rect(9*k,12*k),0,18*k),x,y-17*k-1,z,lid,2,0); return s
    def cloud(s,x,y,z,k,c='#d7ebf8'): s.up(sc(CLOUD,34*k,27*k),x,y,z,c,10,0); return s
    def ship(s,x,y,z,k,c=CO):
        h=[(-34*k,0),(-26*k,-11*k),(16*k,-11*k),(36*k,0),(16*k,11*k),(-26*k,11*k)]; s.prism(sc(h,.8),x,y,z,13*k,c,1.25,tc=WD); s.rod((x-2*k,y,z+13*k),(x-2*k,y,z+58*k),WD2,3); s.up([(0,18*k),(26*k,20*k),(3*k,56*k),(0,56*k)],x,y,z,WH,2,0); s.up([(0,18*k),(-20*k,20*k),(-2*k,48*k),(0,48*k)][::-1],x-4*k,y,z,YL,2,0); return s
    def rocket(s,x,y,z,k,c=BLUE):
        s.cone(x,y,z-0,7*k,0.1,ORG) if 0 else None
        for a in (-1,1): s.up([(0,0),(a*15*k,-6*k),(a*11*k,14*k),(0,24*k)],x+a*9*k,y,z+10*k,CO,3,0)
        s.lathe([(8*k,6*k),(12*k,14*k),(14*k,32*k),(12*k,48*k)],x,y,z,WH); s.lathe([(12*k,48*k),(8*k,58*k),(.4,70*k)],x,y,z,c); X,Y=s.P(x,y-13*k,z+34*k); [s.cur.append(([(X+a,Y+b) for a,b in ngon(r*k,22)],q,None,.3)) for r,q in ((6.4,tone(c,_L)),(4.4,'#dff1fb'))]; return s
    def fire(s,x,y,z,k): X,Y=s.P(x,y,z); [s.cur.append(([(X+a*k*q,Y+b*k*q) for a,b in ((-8,0),(8,0),(6,12),(0,30),(-6,12))],c,None,.3)) for q,c in ((1,ORG),(.6,YL))]; return s
    def cone_t(s,x,y,z,k=1): s.box(x,y,z,22*k,22*k,3*k,ORG); s.lathe([(8*k,3*k),(6.2*k,11*k)],x,y,z,ORG); s.lathe([(6.2*k,11*k),(4.6*k,18*k)],x,y,z,WH); s.lathe([(4.6*k,18*k),(2*k,30*k)],x,y,z,ORG); return s
    def pot(s,x,y,z,k,c=CO): s.lathe([(10*k,0),(14*k,18*k)],x,y,z,c); s.lathe([(16*k,18*k),(16*k,23*k)],x,y,z,c); s.face([(x+a,y+b,z+23.2*k) for a,b in ngon(13.5*k)],'#7a5234'); return s
    def leaf(s,x,y,z,a,l,c='#6dbb5b'): p=[(l*u,l*.24*math.sin(math.pi*u)) for u in [i/7 for i in range(8)]]; s.up(rot(p+[(u,-v) for u,v in p[-2:0:-1]],a),x,y,z,c,1,0); return s
    def sprout(s,x,y,z,k,lv=2,c='#6dbb5b'):
        s.rod((x,y,z),(x,y,z+(8+11*lv)*k),'#4f9a43',2.6+k*.8)
        for i in range(lv): h=z+(9+11*i)*k; s.leaf(x,y,h,28,(19-i*1.5)*k,c); s.leaf(x,y,h+3*k,152,(19-i*1.5)*k,c)
        return s
    def balloon(s,x,y,z,k,c): s.line([(x,y,z),(x+4*k,y,z+14*k),(x-3*k,y,z+28*k),(x,y,z+40*k)],'#8d98a3',1.1); s.lathe([(4*k,38*k),(.6,42*k)],x,y,z,c); s.lathe([(3*k,41*k),(12*k,50*k),(17*k,60*k)],x,y,z,c); s.ball(x,y,z+68*k,18.5*k,c); return s
    def clock(s,x,y,z,r,c=NAVY,a=(-60,60)):
        s.up(ngon(r,36),x,y,z,c,9,-18); s.on(ngon(r*.82,34),'#ffffff'); [s.onl([(r*q*math.cos(TAU*i/12),r*q*math.sin(TAU*i/12)) for q in (.68,.76)],INK,1.6) for i in range(12)]; [s.onl([(0,0),(r*l*math.sin(math.radians(t)),r*l*math.cos(math.radians(t)))],q,w) for l,t,q,w in ((.42,a[0],INK,3),(.6,a[1],CO,2.2))]; s.on(ngon(r*.07,12),INK); return s
    def bus(s,x,y,z,l,c=YL):
        s.box(x,y,z+7,l,26,30,c); f=y-13.4; n=max(3,int(l/17))
        for i in range(n): u=x-l/2+5+(l-10)/n*i; s.face([(u+1.5,f,z+21),(u+(l-10)/n-1.5,f,z+21),(u+(l-10)/n-1.5,f,z+33),(u+1.5,f,z+33)],'#dff1fb',raw=1)
        for u in (-l*.3,l*.3): X,Y=s.P(x+u,y-14,z+7); [s.cur.append(([(X+a,Y+b) for a,b in ngon(r,20)],q,None,.3)) for r,q in ((7,INK),(3,'#cfd8e0'))]
        return s
    def truck(s,x,y,z,k,c,cab=YL):
        s.box(x+27*k,y,z+6*k,20*k,24*k,24*k,cab); s.face([(x+30*k,y-12.4*k,z+17*k),(x+36*k,y-12.4*k,z+17*k),(x+36*k,y-12.4*k,z+26*k),(x+30*k,y-12.4*k,z+26*k)],'#dff1fb',raw=1); s.box(x-10*k,y,z+6*k,52*k,26*k,36*k,c)
        for u in (-24,0,27): X,Y=s.P(x+u*k,y-13*k,z+6*k); [s.cur.append(([(X+a,Y+b) for a,b in ngon(r*k,20)],q,None,.3)) for r,q in ((6.5,INK),(2.8,'#cfd8e0'))]
        return s
    def horn(s,x,y,z,k,c=CO):
        s.tube([(x-14*k,y+2,z-2*k),(x-12*k,y+2,z-17*k),(x-5*k,y+2,z-18*k)],ST,5*k); s.up([(-26*k,-6*k),(22*k,-22*k),(22*k,22*k),(-26*k,6*k)],x,y,z,c,14*k,0); X,Y=s.P(x+22*k,y,z); [s.cur.append(([(X+a*k,Y+b*k) for a,b in ngon(r,26,ry)],q,None,.4)) for r,ry,q in ((8,20,mix(c,'#ffffff',.35)),(5,14,mix(c,'#14233a',.35)))]; s.up(mv(rect(9*k,17*k),-28*k),x,y,z,ST,12*k,0); return s
    def magnet(s,x,y,z,k,c=CO): p=sector(13*k,27*k,0,180,14); p=[(27*k,-20*k)]+p[:15]+[(-27*k,-20*k),(-13*k,-20*k)]+p[15:]+[(13*k,-20*k)]; s.up(p,x,y,z,c,10*k,-14); [s.on([(a*13*k,-20*k),(a*27*k,-20*k),(a*27*k,-10*k),(a*13*k,-10*k)],'#dfe5ea') for a in (1,-1)]; return s
    def pencil(s,x,y,z,l,c,a=0,r=7):
        """기울인 연필. (x,z) 끝에서 a 도 방향으로 l"""
        p=lambda q:rot(q,a); s.up(p([(r*2.6,-r),(l-r*2.4,-r),(l-r*2.4,r),(r*2.6,r)]),x,y,z,c,r*1.6,0); s.on(p([(r*2.6,-r*.35),(l-r*2.4,-r*.35),(l-r*2.4,r*.35),(r*2.6,r*.35)]),mix(tone(c,_L),'#ffffff',.4)); s.on(p([(0,0),(r*2.6,-r),(r*2.6,r)]),'#f7d9b8'); s.on(p([(0,0),(r*.9,-r*.35),(r*.9,r*.35)]),INK); s.on(p([(l-r*2.4,-r),(l-r*1.6,-r),(l-r*1.6,r),(l-r*2.4,r)]),'#dfe5ea'); s.on(p([(l-r*1.6,-r),(l-r*.5,-r),(l,-r*.4),(l,r*.4),(l-r*.5,r),(l-r*1.6,r)]),'#ff9aa8'); return s
    def table(s,x,y,z,r,c=WD,h=16): s.cyl(x,y,z,r*.2,h,WD2); s.cyl(x,y,z+h,r,4,c); return s
    def desk(s,x,y,z,w,d,h,c=WD): [s.box(x+a*(w/2-3),y+b*(d/2-3),z,4,4,h,WD2) for a,b in ((-1,1),(1,1),(-1,-1),(1,-1))]; s.box(x,y,z+h,w,d,4,c); return s
    def door(s,x,y,z,w,h,c,open=0): s.up(mv(rect(w+8,h+4),0,h/2+2),x,y,z,WH,6,0); s.on(mv(rect(w,h),0,h/2),mix(NAVY,'#ffffff',.1) if open else tone(c,_L)); (s.face([(x-w/2,y-1,z),(x-w/2-w*.35,y-w*.7,z),(x-w/2-w*.35,y-w*.7,z+h),(x-w/2,y-1,z+h)],c,(1,-.4,0)) if open else s.on(mv(ngon(2.6,14),w*.32,h*.48),YL)); return s
    def mount(s,x,y,z,r,h,c='#7fb77e',snow=1,n=9,a0=.3):
        b=[(r*(1+.13*math.sin(i*2.7))*math.cos(a0+TAU*i/n),r*.8*(1+.1*math.cos(i*1.9))*math.sin(a0+TAU*i/n)) for i in range(n)]; s.prism(b,x,y,z,h,c,0)
        if snow: s.prism(sc(b,.3),x,y,z+h*.7,h*.3,WH,0)
        return s
    def water(s,x,y,w,d,z=0): s.flat(rrect(w,d,min(d,w)*.3),x,y,z-6,6,WA); [s.line([(x+w*(u+t*.02),y+d*v+2*math.sin(t*1.6),z+.3) for t in range(6)],'#ffffff',1.4) for u,v in ((-.38,-.2),(-.05,.25),(.22,-.3),(.3,.18),(-.25,.05))]; return s
    # ── 글과 마무리
    def text(s,t,x,y,z,w=90,fs=12,b=1,fc=None):
        X,Y=s.P(x,y,z); fc=INK if fc=='#ffffff' and lk()=='line' else fc; s.tx.append((t,X,Y,w,fs,b,fc or '#222222')); return s
    def num(s,i,x,y,z,c=NAVY,d=19): X,Y=s.P(x,y,z); s.tx.append((str(i),X,Y,d,11.5,1,c,'dot')); return s
    def leader(s,a,b,k='#8d98a3'): s.ln.append((a,b,k)); return s
    def _emit(s,g,dx,dy):
        for _,_,ps in sorted(s.o,key=lambda o:(-o[0],o[1])):
            xs=[p[0] for q in ps for p in q[0]]; ys=[p[1] for q in ps for p in q[0]]
            if not xs: continue
            x0,y0=min(xs)-1,min(ys)-1; w,h=max(xs)-x0+1,max(ys)-y0+1; o=[]
            for q,f,k,lw in ps:
                d='<path>'+''.join(f'<{"line" if i else "move"} x="{x-x0:.1f}" y="{y-y0:.1f}"/>' for i,(x,y) in enumerate(q))+('<close/>' if f else '')+'</path>'
                if f: L=lk()=='line'; o.append(f'<fillcolor color="{f}"/><strokecolor color="{k or (INK if L else f)}"/><strokewidth width="{1 if L else lw}"/>{d}<fillstroke/>')
                else: o.append(f'<strokecolor color="{k}"/><strokewidth width="{lw}"/>{d}<stroke/>')
            x=f'<shape w="{w:.1f}" h="{h:.1f}" aspect="variable" strokewidth="inherit"><connections/><foreground><linejoin join="round"/><linecap cap="round"/>{"".join(o)}</foreground></shape>'
            z=zlib.compressobj(9,zlib.DEFLATED,-15); e=base64.b64encode(z.compress(quote(x,safe="~()*!.'").encode())+z.flush()).decode()
            g.v('',x0+dx,y0+dy,w,h,f'shape=stencil({e});',f='#ffffff',k='#ffffff')
        for a,b,k in s.ln: g.e(p0=(a[0]+dx,a[1]+dy),p1=(b[0]+dx,b[1]+dy),st='endArrow=oval;endFill=1;endSize=4;startArrow=none;',k=k,w=1.1)
        for t,X,Y,w,fs,b,fc,*m in s.tx:
            if m: g.v(t,X+dx-w/2,Y+dy-w/2,w,w,'ellipse;strokeWidth=1.5;',f=fc,k='#ffffff',fs=fs,b=1)
            else: n=wrap(t,w,fs).count('\n')+1; g.t(t,X+dx-w/2,Y+dy-fs*.675*n,w,fs,b,fc)
    def bbox(s):
        P=[(p[0]+a*q[3]/2,p[1]+a*q[3]/2) for o in s.o for q in o[2] for p in q[0] for a in (-1,1)]+[(X+a*(w if m else 0)/2,Y+a*(w/2 if m else fs*.675*(wrap(t,w,fs).count('\n')+1))) for t,X,Y,w,fs,b,fc,*m in s.tx for a in (-1,1)]
        return min(p[0] for p in P),min(p[1] for p in P),max(p[0] for p in P),max(p[1] for p in P)
    def cols(s,items,xs=None,w=None,gap=8,color=0,top=0):
        """아래(또는 위)에 칸마다 이름과 설명"""
        n=len(items); xs=xs or X(n); w=w or min(min([b-a for a,b in zip(xs,xs[1:])]+[W])-8,190); x0,y0,x1,y1=s.bbox(); bl=[wrap(i.d,w,11.4) for i in items]; nm=[wrap(i.n,w,13.2) for i in items]; m=max(q.count('\n')+1 for q in nm)*17.8; lh=m+max((q.count('\n')+1 if q else 0) for q in bl)*15.4; H=y1-y0+gap+lh+7; g=G(H); dy=3-y0+(lh+gap if top else 0); s._emit(g,0,dy); y=2 if top else y1-y0+gap+3
        for i,(it,x) in enumerate(zip(items,xs)): xx=max(0,min(W-w,x-w/2)); g.t(it.n,xx,y,w,13.2,1,C6[i%6] if color and dark(C6[i%6]) else '#1d2f45',h=m); g.t(it.d,xx,y+m,w,11.4,0,'#444444') if it.d else 0
        return g.out()
    def sides(s,items,anc,lw=178,left=None,dot=1):
        """왼쪽·오른쪽 글과 이음선. anc=[(x,y,z)] 물체 위의 점"""
        A=[s.P(*a) for a in anc]; x0,y0,x1,y1=s.bbox(); n=len(items); mid=(x0+x1)/2; ix=sorted(range(n),key=lambda i:A[i][0]); L=[i for i in ix if (A[i][0]<mid if left is None else i in left)]; R=[i for i in ix if i not in L]
        if left is None:
            while len(L)>len(R)+1: R.insert(0,L.pop())
            while len(R)>len(L)+1: L.append(R.pop(0))
        hh=lambda i:17.8*(wrap(items[i].n,lw,13.2).count('\n')+1)+15.4*(wrap(items[i].d,lw,11.4).count('\n')+1 if items[i].d else 0); need=max(sum(hh(i)+12 for i in q) for q in (L,R)); ah=y1-y0; H=max(ah,need)+6; g=G(H); dy=(H-ah)/2-y0; dx=W/2-mid; s._emit(g,dx,dy)
        for q,rt in ((L,0),(R,1)):
            q.sort(key=lambda i:A[i][1]); tot=sum(hh(i) for i in q); sp=(H-tot)/(len(q) or 1); y=sp/2
            for i in q:
                h=hh(i); x=W-lw if rt else 0; al='left' if rt else 'right'; m=17.8*(wrap(items[i].n,lw,13.2).count('\n')+1); g.t(items[i].n,x,y,lw,13.2,1,'#1d2f45',al,h=m); g.t(items[i].d,x,y+m,lw,11.4,0,'#444444',al) if items[i].d else 0
                a=(x-5 if rt else lw+5,y+9); b=(A[i][0]+dx,A[i][1]+dy); k=(a[0]+(-14 if rt else 14),a[1])
                if dot: g.e(p0=a,p1=b,pts=[k],st='endArrow=oval;endFill=1;endSize=4;',k='#7b8b9a',w=1.1)
                y+=h+sp
        return g.out()
    def right(s,items,anc=None,lw=330,cs=None):
        """그림은 왼쪽, 설명은 오른쪽 줄. 번호나 이음선으로 잇는다"""
        x0,y0,x1,y1=s.bbox(); n=len(items); aw=W-lw-26; rh=[max(36,17.8+15.4*(wrap(i.d,lw-28,11.4).count('\n')+1 if i.d else 0)+9) for i in items]; H=max(y1-y0,sum(rh))+6; g=G(H); dx=aw/2-(x0+x1)/2; dy=(H-(y1-y0))/2-y0; s._emit(g,dx,dy); y=(H-sum(rh)*(1 if sum(rh)>=H-7 else min(1.25,(H-6)/sum(rh))))/2; k=min(1.25,max(1,(H-6)/sum(rh)))
        for i,it in enumerate(items):
            x=W-lw; c=(cs or C6)[i%len(cs or C6)]; h=rh[i]*k; g.v(str(i+1),x,y+h/2-10,20,20,'rounded=1;arcSize=30;',f=c,fs=11.5,b=1); g.t(it.n,x+28,y+(h-rh[i])/2+3,lw-28,13.2,1,'#1d2f45','left'); g.t(it.d,x+28,y+(h-rh[i])/2+21,lw-28,11.4,0,'#444444','left') if it.d else 0
            if i: g.e(p0=(x,y),p1=(W-2,y),st='endArrow=none;',k='#dfe5ea',w=1)
            if anc: a=s.P(*anc[i]); g.e(p0=(x-4,y+h/2),p1=(a[0]+dx,a[1]+dy),pts=[(x-16,y+h/2)],st='endArrow=oval;endFill=1;endSize=4;',k='#9aa8b5',w=1.1)
            y+=h
        return g.out()
def rect_z(w,h): return [(-w/2,0),(w/2,0),(w/2,h),(-w/2,h)]
def X(n,m=0): return [m+(W-2*m)*(i+.5)/n for i in range(n)]
class It:
    """항목 하나: 이름, 설명, 값(숫자나 짧은 글)"""
    def __init__(s,a):
        a=(a,) if isinstance(a,str) else tuple(a); s.n,s.d,s.v=(a+('','','')[len(a):])[:3]
    @property
    def f(s): m=re.search(r'\d+(?:\.\d+)?',str(s.v)); return float(m[0]) if m else 0
