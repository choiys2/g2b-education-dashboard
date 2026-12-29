"""표준 도식 부품. 관계를 먼저 정하고 고른다(playbook §26 표). 폭 716, 값만 넘기면 된다."""
from datetime import date,timedelta
NAVY,BLUE,MID,SKY,TEAL,RED,GRAY,ORG='#17305a','#0a83c2','#3b7cb8','#8cb8dc','#12665c','#c00000','#5a6472','#d8862a'
USED={}
def counted(f):
    """몇 번 썼는지 센다. make 가 한 권에서 많이 되풀이된 도식을 알려 준다"""
    import functools
    @functools.wraps(f)
    def g(*a,**k): USED[f.__name__]=USED.get(f.__name__,0)+1; return f(*a,**k)
    return g
def T(x,y,t,s=12.5,b=0,c='#222',a='middle'): return f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{a}" font-size="{s:.3f}" {"font-weight=\"700\"" if b else ""} fill="{c}">{t}</text>'
def wid(t,s): return s*sum(.93 if ord(c)>=0x1100 else .62 if c.isupper() or c.isdigit() or c=='%' else .42 for c in str(t))
def TF(x,y,t,s,b=0,c='#222',a='middle',w=100,lo=9):
    """칸보다 길면 줄여 쓴다"""
    k=wid(t,s); return T(x,y,t,s if k<=w else max(lo,int(s*w/k*10)/10),b,c,a)
def wrap(t,s,w):
    """칸보다 길면 띄어쓰기에서 줄을 바꾼다"""
    t=str(t or '')
    if not t or wid(t,s)<=w: return [t] if t else []
    ok=[i for i in range(1,len(t)) if wid(t[:i],s)<=w] or [1]; sp=[i for i in ok if t[i]==' ']; k=(sp or ok)[-1]; return [t[:k].strip()]+wrap(t[k:].strip(),s,w)
def svg(h,b,bg=''): return f'<svg viewBox="0 0 716 {h:.0f}" style="width:100%;display:block;{"background:"+bg if bg else ""}">{b}</svg>'
def funnel(rows):
    """걸러짐. rows=[(단계 이름, 큰 숫자, 설명)] 3~5개"""
    n=len(rows); W=[430-(280/n)*i for i in range(n+1)]; C=['#bcd4ec','#7fb3d6',MID,'#1c3f74',NAVY][-n:] if n<5 else ['#bcd4ec','#7fb3d6',MID,'#1c3f74',NAVY]; o=''
    for i,(t,m,d) in enumerate(rows):
        y=i*53; a,b=W[i],W[i+1]; o+=f'<path d="M{226-a/2:.0f} {y+2}H{226+a/2:.0f}L{226+b/2:.0f} {y+50}H{226-b/2:.0f}z" fill="{C[i]}"/>'+TF(226,y+32,t,13.5,1,'#1c2f4a' if C[i] in('#bcd4ec','#7fb3d6') else '#fff',w=(a+b)/2-14)+f'<path d="M{226+(a+b)/4+6:.0f} {y+27}H470" stroke="#aaa" stroke-dasharray="3 3"/>'+TF(478,y+24,m,17,1,'#1c3f74','start',234)+(''.join(T(478,y+38+j*12,q,10,0,'#555','start') for j,q in enumerate(wrap(d,10,234)[:2])) if wid(d,10)>234 else TF(478,y+42,d,12,0,'#555','start',234,10))
    return svg(n*53+2,o)
def donut(parts,mid=''):
    """전체 중 비중. parts=[(값)] 합 자유. 210 폭 그림"""
    import math; s=sum(parts); C=[NAVY,MID,SKY,'#c7d3de','#e3e9ef']; L=2*math.pi*68; o='';t='';u=0
    for i,v in enumerate(parts):
        f=v/s; o+=f'<circle r="68" stroke="{C[i]}" stroke-dasharray="{L*f-.5:.1f} {L*(1-f)+.5:.1f}" stroke-dashoffset="{-L*u:.1f}"/>'; g=2*math.pi*(u+f/2)-math.pi/2; t+=T(105+68*math.cos(g),105+68*math.sin(g),v,15,1,'#fff' if i<2 else '#222'); u+=f
    return f'<svg viewBox="0 0 210 200" style="width:210px;display:block"><g transform="translate(105 100) rotate(-90)" fill="none" stroke-width="42">{o}</g>{t}{T(105,105,mid,14,1,"#1c3f74")}</svg>'
def dumbbell(rows,lo,hi,names,fmt='{:.2f}',step=None):
    """두 시점·두 집단 비교. rows=[(항목,a,b)]. 축을 0에서 시작하지 않아도 되는 유일한 비교 그림(막대 금지)"""
    X=lambda v:180+(v-lo)/(hi-lo)*470; o=''; step=step or (hi-lo)/4; v=lo; H=len(rows)*36+52
    while v<=hi+1e-9: o+=f'<path d="M{X(v):.0f} 26V{H-24}" stroke="#d9dee3"/>'+T(X(v),H-8,fmt.format(v),10.5,0,'#777'); v+=step
    for i,(n,a,b) in enumerate(rows):
        y=46+i*36; o+=T(160,y+4,n,13,1,a='end')+f'<path d="M{X(a):.0f} {y}H{X(b):.0f}" stroke="{SKY}" stroke-width="6"/><circle cx="{X(a):.0f}" cy="{y}" r="8" fill="#9aa1a8"/><circle cx="{X(b):.0f}" cy="{y}" r="8" fill="{BLUE}"/>'+T(X(a)+(-14 if a<=b else 14),y+4,fmt.format(a),11.5,0,'#777','end' if a<=b else 'start')+T(X(b)+(14 if a<=b else -14),y+4,fmt.format(b),11.5,1,BLUE,'start' if a<=b else 'end')
    return svg(H,o+f'<circle cx="560" cy="10" r="6" fill="#9aa1a8"/>{T(571,14,names[0],11.5,a="start")}<circle cx="630" cy="10" r="6" fill="{BLUE}"/>{T(641,14,names[1],11.5,a="start")}')
def stairs(steps):
    """점점 깊어지는 단계. steps=[(이름,재는 방법,목표)] 3~5개"""
    n=len(steps); w=688/n; C=['#cfe0ef',SKY,MID,NAVY,NAVY] if n<5 else ['#cfe0ef',SKY,'#5d9bd5',MID,NAVY]; h=n*42+44; o=''
    for i,(a,b,g) in enumerate(steps): t=h-44-i*42; o+=f'<path d="M{14+i*w:.0f} {t}h{w-6:.0f}v{h-t}h-{w-6:.0f}z" fill="{C[i]}"/>'+TF(14+i*w+w/2-3,t+24,a,15.5,1,'#1c2f4a' if i<2 else '#fff',w=w-14)+TF(14+i*w+w/2-3,t-10,b,12,0,'#333',w=w-8)+TF(14+i*w+w/2-3,t-27,g,13.5,1,RED,w=w-8)
    return svg(h,o)
def serpent(steps,legend=()):
    """6~12단계의 순서(꺾어 내려가는 길). steps=[(이름,시기,묶음번호 0~2)]"""
    n=len(steps); R=(n+3)//4; o=''; C=[BLUE,'#1c3f74',TEAL]; X=[34,206,378,550]
    d='M34 42'
    for r in range(R):
        y=42+r*70; last=n-r*4; k=min(4,last); right=r%2==0
        end=(X[k-1]+118 if right else X[4-k]+20)
        d+=f'H{end if r==R-1 else (670 if right else 40)}'
        if r<R-1: d+=f'Q{700 if right else 10} {y} {700 if right else 10} {y+35}T{670 if right else 40} {y+70}'
    o+=f'<path d="{d}" fill="none" stroke="#b7c6d4" stroke-width="16"/>'
    for i,(a,b,g) in enumerate(steps):
        r=i//4; c=i%4 if r%2==0 else 3-i%4; x,y=X[c],42+r*70; o+=f'<circle cx="{x}" cy="{y}" r="17" fill="{C[g]}"/>'+T(x,y+5,i+1,14,1,'#fff')+f'<rect x="{x+20}" y="{y-20}" width="106" height="40" rx="5" fill="#fff" stroke="{C[g]}"/>'+(''.join(T(x+73,y-(9 if len(wrap(a,9.6,101))>1 else 4)+j*11.5,q,9.6,1) for j,q in enumerate(wrap(a,9.6,101)[:2]))+TF(x+73,y+15,b,9.6,0,'#666',w=100,lo=8.5) if wid(a,10.5)>100 else TF(x+73,y-3,a,12.5,1,w=100)+TF(x+73,y+13,b,10.8,0,'#666',w=100,lo=8.5))
    H=42+(R-1)*70+34; o+=''.join(f'<rect x="{430+i*92}" y="{H}" width="11" height="11" fill="{C[i]}"/>'+T(446+i*92,H+10,t,12,a='start') for i,t in enumerate(legend))
    return svg(H+(20 if legend else 0),o,'#f6f8fa')
def swim(lanes,nodes,links):
    """사람마다 맡은 일이 오가는 과정. lanes=[(이름,색)], nodes={키:(줄,열,글,강조)}, links=[(키,키)]. 열은 0~4"""
    H=len(lanes)*64+4; X=[104,228,352,476,600]; w=108; o=''
    for i,(t,c) in enumerate(lanes): o+=f'<rect x="0" y="{2+i*64}" width="94" height="62" fill="{c}"/>'+T(47,38+i*64,t,12.5,1,'#fff')+f'<rect x="94" y="{2+i*64}" width="621" height="62" fill="{"#f6f8fa" if i%2 else "#fff"}" stroke="#d3dae1"/>'
    P={k:(X[c],14+r*64,r,c) for k,(r,c,_,_) in nodes.items()}
    for a,b in links:
        x,y,r,c=P[a]; X2,Y2,r2,c2=P[b]
        if r==r2: d,h=f'M{x+w} {y+19}H{X2-6}',f'M{X2-7} {y+15}v8l7-4z'
        elif c==c2: up=r2<r; d=f'M{x+w/2} {y if up else y+38}V{Y2+45 if up else Y2-7}'; h=f'M{x+w/2-4} {Y2+45 if up else Y2-7}h8l-4 {-7 if up else 7}z'
        else: up=r2<r; d=f'M{x+w} {y+19}H{X2+w/2}V{Y2+45 if up else Y2-7}'; h=f'M{X2+w/2-4} {Y2+45 if up else Y2-7}h8l-4 {-7 if up else 7}z'
        o+=f'<path d="{d}" fill="none" stroke="#66727f" stroke-width="1.500"/><path d="{h}" fill="#66727f"/>'
    for k,(r,c,t,f) in nodes.items(): x,y,_,_=P[k]; q=lanes[r][1]; o+=f'<rect x="{x}" y="{y}" width="{w}" height="38" rx="3" fill="{q if f else "#fff"}" stroke="{q}" stroke-width="1.500"/>'+TF(x+w/2,y+24,t,12.3,1,'#fff' if f else '#222',w=w-8,lo=8.5)
    return svg(H,o)
def gantt(start,end,tasks,shade=(),due=None):
    """일정. tasks=[(이름,[(시작,끝)] 또는 [날짜],색,기한 글)] 날짜는 date. shade=[(시작,끝,이름)]"""
    D=(end-start).days; X=lambda d:182+(d-start).days/D*526; n=len(tasks); H=36+n*30.5; o='<rect width="716" height="34" fill="#11213d"/>'
    m=date(start.year,start.month,1)
    while m<end:
        nx=date(m.year+(m.month==12),m.month%12+1,1); a,b=X(max(m,start)),X(min(nx,end)); o+=(T((a+b)/2,22,f'{m.month}월',12,1,'#fff') if b-a>24 else '')+f'<path d="M{a:.0f} 0V{H:.0f}" stroke="#c3ccd5"/>'; m=nx
    for a,b,t in shade: o+=f'<rect x="{X(a):.0f}" y="34" width="{X(b)-X(a):.0f}" height="{H-34:.0f}" fill="#f7e3e1"/>'+T((X(a)+X(b))/2,H+13,t,11,0,'#c0504d')
    for i,(n_,ds,c,t) in enumerate(tasks):
        y=50+i*30.5; o+=f'<rect y="{y-15}" width="176" height="29" fill="#ececec"/>'+TF(8,y+4,n_,12.3,1,a='start',w=164)+f'<path d="M0 {y+15.5}H716" stroke="#d9dee3"/>'
        for d in ds:
            if isinstance(d,date): o+=f'<path d="M{X(d):.0f} {y-9}l9 9-9 9-9-9z" fill="{c}"/>'; x=X(d)
            else: o+=f'<rect x="{X(d[0]):.0f}" y="{y-7}" width="{max(6,X(d[1])-X(d[0])):.0f}" height="14" rx="7" fill="{c}"/>'; x=X(d[1])
        if t: o+=f'<path d="M{x:.0f} {y-9}l9 9-9 9-9-9z" fill="{RED}"/>'+T(x+14,y+4,t,11.3,0,RED,'start')
    if due: o+=f'<path d="M{X(due[0]):.0f} 34V{H:.0f}" stroke="{RED}" stroke-width="1.500" stroke-dasharray="4 3"/>'+T(712,H+13,due[1],11,0,RED,'end')
    return svg(H+18,o)
def timeline(items):
    """몇 번의 보고·산출물. items=[(이름,[두 줄],때)] 3~6개. 위아래로 번갈아 놓는다"""
    n=len(items); st=600/(n-1); w=min(150,st*1.8); Ls=[[z for q in l for z in wrap(q,11,w-12)] for _,l,_ in items]
    U,B=(max([62]+[28+len(l)*15 for l in Ls[k::2]]) for k in (0,1)); M=U+42; o=f'<path d="M24 {M}H692" stroke="#9fb2c4" stroke-width="6"/>'
    for i,((a,_,d),l) in enumerate(zip(items,Ls)):
        x=58+i*st; u=i%2==0; c=NAVY if u else MID; h=32+max(2,len(l))*15; y=8+U-h if u else M+34; cx=max(2,min(714-w,x-w/2))+w/2
        o+=f'<path d="M{x:.0f} {M-10 if u else M+10}V{y+h if u else y}" stroke="{c}"/><circle cx="{x:.0f}" cy="{M}" r="10" fill="#fff" stroke="{c}" stroke-width="5"/><rect x="{cx-w/2:.0f}" y="{y}" width="{w:.0f}" height="{h}" fill="#fff" stroke="{c}" stroke-width="1.500"/>'
        o+=TF(cx,y+20,a,13,1,c,w=w-10)+''.join(T(cx,y+37+j*15,q,11) for j,q in enumerate(l))+T(x,M+24 if u else M-18,d,11.5,1,RED)
    return svg(M+42+B,o)
def loop4(items,labels):
    """되돌아오는 개선. items=[(이름,설명)]*4 시계 방향, labels=사이 시간 4개"""
    P=[(124,50),(592,50),(592,142),(124,142)]; C=[BLUE,MID,'#1c3f74',TEAL]
    o='<path d="M212 50H488M592 84V93M504 142H228M124 108V99" fill="none" stroke="#9fb2c4" stroke-width="13"/><path d="M482 36l21 14-21 14zM578 91h28l-14 16zM234 128l-21 14 21 14zM110 101h28l-14-16z" fill="#9fb2c4"/>'
    for (x,y),(a,b),c in zip(P,items,C): o+=f'<rect x="{x-88}" y="{y-34}" width="176" height="68" rx="8" fill="{c}"/>'+TF(x,y-6,a,14.5,1,'#fff',w=164)+TF(x,y+15,b,11.5,0,'#fff',w=166)
    return svg(182,o+T(358,38,labels[0],12,1)+TF(612,101,labels[1],11,1,a='start',w=102)+T(358,130,labels[2],12,1)+TF(104,101,labels[3],11,1,a='end',w=102))
def riskmap(items):
    """위험의 가능성×영향. items=[(이름,가능성1~4,영향1~4)] 최대 8"""
    st=min(33,196/max(1,len(items)))
    F=['#e8f1e6','#e8f1e6','#fdf3d3','#fbe2c8','#f3c4bd','#eaa79d']; o=''.join(f'<rect x="{56+i*78}" y="{154-j*48}" width="76" height="46" fill="{F[min(5,i+j)]}"/>' for i in range(4) for j in range(4)); seen={}
    o+=T(212,220,'일어날 가능성 →',12,1)+'<g transform="rotate(-90 22 108)">'+T(22,108,'일정에 주는 영향 →',12,1)+'</g>'
    for i,(t,p,q) in enumerate(items):
        k=seen.get((p,q),0); seen[(p,q)]=k+1; c='#c0504d' if p+q>=6 else ORG if p+q>=4 else '#5f8f55'; x=56+(p-1)*78+(38 if not k else 60)-(14 if k==0 and [(b,c_) for _,b,c_ in items].count((p,q))>1 else 0); y=177-(q-1)*48
        o+=f'<circle cx="{x}" cy="{y}" r="14" fill="{c}" stroke="#fff" stroke-width="2"/>'+T(x,y+5,i+1,13.5,1,'#fff')+f'<circle cx="406" cy="{24+i*st:.0f}" r="{min(12,st/2-.5):.1f}" fill="{c}"/>'+T(406,round(28.5+i*st),i+1,12.5,1,'#fff')+T(428,round(28.5+i*st),t,13,a='start')
    return svg(226,o)
def _tw(t,fs): return sum(1 if ord(c)>255 else .58 if c!=' ' else .3 for c in t)*fs*.93
def ratio(parts,unit='분'):
    """시간·분량 나누기. parts=[(이름,값)]"""
    s=sum(v for _,v in parts); C=['#5d9bd5',MID,'#1c3f74',TEAL,GRAY,BLUE]; x=3; o=''
    low=False
    for i,(t,v) in enumerate(parts):
        w=v/s*710; ok=_tw(t,13)<w-8; low|=not ok
        o+=f'<rect x="{x:.0f}" y="8" width="{w-3:.0f}" height="40" fill="{C[i%6]}"/>'
        # 칸이 좁으면 이름을 칸 아래로 내린다
        o+=T(x+w/2-1,33,t,13,1,'#fff')+T(x+w/2-1,66,f'{v:,}{unit}',12) if ok else T(x+w/2-1,33,f'{v:,}',13,1,'#fff')+T(min(x+w/2-1,714-_tw(t,11)/2),66 if i%2 else 82,t,11,1)
        x+=w
    return svg(90 if low else 74,o)
def bars(rows,unit='',mx=None):
    """크기 비교. rows=[(이름,값,표시 글)]. 축은 0에서 시작"""
    mx=mx or max(v for _,v,_ in rows); o=''
    for i,(n,v,t) in enumerate(rows): y=12+i*27; w=v/mx*430; o+=T(180,y+13,n,12.3,1,a='end')+f'<rect x="190" y="{y}" width="{w:.0f}" height="18" fill="{NAVY if v==mx else MID}"/>'+T(196+w,y+13,t or f'{v}{unit}',11.5,a='start')
    return svg(len(rows)*27+18,o,'#f6f8fa')
def orgchart(client,lead,left,right,teams):
    """추진 조직. lead/left/right=(이름,[두 줄]), teams=[(이름,[두 줄],아래 글)]*3"""
    def bx(x,y,w,t,l,c): return f'<rect x="{x}" y="{y}" width="{w}" height="80" fill="#fff" stroke="{c}" stroke-width="1.500"/><rect x="{x}" y="{y}" width="{w}" height="28" fill="{c}"/>'+T(x+w/2,y+19,t,13.5,1,'#fff')+''.join(T(x+w/2,y+47+i*18,q,11.8,0,'#333') for i,q in enumerate(l))
    o='<g fill="none" stroke="#8d98a3" stroke-width="1.600"><path d="M358 40V72M358 152V196M118 196H598M118 196V212M358 196V212M598 196V212M462 110H524"/><path d="M192 110H254M118 292V318M358 292V318M598 292V318" stroke-dasharray="4 3"/></g><rect x="208" y="4" width="300" height="36" rx="18" fill="#12665c"/>'+T(358,27,client,14.5,1,'#fff')+T(368,60,'승인·점검 / 보고',11,0,RED,'start')
    o+=bx(254,72,208,*lead,NAVY)+bx(4,72,188,*left,GRAY)+bx(524,72,188,*right,'#8a5a2b')
    for x,(t,l,b) in zip((4,244,484),teams): o+=bx(x,212,228,t,l,BLUE)+f'<rect x="{x}" y="318" width="228" height="32" fill="#eaf1f7" stroke="#9fb4c8"/>'+T(x+114,339,b,12.2,1)
    return svg(356,o)
def room(groups=5,seats=4,labels=('기록 벽','화면','모둠','출력 자리','강사 자리')):
    """분반실 입체 배치(등각)."""
    I=lambda x,y,z=0:(358+(x-y)*.92,34+(x+y)*.46-z); Q=lambda *p:' '.join(f'{a:.1f},{b:.1f}' for a,b in p)
    def B(x,y,w,d,h,t,l,r): return f'<polygon points="{Q(I(x,y,h),I(x+w,y,h),I(x+w,y+d,h),I(x,y+d,h))}" fill="{t}" stroke="#5c6b7a" stroke-width=".6"/><polygon points="{Q(I(x,y+d,h),I(x+w,y+d,h),I(x+w,y+d),I(x,y+d))}" fill="{l}"/><polygon points="{Q(I(x+w,y,h),I(x+w,y+d,h),I(x+w,y+d),I(x+w,y))}" fill="{r}"/>'
    o=f'<polygon points="{Q(I(0,0),I(380,0),I(380,330),I(0,330))}" fill="#eef2f5" stroke="#9aa5b1"/>'+B(0,0,380,7,46,'#d9e2ea','#e6edf3','#c4d0da')+B(0,7,7,323,46,'#d9e2ea','#d2dce5','#e3eaf0')
    it=[(30,14,120,5,38,'#fff','#f2b632','#d8982a'),(215,14,120,5,44,'#dff1fb',MID,'#2a5f92'),(10,278,52,34,22,'#cfe6f6','#a9c9df','#93b8d1'),(340,262,30,44,20,'#f6e0c2','#dcbf95','#c9a97c')]
    for gx,gy in [(50,70),(170,70),(290,70),(110,200),(230,200)][:groups]:
        it.append((gx,gy,52,40,22,'#fff','#c9d2da','#b3bec8'))
        for dx,dy in [(4,-17),(32,-17),(4,46),(32,46)][:seats]: it.append((gx+dx,gy+dy,14,11,15,'#8fb0c8','#6f93ad','#5f839d'))
    o+=''.join(B(*b) for b in sorted(it,key=lambda b:b[0]+b[1]))
    for x,y,t,ox,oy,a in [(90,16,labels[0],250,24,'end'),(275,16,labels[1],590,60,'start'),(320,90,labels[2],610,318,'start'),(36,296,labels[3],40,300,'start'),(355,284,labels[4],470,372,'start')]:
        p=I(x,y,25); o+=f'<path d="M{p[0]:.0f} {p[1]:.0f}L{ox} {oy}" stroke="{RED}"/><circle cx="{p[0]:.0f}" cy="{p[1]:.0f}" r="3" fill="{RED}"/>'+T(ox+(5 if a=='start' else -5),oy+4,t,12.5,1,a=a)
    return f'<svg viewBox="0 -22 716 414" style="width:100%;display:block">{o}</svg>'
def timetable(days,times,blocks,h=30):
    """여러 날의 시간표. days=[(날,글)], times=[시각], blocks=[(날 0~,줄 0~,줄 수,[글],색)]"""
    n=len(days); w=(716-86)/n; o=f'<rect width="716" height="40" fill="{NAVY}"/>'+T(43,25,'시간',12,1,'#fff')
    for i,(a,b) in enumerate(days): o+=T(86+w*(i+.5),18,a,13.5,1,'#fff')+T(86+w*(i+.5),33,b,10.8,0,'#d5e2f0')
    for i,t in enumerate(times): o+=f'<rect y="{40+i*h}" width="84" height="{h-1}" fill="#ececec"/>'+T(42,40+i*h+h/2+4,t,11.2)+f'<path d="M86 {40+i*h+h}H716" stroke="#e1e6ea"/>'
    for d,r,k,l,c in blocks:
        x=86+w*d; y=40+r*h; L=c in('#eef2f5','#dfe5ea','#cfe0ef','#ffffff'); o+=f'<rect x="{x+1.5:.1f}" y="{y+1}" width="{w-3:.1f}" height="{k*h-2}" fill="{c}"/>'
        for j,q in enumerate(l): o+=T(x+w/2,y+k*h/2+4+(j-(len(l)-1)/2)*16,q,12.4 if j==0 else 11,1 if j==0 else 0,'#24384f' if L else '#fff')
    return svg(40+len(times)*h+2,o)
def calendar(start,weeks,marks,holidays=(),h=62):
    """달력에 겹침 보이기. start=첫 월요일, marks=[(시작,끝,글,색,줄 0~2)], holidays={날짜:이름}"""
    w=716/7; hd=dict(holidays); o=f'<rect width="716" height="24" fill="{NAVY}"/>'+''.join(T(w*(i+.5),17,'월화수목금토일'[i],12,1,'#fff') for i in range(7))
    for k in range(weeks*7):
        d=start+timedelta(k); x,y=k%7*w,24+k//7*h; rest=k%7>4 or d in hd
        o+=f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="{h}" fill="{"#f3f4f6" if rest else "#fff"}" stroke="#d3dae1"/>'+T(x+7,y+15,f'{d.month}/{d.day}' if d.day==1 or k==0 else d.day,11.5,1,RED if d in hd or k%7==6 else '#444','start')+(T(x+w-6,y+15,hd[d],10.3,0,RED,'end') if d in hd else '')
    for a,b,t,c,ln in marks:
        k=(a-start).days; e=(b-start).days; first=1
        while k<=e:
            z=min(e,k//7*7+6); x=k%7*w+3; W=(z-k+1)*w-6; y=24+k//7*h+20+ln*20; o+=f'<rect x="{x:.1f}" y="{y}" width="{W:.1f}" height="18" rx="3" fill="{c}"/>'+('' if not first and z-k<=1 else TF(x+W/2,y+13,t,11,1,'#fff',w=W-4) if wid(t,9)<=W-4 else T(x+W+4,y+13,t,10,1,'#24384f','start') if x+W+4+wid(t,10)<714 else T(x-4,y+13,t,10,1,'#24384f','end')); first=0; k=z+1
    return svg(24+weeks*h+1,o)
def dayline(rows,lo,hi):
    """하루 동선. rows=[(줄 이름,[(시작 시,끝 시,글,색)])] 시는 소수(9.5=9시 30분)"""
    X=lambda v:100+(v-lo)/(hi-lo)*598; o=''; H=26+len(rows)*42
    for v in range(int(lo),int(hi)+1): o+=f'<path d="M{X(v):.0f} 20V{H}" stroke="#dfe5ea"/>'+T(X(v),14,f'{v}시',10.5,0,'#666')
    for i,(n,s) in enumerate(rows):
        y=26+i*42; o+=f'<rect y="{y}" width="86" height="36" fill="#ececec"/>'+T(43,y+23,n,12,1)
        for a,b,t,c in s:
            L=c in('#cfe0ef','#dfe5ea'); q=t.split('/'); x=(X(a)+X(b))/2; n1=max(_tw(z,11.3) for z in q)
            w=X(b)-X(a)-2; fs=min(11.3,max(9.2,11.3*(w-3)/n1)); w=max(w,n1*fs/11.3+5)
            o+=f'<rect x="{x-w/2:.0f}" y="{y}" width="{w:.0f}" height="36" fill="{c}"/>'+''.join(T(x,y+22+(j-(len(q)-1)/2)*13,z,round(fs,1),1,'#24384f' if L else '#fff') for j,z in enumerate(q))
    return svg(H+2,o)

def scene(fid,text):
    """직접 그린 삽화(cutaway·trail·sidomap). figs.js 한 곳에서만 그려 화면과 문서가 늘 같다."""
    import subprocess; from pathlib import Path
    r=subprocess.run(['node','-e','const F=require(process.argv[1]);process.stdout.write(F.draw(process.argv[2],process.argv[3]))',str(Path(__file__).with_name('figs.js')),fid,text],capture_output=True,text=True)
    if r.returncode: raise ValueError(next((x for x in r.stderr.splitlines() if 'Error:' in x),r.stderr[-300:]))
    return r.stdout
for _n in 'funnel donut dumbbell stairs serpent swim gantt timeline loop4 riskmap ratio bars orgchart room timetable calendar dayline'.split(): globals()[_n]=counted(globals()[_n])
