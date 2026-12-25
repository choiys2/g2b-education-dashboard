"""draw.io 도식 22종. 값만 넘기면 draw.io 편집기가 그려 준다(폭 716, 결과는 SVG + 고칠 수 있는 .drawio).
쪽을 만드는 동안에는 자리표만 남기고, make 가 한 번에 그려 넣는다. 같은 그림은 다시 그리지 않는다(out/dio/).
사용: from proposal_studio.std.dio import *   /   관계마다 무엇을 쓸지: python -m proposal_studio.std.dio "사업 이름"
draw.io 는 npm 묶음 @next-ai-drawio/mcp-server(Apache-2.0, 0.4.15 고정)에 든 것을 쓴다. 127.0.0.1 안에서만 돈다."""
import hashlib,json,math,os,re,subprocess,sys,tempfile
from html import escape
from pathlib import Path
from .figs import _tw,counted,NAVY,BLUE,MID,SKY,TEAL,RED,GRAY,ORG
VER='0.4.15'; LT,PALE,YL,CO,GR='#cfe0ef','#eef4f9','#ffd93b','#ff7f6b','#7cc242'; INK='#24384f'
CS=[BLUE,NAVY,TEAL,MID,ORG,GRAY]; REG={}; LOOK=['flat']
__all__='road belt board metro mind layers clock bpmn ribbon bubbles decide venn seq gate ring state journey split pyramid quad signal dots'.split()
dark=lambda c:c.startswith('#') and sum(int(c[i:i+2],16)*k for i,k in ((1,.3),(3,.59),(5,.11)))<150
def wrap(t,w,fs):
    """폭에 맞춰 낱말에서 줄을 바꾼다. '/' 가 아니라 줄바꿈 글자로 직접 나눌 수도 있다"""
    out=[]
    for ln in re.sub(r'\*\*|</?b>','',str(t)).split('\n'):
        cur=''
        for x in ln.split(' '):
            if cur and _tw(cur+' '+x,fs)>w: out.append(cur); cur=x
            else: cur=(cur+' '+x).strip()
        out.append(cur)
    return '\n'.join(out)
class G:
    def __init__(s,h): s.h=h=round(h); s.c=[]; s.n=1; s.v('',0,0,716,h,'fillColor=none;strokeColor=none;')
    def v(s,t,x,y,w,h,st='',f=None,k=None,fs=12,b=0,fc=None,ww=0,main=0):
        """도형 하나. f=바탕 k=선 fs=글자 b=굵게 fc=글자색 ww=줄바꿈 폭 main=1 이면 풍(look)을 입힌다"""
        s.n+=1; i=f'n{s.n}'; L=LOOK[0]
        if main and L=='sketch' and f: st+='sketch=1;curveFitting=1;jiggle=1.4;fillStyle=solid;'; k=k or INK
        if main and L=='line' and f and f not in('none','#ffffff'): k=k or f; fc=fc or (f if dark(f) else INK); f='#ffffff'; st+='strokeWidth=2;'
        if main and L=='soft': st+='rounded=1;arcSize=18;' if 'shape=' not in st and 'ellipse' not in st else ''
        fc=fc or ('#ffffff' if f and f!='none' and dark(f) else '#222222')
        t=wrap(t,ww or 9999,fs)
        s.c.append(f'<mxCell id="{i}" value="{escape(t).replace(chr(10),"&#10;")}" style="html=0;{st}{f"fillColor={f};" if f else ""}{f"strokeColor={k};" if k else "strokeColor=none;" if "strokeColor" not in st else ""}fontFamily=Nanum Gothic;fontSize={fs};fontStyle={1 if b else 0};fontColor={fc};" vertex="1" parent="1"><mxGeometry x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" as="geometry"/></mxCell>'); return i
    def t(s,t,x,y,w,fs=12,b=0,fc='#222222',a='center',h=None,ww=None):
        t=wrap(t,ww or w,fs); h=h or fs*1.35*(t.count('\n')+1); return s.v(t,x,y,w,h,f'text;align={a};verticalAlign=middle;spacing=0;',fs=fs,b=b,fc=fc)
    def e(s,a=None,b=None,t='',st='',k='#66727f',pts=(),p0=None,p1=None,w=1.6,fs=11,fc='#333333',tb='#ffffff'):
        s.n+=1; g=''.join(f'<mxPoint x="{x:.1f}" y="{y:.1f}"/>' for x,y in pts)
        q=''.join(f'<mxPoint x="{p[0]:.1f}" y="{p[1]:.1f}" as="{n}"/>' for p,n in ((p0,'sourcePoint'),(p1,'targetPoint')) if p)
        s.c.append(f'<mxCell id="n{s.n}" value="{escape(str(t)).replace(chr(10),"&#10;")}" style="html=0;strokeColor={k};strokeWidth={w};fontFamily=Nanum Gothic;fontSize={fs};fontColor={fc};{"labelBackgroundColor="+tb+";" if t else ""}{"endArrow=block;endFill=1;endSize=5;" if "endArrow" not in st else ""}{st}" edge="1" parent="1"{f" source=\"{a}\"" if a else ""}{f" target=\"{b}\"" if b else ""}><mxGeometry relative="1" as="geometry">{q}{f"<Array as=\"points\">{g}</Array>" if g else ""}</mxGeometry></mxCell>')
    def out(s):
        x='<mxGraphModel><root><mxCell id="0"/><mxCell id="1" parent="0"/>'+''.join(s.c)+'</root></mxGraphModel>'; k=hashlib.sha1(x.encode()).hexdigest()[:14]; REG[k]=(x,s.h); return f'<!--DIO:{k}-->'
E='ellipse;'; R='rounded=1;arcSize=14;'; ARC='shape=mxgraph.basic.partConcEllipse;'
def road(stops,h=200):
    """굽은 길. 연혁, 몇 달짜리 여정. stops=[(때,이름,설명)] 4~6"""
    n=len(stops); g=G(h); X=[70+i*(576/(n-1)) for i in range(n)]; Y=[h*.42+(28 if i%2 else -28) for i in range(n)]
    P=[(10,h*.42)]+[(x,y) for x,y in zip(X,Y)]+[(706,h*.42)]
    for w,k,d in ((26,'#5a6472',''),(2,'#ffffff','dashed=1;dashPattern=6 5;')): g.e(p0=P[0],p1=P[-1],pts=P[1:-1],st=f'curved=1;endArrow=none;{d}',w=w,k=k)
    for i,((a,b,c),x,y) in enumerate(zip(stops,X,Y)):
        y+=(-7 if i%2 else 7); u=i%2==0; col=CS[i%3] if i<n-1 else CO; w=576/(n-1)*1.02+(0 if n>4 else -10); x0=max(0,min(716-w,x-w/2))
        g.v('',x-13,y-36,26,36,'shape=mxgraph.infographic.circularCallout2;dy=6;',f='#ffffff',k=col)
        g.t(a,x0,y-55,w,12.5,1,col); g.t(b,x0,h-44,w,12.8,1); g.t(c,x0,h-26,w,11,0,'#555555')
    return g.out()
def belt(steps,h=112):
    """컨베이어. 며칠 안에 끝나는 작업 순서. steps=[(때,이름,설명)] 3~5"""
    n=len(steps); g=G(h); w=700/n
    g.v('',4,h-26,708,20,'rounded=1;arcSize=50;',f='#5a6472')
    for i in range(18): g.v('',12+i*39.2,h-23,14,14,E,f='#dfe5ea',k='#8d98a3')
    for i,(a,b,c) in enumerate(steps):
        x=8+i*w; g.v('',x+4,14,w-22,h-41,'shape=cube;size=9;darkOpacity=0.08;darkOpacity2=0.12;',f=[LT,'#dff0ec','#fdf3d3','#fde3dd',PALE][i%5],k='#8fa6b8',main=1)
        cw=w-34; g.t(b,x+7,27,cw,13,1,INK); g.t(c,x+7,45,cw,11,0,'#444444',h=h-41-34)
        g.v(a,x+14,3,max(58,_tw(a,11.5)+18),20,'rounded=1;arcSize=50;',f=CS[i%3],fs=11.5,b=1)
        if i<n-1: g.v('',x+w-14,h/2-14,14,18,'shape=singleArrow;arrowWidth=0.4;arrowSize=0.6;',f=CO)
    return g.out()
def board(cols,h=None):
    """붙임쪽지 게시판. 묶어서 나눈 목록. cols=[(이름,[글])] 2~3, 글 3~5개"""
    n=len(cols); w=(716-10*(n-1))/n; m=max(len(c[1]) for c in cols); rows=math.ceil(m/2); cw=(w-26)/2; H=h or 42+rows*52; g=G(H); C=['#fff3b0','#d9ecf9','#dff0d8','#fde3dd']
    for i,(t,l) in enumerate(cols):
        x=i*(w+10); g.v('',x,0,w,H,'rounded=1;arcSize=3;',f='#f3efe6',k='#c9b98f'); g.v(t,x+8,7,w-16,24,'shape=tape;size=0.12;' if 0 else '',f=[NAVY,BLUE,TEAL][i%3],fs=12.8,b=1,main=1)
        for j,q in enumerate(l):
            last=j==len(l)-1 and j%2==0; ww=w-18 if last else cw
            g.v(q,x+9+(j%2)*(cw+8),38+j//2*52,ww,46,f'shape=note;size=9;rotation={[-.7,.6,.5,-.6][j%4]};shadow=0;',f=C[(j+i)%4],k='#c8c2ae',fs=11.3,ww=ww-16)
    return g.out()
def metro(lines,stops,h=190):
    """노선도. 두 사업·여러 담당이 함께 가고 갈아타는 일정.
    lines=[(이름,색,[(칸,줄)])] 지나는 자리, stops=[(칸,줄 또는 (줄,줄),때,이름,설명,위/아래)] 칸 0~, 줄 0~"""
    nc=max(p[0] for l in lines for p in l[2]); nr=max(p[1] for l in lines for p in l[2]); g=G(h); X=lambda c:92+c*(572/nc); Y=lambda r:h/2-(nr*26)/2+r*26
    for t,c,p in lines:
        P=[(X(a),Y(b)) for a,b in p]; q=[P[0]]
        for a,b in zip(P,P[1:]):
            if a[1]!=b[1]: m=(a[0]+b[0])/2; q+=[(m-13,a[1]),(m+13,b[1])]
            q.append(b)
        g.e(p0=q[0],p1=q[-1],pts=q[1:-1],st='endArrow=none;rounded=1;arcSize=16;',k=c,w=9)
        w=_tw(t,11.5)+14; g.v(t,max(0,q[0][0]-w-12),q[0][1]-11,w,22,'rounded=1;arcSize=30;',f=c,fs=11.5,b=1)
    st=572/nc
    for c,r,a,b,d,u in stops:
        rr=r if isinstance(r,tuple) else (r,r); y0,y1=Y(rr[0]),Y(rr[1]); x=X(c); g.v('',x-9,y0-9,18,y1-y0+18,'rounded=1;arcSize=50;strokeWidth=3;',f='#ffffff',k=INK)
        w=min(st*1.9,170); x0=max(0,min(716-w,x-w/2)); dl=wrap(d,w,11); k=dl.count('\n')+1
        if u: y=y0-16-14*k-36; g.t(a,x0,y,w,11.5,1,RED); g.t(b,x0,y+15,w,13,1); g.t(d,x0,y+33,w,11,0,'#555555')
        else: y=y1+14; g.t(a,x0,y,w,11.5,1,RED); g.t(b,x0,y+15,w,13,1); g.t(d,x0,y+33,w,11,0,'#555555')
    return g.out()
def mind(root,br,h=None):
    """생각 지도. 하나에서 여러 갈래로 나뉘는 안내. br=[(갈래,할 일,꼬리표)] 4~6, 왼쪽·오른쪽으로 번갈아"""
    L,Rr=br[1::2],br[::2]; m=max(len(L),len(Rr)); H=h or m*62+6; g=G(H); c=g.v(root,283,H/2-33,150,66,E,f=NAVY,fs=14,b=1,ww=120,main=1)
    for side,S in ((1,Rr),(0,L)):
        for i,(a,b,t) in enumerate(S):
            y=H/2+(i-(len(S)-1)/2)*62; k=[BLUE,TEAL,ORG,MID,CO][(i*2+(1-side))%5]; x=470 if side else 0
            q=g.v(a,x,y-25,246,25,'rounded=1;arcSize=50;' ,f=k,fs=11.8,b=1,ww=232,fc='#ffffff',main=1); g.e(c,q,st=f'curved=1;edgeStyle=orthogonalEdgeStyle;endArrow=none;exitX={1 if side else 0};exitY=0.5;entryX={0 if side else 1};entryY=0.5;',k=k,w=3)
            g.t(b+(f'  ({t})' if t else ''),x+4,y+3,238,11.5,0,'#333333')
    return g.out()
def layers(rows,h=None):
    """포갠 판. 아래가 받쳐야 위가 서는 층. rows=[(이름,설명,오른쪽 값)] 위에서 아래로 3~5"""
    n=len(rows); H=h or n*44+30; g=G(H); C=[CO,YL,SKY,MID,NAVY][-n:] if n<5 else [CO,YL,SKY,MID,NAVY]
    for i in range(n-1,-1,-1):
        a,b,v=rows[i]; y=4+i*44; c=C[i]
        g.v('',8,y+9,250,52,'shape=rhombus;' if 0 else 'rhombus;',f='#8d98a3'); g.v(a,8,y,250,52,'rhombus;strokeWidth=1.5;',f=c,k='#ffffff',fs=14.5,b=1,main=1)
        g.e(p0=(258,y+26),p1=(300,y+26),st='endArrow=oval;endFill=1;endSize=4;dashed=1;',k='#8d98a3',w=1.2)
        g.t(b,308,y+16,250,12.3,0,'#333333','left'); g.t(v,566,y+14,148,14,1,RED,'right')
        if i: g.e(p0=(308,y+4),p1=(712,y+4),st='endArrow=none;',k='#dfe5ea',w=1)
    return g.out()
def clock(parts,total,unit='분',title='',h=176):
    """시계. 정해진 시간을 나눠 쓰는 순서. parts=[(이름,분,설명)] total=한 바퀴"""
    g=G(h); d=h-10; u=0; cx=5+d/2; n=len(parts); C=[BLUE,TEAL,NAVY,ORG,MID,GRAY]; rh=(h-8)/n
    for i,(a,v,t) in enumerate(parts):
        f=v/total; g.v('',5,5,d,d,ARC+f'startAngle={u:.4f};endAngle={min(.9999,u+f):.4f};arcWidth=0.36;',f=C[i%6],k='#ffffff',main=0)
        m=2*math.pi*(u+f/2); r=d*.41; g.t(str(v),cx+r*math.sin(m)-16,5+d/2-r*math.cos(m)-8,32,12.5,1,'#ffffff',h=16)
        y=4+i*rh; g.v('',d+34,y+rh/2-8,16,16,E,f=C[i%6]); g.t(a,d+58,y,150,12.8,1,'#222222','left',h=rh); g.t(t,d+212,y,716-d-214,11.8,0,'#444444','left',h=rh); u+=f
        if i: g.e(p0=(d+34,y),p1=(712,y),st='endArrow=none;',k='#dfe5ea',w=1)
    g.t(title or f'{total}{unit}',cx-34,5+d/2-14,68,17,1,NAVY,h=28)
    return g.out()
def bpmn(lanes,nodes,links,rh=62):
    """업무 절차도(BPMN). 시작·끝·판단이 있는 업무. lanes=[이름], nodes={키:(줄,칸,글,종류)} 종류 s 시작 e 끝 t 일 g 판단 d 문서 b 저장, links=[(키,키,글)] 칸 0~5"""
    H=len(lanes)*rh+2; g=G(H); nc=max(v[1] for v in nodes.values()); st=612/(nc+1); I={}
    for i,t in enumerate(lanes): g.v('',0,1+i*rh,715,rh,'',f='#ffffff' if i%2 else '#f6f8fa',k='#9fb2c4'); g.v(t,0,1+i*rh,92,rh,'',f=[BLUE,NAVY,TEAL,GRAY][i%4],k='#ffffff',fs=12.3,b=1,ww=84,main=1)
    top={b for a,b,_ in links if nodes[a][0]<nodes[b][0]}
    for k,(r,c,t,y) in nodes.items():
        cx=100+st*(c+.5); cy=1+r*rh+rh/2; w=min(st-16,118)
        if y in 'se': I[k]=g.v('',cx-13,cy-13,26,26,f'{E}strokeWidth={3.5 if y=="e" else 1.8};',f='#ffffff',k=TEAL if y=='s' else RED); g.t(t,cx-st/2,cy-28 if y=='e' and k not in top else cy+13,st,10.8,0,'#444444')
        elif y=='g': I[k]=g.v('',cx-17,cy-17,34,34,'rhombus;strokeWidth=1.8;',f=YL,k='#8a6d00'); g.t(t,cx+19,cy-29,st/2+14,10.8,1,'#6b5500','left')
        elif y=='d': I[k]=g.v(t,cx-w/2,cy-21,w,42,'shape=document;size=0.16;',f='#fff8df',k='#b99a3b',fs=11.6,b=1,ww=w-10)
        elif y=='b': I[k]=g.v(t,cx-w/2,cy-23,w,46,'shape=cylinder3;size=7;spacingTop=6;',f=LT,k=MID,fs=11.4,b=1,ww=w-10)
        else: I[k]=g.v(t,cx-w/2,cy-19,w,38,'rounded=1;arcSize=22;strokeWidth=1.6;',f='#ffffff',k=[BLUE,NAVY,TEAL,GRAY][r%4],fs=11.8,b=1,ww=w-10)
    for a,b,t in links: g.e(I[a],I[b],t,'edgeStyle=orthogonalEdgeStyle;rounded=1;arcSize=8;jettySize=10;'+('dashed=1;' if t=='~' else ''),fs=10.8) if t!='~' else g.e(I[a],I[b],'','edgeStyle=orthogonalEdgeStyle;rounded=1;dashed=1;jettySize=10;')
    return g.out()
def ribbon(steps,h=None):
    """접은 리본. 준비부터 마감까지 내려가는 순서. steps=[(때,이름,설명)] 3~5"""
    n=len(steps); H=h or n*36+10; g=G(H)
    for i,(a,b,c) in enumerate(steps):
        y=2+i*36; x=i*16; k=[BLUE,NAVY,TEAL,MID,ORG][i%5]
        g.v('',x+150,y+15,20,22,'shape=mxgraph.basic.orthogonal_triangle;flipV=1;flipH=1;' ,f='#5a6472') if i<n-1 else None
        g.v(a,x,y,170,30,'shape=mxgraph.infographic.ribbonSimple;notch1=12;notch2=0;',f=k,fs=12.5,b=1,main=0); g.v('',x+170,y,716-x-170-(n-1-i)*16-2,30,'shape=mxgraph.infographic.ribbonSimple;notch1=0;notch2=12;',f=[PALE,'#eef1f6','#e8f4f1',PALE,'#fdf6e6'][i%5])
        g.t(b,x+182,y,168,12.8,1,k,'left',h=30); g.t(c,x+346,y,716-x-346-(n-1-i)*16-20,11.7,0,'#333333','left',h=30)
    return g.out()
def bubbles(items,h=132):
    """자라는 말풍선. 생각·질문이 깊어지는 과정. items=[(때,말)] 3~5, 뒤로 갈수록 커진다"""
    n=len(items); g=G(h); W=[1+.24*i for i in range(n)]; u=(716-(n-1)*8)/sum(W); x=0; C=['#eef4f9','#d9ecf9','#dff0d8','#fff3b0','#fde3dd']
    for i,(a,b) in enumerate(items):
        w=u*W[i]; hh=(h-34)*(.62+.38*i/(n-1)); y=h-30-hh
        g.v(b,x,y,w,hh+12,f'shape=wedgeRoundRectCallout;' if 0 else f'shape=callout;rounded=1;arcSize=16;size=12;position=0.2;position2=0.16;base=16;',f=C[i%5],k='#8fa6b8',fs=11.6+.35*i,b=i==n-1,ww=w-18,main=1); g.v(a,x+4,h-19,max(44,_tw(a,11.5)+16),19,'rounded=1;arcSize=50;',f=CS[i%3],fs=11.5,b=1); x+=w+8
    return g.out()
def decide(start,rows,h=None):
    """예·아니오 갈림길. 차례로 물어 가며 정하는 일. rows=[(물음,그렇다면 할 일,때)] 3~5"""
    n=len(rows); w=716/n; H=h or 186; g=G(H); g.v(start.replace('\n',' '),0,0,716,24,'rounded=1;arcSize=50;',f=NAVY,fs=12.6,b=1,main=1); I=[]
    for i,(a,b,t) in enumerate(rows):
        x=i*w; I.append(g.v(a,x+6,40,w-22,72,'rhombus;strokeWidth=1.6;',f='#fff3b0',k='#b99a3b',fs=11.5,b=1,ww=(w-22)*.66,main=1)); q=g.v(b,x+6,134,w-22,H-136-19,R,f='#ffffff',k=BLUE,fs=11.5,ww=w-34)
        g.e(I[-1],q,'예',k=TEAL,fs=11,fc=TEAL); g.v(t,x+6,H-18,w-22,18,'',f=PALE,fs=11.2,b=1,fc=RED)
    g.e(p0=(6+(w-22)/2,24),p1=(6+(w-22)/2,40),k=NAVY)
    for a,b in zip(I,I[1:]): g.e(a,b,'',k='#8d98a3')
    for i in range(n-1): g.t('아니오',i*w+w-32,58,48,10.3,0,'#666666')
    return g.out()
def venn(a,b,mid,h=172):
    """겹친 원. 다른 점과 같은 점. a,b=(이름,[글]), mid=(이름,[글])"""
    g=G(h); st=E+'opacity=55;strokeWidth=2;'; g.v('',1,1,439,h-2,st,f='#cfe6f6',k=BLUE); g.v('',276,1,439,h-2,st,f='#d5ecdf',k=TEAL)
    for (t,l),x,w,k in ((a,44,216,BLUE),(mid,287,142,'#7a4b00'),(b,456,216,TEAL)):
        ls=[wrap(q,w-(0 if t==mid[0] else 10),11.5) for q in l]; H=22+sum(16*(q.count('\n')+1)+4 for q in ls); y=(h-H)/2; g.t(t,x,y,w,13.6,1,k); y+=23
        for q in ls: m=16*(q.count('\n')+1); g.t(q,x,y,w,11.5,0,'#222222',h=m); y+=m+4
    return g.out()
def seq(actors,msgs,h=None):
    """주고받는 순서(시퀀스). 누가 누구에게 언제 무엇을. actors=[이름], msgs=[(보내는 번호,받는 번호,글,때)] 같은 번호면 스스로 하는 일"""
    n=len(actors); st=600/n; H=h or 40+len(msgs)*27; g=G(H); X=[112+st*(i+.5) for i in range(n)]
    for i,(x,a) in enumerate(zip(X,actors)): g.e(p0=(x,28),p1=(x,H-2),st='endArrow=none;dashed=1;',k='#9fb2c4',w=1.3); g.v(a,x-62,0,124,27,R,f=[BLUE,NAVY,TEAL,GRAY][i%4],fs=12.6,b=1,main=1)
    for j,(a,b,t,w) in enumerate(msgs):
        y=54+j*27; g.v('',0,y-15,100,24,'',f=PALE if j%2==0 else '#ffffff'); g.t(w,2,y-15,96,11.3,1,RED,h=24)
        if a==b: g.v(t,X[a]-60,y-13,120,21,'rounded=1;arcSize=30;',f='#fff3b0',k='#b99a3b',fs=11.2,b=1)
        else:
            s=1 if b>a else -1; g.v('',X[a]-4,y-9,8,14,'',f=SKY); g.v('',X[b]-4,y-9,8,14,'',f=SKY); g.e(p0=(X[a]+5*s,y),p1=(X[b]-5*s,y),st='dashed=1;' if s<0 else '',k=INK,w=1.5)
            tw=min(abs(X[b]-X[a])-16,_tw(t,11.4)*1.1+8); g.v(t,(X[a]+X[b])/2-tw/2,y-17,tw,14,'',f='#ffffff',fs=11.4)
    return g.out()
def gate(yes,no,h=None):
    """차단기. 하는 일과 하지 않는 일. yes,no=(이름,[글]) 글 3~5개"""
    m=max(len(yes[1]),len(no[1])); H=h or 38+m*26; g=G(H)
    g.v('',1,8,349,H-9,R.replace('14','4'),f='#f1f8ee',k=GR); g.v('',366,8,349,H-9,R.replace('14','4'),f='#fdf1ef',k=CO)
    g.v('',352,0,12,H,'',f='#5a6472')
    for i in range(15): g.v('',370+i*22.8,30,22.8,5,'',f=RED if i%2==0 else '#ffffff',k=RED)
    g.v('',4,30,340,5,'',f=GR)
    for (t,l),x,ic,c in ((yes,12,'shape=mxgraph.basic.tick;','#3f8f2f'),(no,378,'shape=mxgraph.basic.no_symbol;',RED)):
        g.t(t,x,9,320,13.4,1,c,'left',h=20)
        for i,q in enumerate(l): g.v('',x,42+i*26,12,12,ic,f=c); g.t(q,x+20,38+i*26,312,11.8,0,'#222222','left',h=20,ww=999)
    return g.out()
def ring(steps,mid='',h=172):
    """돌아오는 고리. 끝이 다시 처음으로 이어지는 일. steps=[(때,이름,설명)] 3~5"""
    n=len(steps); g=G(h); d=h-6; cx=358; f=1/n
    for i,(a,b,c) in enumerate(steps):
        s=(i*f+.008-f/2)%1; e=((i+1)*f-.008-f/2)%1; k=[BLUE,TEAL,ORG,NAVY,MID][i%5]; g.v('',cx-d/2,3,d,d,ARC+f'startAngle={s:.4f};endAngle={e:.4f};arcWidth=0.26;',f=k)
        m=2*math.pi*i*f; r=d*.435; g.t(str(i+1),cx+r*math.sin(m)-10,3+d/2-r*math.cos(m)-9,20,14,1,'#ffffff',h=18)
    g.t(mid,cx-d*.22,3+d/2-20,d*.44,12.8,1,NAVY,h=40)
    # 설명은 좌우에: 오른쪽 위에서 시계 방향
    Rr=(n+1)//2; pos=[(1,i) for i in range(Rr)]+[(0,i) for i in range(n-Rr-1,-1,-1)]; cnt={1:Rr,0:n-Rr}
    for (sd,i),(a,b,c),j in zip(pos,steps,range(n)):
        y=h/2+(i-(cnt[sd]-1)/2)*(h/max(2,cnt[1]))-26; x=470 if sd else 6; al='left' if sd else 'right'; k=[BLUE,TEAL,ORG,NAVY,MID][j%5]
        g.t(f'{j+1}. {b}',x,y,240,13.2,1,k,al); g.t(a,x,y+18,240,11.3,1,RED,al); g.t(c,x,y+34,240,11.5,0,'#444444',al)
    return g.out()
def state(nodes,links,h=138):
    """상태가 오르내리는 그림. nodes=[(이름,설명,색)] 왼쪽에서 오른쪽, links=[(출발,도착,글)] 뒤로 가는 화살표는 아래로 돈다"""
    n=len(nodes); g=G(h); st=716/n; w=st-34; I=[]
    for i,(a,b,c) in enumerate(nodes): I.append(g.v('',i*st+17,46,w,56,'rounded=1;arcSize=40;strokeWidth=2;',f='#ffffff' if c!=RED else '#fdeeec',k=c,main=1)); g.t(a,i*st+17,52,w,12.8,1,c); g.t(b,i*st+17,72,w,11,0,'#444444',h=24)
    k=0
    for a,b,t in links:
        xa,xb=a*st+st/2,b*st+st/2
        if b==a+1: g.e(I[a],I[b],'',k=INK); g.t(t,a*st+st/2,25,st,10.9,1,'#444444')
        elif b>a: g.e(p0=(xa,46),p1=(xb,46),pts=[(xa,8),(xb,8)],st='rounded=1;dashed=1;',k=RED); g.v(t,(xa+xb)/2-_tw(t,11)/2-6,0,_tw(t,11)+12,16,'',f='#ffffff',fs=11,b=1,fc=RED)
        else: y=124+k*22; k+=1; g.e(p0=(xa-10*k+10,102),p1=(xb+10*k-10,102),pts=[(xa-10*k+10,y),(xb+10*k-10,y)],st='rounded=1;',k=TEAL,w=2); g.v(t,(xa+xb)/2-_tw(t,11)/2-6,y-8,_tw(t,11)+12,16,'',f='#ffffff',fs=11,b=1,fc=TEAL)
    return g.out()
def journey(points,hi='',lo='',h=176):
    """마음 곡선. 한 사람이 겪는 오르내림. points=[(때,한 일,높이 0~4)] 5~8"""
    n=len(points); g=G(h); st=620/(n-1); X=[48+i*st for i in range(n)]; Y=[h-58-p[2]*(h-96)/4 for p in points]
    g.v('',0,0,716,(h-40)/2,'',f='#eef7ee'); g.v('',0,(h-40)/2,716,(h-40)/2,'',f='#fdf4f1'); g.t(hi,6,2,200,11,1,'#3f8f2f','left'); g.t(lo,6,(h-40)/2+2,200,11,1,RED,'left')
    P=[]
    for i,(x,y) in enumerate(zip(X,Y)): P+=[(x,y)]
    g.e(p0=P[0],p1=P[-1],pts=[q for i in range(n-1) for q in ([P[i]] if i else [])+[((X[i]*2+X[i+1])/3,Y[i]),((X[i]+X[i+1]*2)/3,Y[i+1])]],st='curved=1;endArrow=none;',k=MID,w=4)
    for (a,b,v),x,y in zip(points,X,Y):
        g.v('',x-11,y-11,22,22,E+'strokeWidth=2;',f=GR if v>=3 else YL if v==2 else CO,k='#ffffff'); w=st*1.02; x0=max(0,min(716-w,x-w/2)); g.t(b,x0,y-29 if v>=2 else y+13,w,11.3,1,'#222222',ww=w+20); g.v(a,x-st*.4,h-28,st*.8,22,'rounded=1;arcSize=40;',f=PALE,k='#9fb2c4',fs=11.5,b=1)
    return g.out()
def split(src,outs,h=None):
    """굵기로 나누는 물길. 한 금액·인원이 어디로 가는지. src=(이름,값 글), outs=[(이름,값,값 글,설명)] 굵기는 값에 비례"""
    n=len(outs); s=sum(o[1] for o in outs); H=h or max(130,n*48+34); g=G(H); k=86/s; y0=(H-86)/2; sl=[max(42,o[1]*k+4) for o in outs]; gap=(H-4-sum(sl))/n; y=2+gap/2
    q=y0
    for i,(a,v,t,d) in enumerate(outs):
        w=v*k; c=[MID,TEAL,ORG,GRAY,CO][i%5]; m=sl[i]; cy=y+m/2; g.e(p0=(150,q+w/2),p1=(392,cy),pts=[(235,q+w/2),(305,cy)],st='curved=1;endArrow=none;opacity=70;',k=c,w=max(3,w)); q+=w
        g.v('',392,cy-15,6,30,'',f=c); g.t(a,406,cy-19,150,12.8,1,'#222222','left'); g.t(t,556,cy-19,156,13.2,1,c,'right'); g.t(d,406,cy-1,306,11.4,0,'#555555','left'); y+=m+gap
    g.v(src[0]+'\n'+src[1],0,min(y0,H/2-32),150,max(64,s*k),R,f=NAVY,fs=13.4,b=1,main=1)
    return g.out()
def pyramid(rows,h=None):
    """피라미드. 맨 아래가 끝까지 지킬 것. rows=[(이름,설명,꼬리표)] 위에서 아래로 3~5"""
    n=len(rows); H=h or n*38+4; g=G(H); W=300; C=['#c9d6e0',SKY,MID,NAVY,NAVY][:n-1]+[NAVY]
    for i,(a,b,t) in enumerate(rows):
        y=2+i*38; w0=60+(W-60)*i/n; w1=60+(W-60)*(i+1)/n; g.v(a,W/2-w1/2+4,y,w1,35,f'shape=trapezoid;perimeter=trapezoidPerimeter;fixedSize=1;size={(w1-w0)/2:.1f};',f=C[i],fs=12.8,b=1,main=1)
        g.e(p0=(W/2+w1/2+6,y+18),p1=(330,y+18),st='endArrow=none;dashed=1;',k='#9fb2c4',w=1.2); g.t(b,338,y,260,12.3,0,'#333333','left',h=35); g.v(t,612,y+6,102,23,'rounded=1;arcSize=50;',f=RED if i==n-1 else PALE,fs=11.8,b=1,fc='#ffffff' if i==n-1 else INK)
    return g.out()
def quad(xn,yn,cells,h=170):
    """네 칸 판. 두 기준으로 갈라 할 일을 정함. xn,yn=(낮음,높음) 글, cells=[왼위,오위,왼아래,오아래]=(이름,설명)"""
    g=G(h); C=['#eef4f9','#dff0d8','#f3f4f6','#fde3dd']; K=[MID,'#3f8f2f',GRAY,RED]; w=300; hh=(h-26)/2
    for i,(a,b) in enumerate(cells): x=106+(i%2)*(w+4); y=2+(i//2)*(hh+4); g.v('',x,y,w,hh,R.replace('14','8'),f=C[i],main=1); g.t(a,x+8,y+hh/2-22,w-16,14,1,K[i]); g.t(b,x+8,y+hh/2,w-16,11.6,0,'#444444')
    g.e(p0=(98,h-18),p1=(98,2),k=INK,w=2); g.e(p0=(98,h-18),p1=(714,h-18),k=INK,w=2)
    g.t(yn[1],0,hh/2-8,92,12,1); g.t(yn[0],0,hh*1.5-4,92,12,1); g.t(xn[0],106,h-16,w,12,1); g.t(xn[1],410,h-16,w,12,1); return g.out()
def signal(head,rows,h=None):
    """신호등 표. 기준마다 초록·노랑·빨강. head=[초록,노랑,빨강 이름], rows=[(항목,초록,노랑,빨강)]"""
    n=len(rows); H=h or 30+n*31; g=G(H); C=[('#e9f5e3','#5aa83a'),('#fff8dc','#e0b000'),('#fdeeec','#d9534f')]
    for j,t in enumerate(head): x=136+j*194; g.v('',x,0,190,H,'rounded=1;arcSize=4;',f=C[j][0]); g.v('',x+10,6,17,17,E,f=C[j][1]); g.t(t,x+32,4,150,12.8,1,'#222222','left',h=21)
    for i,r in enumerate(rows):
        y=30+i*31; g.t(r[0],0,y,128,12.3,1,'#222222','right',h=29); g.e(p0=(0,y),p1=(716,y),st='endArrow=none;',k='#ffffff' if 0 else '#cfd8e0',w=1)
        for j in range(3): g.t(r[j+1],136+j*194+6,y,178,11.7,0,'#222222',h=29)
    return g.out()
def dots(cn,rn,v,words=None,low='',h=None):
    """점의 크기. 언제 무엇이 몰리는지. cn 칸 이름, rn 줄 이름, v 0~3, words 짧은 글(선택)"""
    H=h or 24+len(rn)*(40 if words else 31); rh=(H-24)/len(rn); w=(716-112)/len(cn); g=G(H)
    for j,c in enumerate(cn): g.t(c,112+w*j,2,w,11.5,1)
    for i,r in enumerate(rn):
        y=24+rh*i; g.v('',112,y+1,604,rh-2,'',f='#f6f8fa' if i%2==0 else '#ffffff'); g.t(r,0,y,104,12,1,'#222222','right',h=rh)
        for j in range(len(cn)):
            k=v[i][j]; d=[5,11,17,23][k]; yy=y+(rh/2 if not words else 14); g.v('',112+w*(j+.5)-d/2,yy-d/2,d,d,E,f=['#c9d6e0',SKY,MID,NAVY][k])
            if words and words[i][j]: g.t(words[i][j],112+w*j,y+rh-14,w,10.4,0,'#444444',h=12,ww=999)
    return g.out()
for _n in __all__: globals()[_n]=counted(globals()[_n])
def find():
    """draw.io 편집기 자리를 찾는다. 없으면 한 번만 받는다(스크립트 실행 없이)"""
    for d in (os.environ.get('DRAWIO_DIR'),str(Path.home()/'.cache'/'proposal-drawio'/VER/'node_modules/@next-ai-drawio/mcp-server/dist/drawio')):
        if d and (Path(d)/'index.html').exists(): return d
    q=Path.home()/'.cache'/'proposal-drawio'/VER; q.mkdir(parents=True,exist_ok=True); (q/'package.json').write_text('{"private":true}')
    subprocess.run(['npm','i','--ignore-scripts','--no-audit','--no-fund','--silent',f'@next-ai-drawio/mcp-server@{VER}'],cwd=q,check=True,timeout=300); return find()
KEEP='3f8f2f 5aa83a 7cc242 e9f5e3 dff0d8 eef7ee f1f8ee fff8dc e0b000 fdeeec d9534f'.split() # 초록·노랑·빨강처럼 뜻이 있는 색. 테마를 입혀도 그대로 둔다
NAT=set() # 입체 도식(iso.py)이 쓰는 자연의 색. 역시 테마를 입혀도 그대로 둔다
def clean(t,k,h):
    """draw.io SVG 를 본문에 넣을 모양으로 다듬는다"""
    t=t[t.index('<svg'):]; t=re.sub(r'<style.*?</style>|<switch>.*?</switch>|<!--.*?-->','',t,flags=re.S); t=re.sub(r'\sstyle="[^"]*light-dark[^"]*"',lambda m:'',t); t=re.sub(r'light-dark\((#[0-9a-fA-F]{3,8}|rgb\([^)]*\)),[^()]*(?:\([^)]*\))?[^()]*\)',r'\1',t)
    t=re.sub(r'rgb\((\d+),\s*(\d+),\s*(\d+)\)',lambda m:'#%02x%02x%02x'%tuple(map(int,m.groups())),t); t=re.sub(r'\bid="([^"]+)"',rf'id="{k}-\1"',t); t=re.sub(r'url\((?:&quot;)?#([^)&]+)(?:&quot;)?\)',rf'url(#{k}-\1)',t)
    t=re.sub(r'font-family="[^"]*"','',t); m=re.search(rf'<rect x="([-\d.]+)" y="([-\d.]+)" width="716" height="{h}"',t); ox,oy=(m[1],m[2]) if m else (0,0)
    t=re.sub('#('+'|'.join([*KEEP,*NAT])+r')\b',lambda m:'rgb(%d,%d,%d)'%tuple(int(m[1][i:i+2],16) for i in (0,2,4)),t)
    return re.sub(r'<svg[^>]*>',f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{ox} {oy} 716 {h:.0f}" style="width:100%;display:block;margin:3px 0 5px">',t,count=1)
def fill(html,cache):
    """자리표를 그림으로 바꾼다"""
    ks=list(dict.fromkeys(re.findall(r'<!--DIO:(\w+)-->',html)))
    if not ks: return html
    cache=Path(cache); cache.mkdir(parents=True,exist_ok=True); miss=[k for k in ks if not (cache/f'{k}.svg').exists()]
    for p in cache.glob('*'):
        if p.stem not in ks: p.unlink()
    for k in miss: (cache/f'{k}.drawio').write_text(REG[k][0])
    if miss:
        r=subprocess.run(['node',str(Path(__file__).with_name('dio.cjs')),find(),str(cache)],capture_output=True,text=True,timeout=170)
        if r.returncode: raise SystemExit('draw.io 도식을 그리지 못했습니다: '+r.stderr[-300:])
    print(f'draw.io 도식 {len(ks)}개 (새로 그림 {len(miss)}개)')
    return re.sub(r'<!--DIO:(\w+)-->',lambda m:clean((cache/f'{m[1]}.svg').read_text(),'d'+m[1][:8],REG[m[1]][1]),html)
# 관계마다 고를 수 있는 그림. 제안서마다 시작 자리를 달리해 같은 조합이 되풀이되지 않게 한다
REL={'순서(짧은 작업)':['belt','ribbon','chev'],'순서(몇 달)':['road','metro','timeline','serpent'],'주고받는 일':['seq','bpmn','swim'],'갈림길·판단':['decide','mind','tree'],'둘을 견줌':['venn','gate','pairs'],'묶음 나누기':['board','cards4','quad'],'층·우선순위':['layers','pyramid','stairs'],'시간 나누기':['clock','ratio'],'돈·인원 나누기':['split','donut','bars'],'되풀이':['ring','loop4','state'],'사람의 경험':['journey','bubbles','persona'],'기준 판정':['signal','riskmap','heat'],'몰리는 때':['dots','heat','cols']}
def plan(name):
    """사업 이름으로 그림풍과 관계별 순서를 정한다. draw.io 그림을 돌려 가며 먼저 놓고, 예전 그림은 뒤에 둔다"""
    s=int(hashlib.sha1(name.encode()).hexdigest(),16); L=['flat','soft','line','sketch']; o={}
    for i,(r,v) in enumerate(REL.items()):
        n=[x for x in v if x in __all__]; k=(s>>(i*3))%len(n); o[r]=n[k:]+n[:k]+[x for x in v if x not in n]
    return L[s%4],o
if __name__=='__main__':
    lk,p=plan(' '.join(sys.argv[1:]) or '제안서'); print('풍:',lk,'(book.json 의 "dio_look")')
    for r,v in p.items(): print(f'{r}: '+' → '.join(v))
