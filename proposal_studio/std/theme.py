"""색 테마와 표지·장 나눔 그림. book.json 의 "theme"·"cover" 로 시작 전에 고른다.
색 테마는 사용자가 준 제안서·템플릿의 색을 바탕으로 만들었다(그림은 새로 그림). 밝기를 지키며 색상만 옮기므로 글자 대비가 유지된다."""
import math,re
# main/acc/third: (색상각, 채도 배율). pal: 표지 그림 색 bg,deep,mid,light,acc,pop,paper,ink
THEMES={
 'sky':dict(name='비상 하늘',src='비상 2024 제안서',main=None,pal=['#1fa7e0','#0c3f73','#2b86c9','#bfe6fa','#6cc24a','#f2b632','#f3fafe','#0f2c4f']),
 'forest':dict(name='딥그린',src='인공지능 선도교사 발표본',main=(158,.82),acc=(125,1),third=(95,.9),pal=['#0d4a3a','#062b23','#1d8a63','#a9dcbf','#c6e36b','#f0c25a','#f2f8f1','#0b2e25']),
 'violet':dict(name='라벤더 책숲',src='독서교육 제안서',main=(290,.95),acc=(145,.85),third=(330,.8),pal=['#7b7fd0','#34306b','#9a8fe0','#dcd8f8','#5fae6b','#f6c453','#faf8ff','#2b2558']),
 'royal':dict(name='로열블루',src='컨소시엄 템플릿',main=(268,1.12),acc=(235,1),third=(285,1),pal=['#2f4fc4','#16246b','#5b7ae6','#cdd8fb','#38c6e8','#ff9d5c','#f5f7ff','#141f55']),
 'ribbon':dict(name='화이트 세 줄',src='협회 공동 제안서',main=(248,.7),acc=(150,1),third=(65,1.2),pal=['#ffffff','#1f3a5f','#2d6fb3','#dbe7f2','#2fa36b','#f08a24','#ffffff','#1b2a3d']),
 'ink':dict(name='먹색 공문',src='공공 한글 제안서',main=(255,.12),acc=(255,.1),third=(255,.12),pal=['#22262b','#111417','#5d656e','#d9dde1','#c23b2e','#c9a15a','#f6f4ef','#17191c']),
 'teal':dict(name='딥틸 종이',src='스튜디오 에디토리얼 양식',main=(195,.85),acc=(75,1.15),third=(165,1),pal=['#0f5a5e','#07363a','#2a9096','#bfe3df','#e9a23b','#ef6f4e','#fbf6ec','#0a3336']),
 'coral':dict(name='코랄',src='스튜디오 잉크 코랄',main=(25,1.05),acc=(75,1.1),third=(350,.9),warn='#1d4e89',pal=['#e4604a','#5a1f2b','#f08c6c','#fcd9c8','#f6b545','#2f7f86','#fff6ef','#4a1a24']),
 # 비상 교과서 표지 색감: 원색 바탕 하나 + 보색 한 번 + 짙은 잉크색
 'tb_orange':dict(name='교과서 주황·보라',src='비상 초등 영어·중학 국어 표지 색감',main=(302,.95),acc=(56,1.35),third=(190,1.05),pal=['#ee7700','#3f1f6e','#7a3fb0','#ffd9a8','#c3d62b','#ffffff','#fff7ec','#2c1650']),
 'tb_green':dict(name='교과서 초록·노랑',src='비상 중학 과학 표지 색감',main=(168,.9),acc=(105,1.1),third=(235,1),pal=['#00a685','#063f3a','#2cc7a4','#c9f3e4','#f8e71c','#3a5bd9','#f4fcf8','#06332f']),
 'tb_mint':dict(name='교과서 민트·분홍',src='비상 중학 수학 표지 색감',main=(268,.85),acc=(188,1.15),third=(352,1),pal=['#0bd2c5','#1d2558','#4a6fd8','#d2f8f3','#f26fb0','#ffd84a','#f3fffd','#171d47']),
 'tb_crimson':dict(name='교과서 진홍·하늘',src='비상 고등 영어 표지 색감',main=(12,.95),acc=(232,1),third=(85,1.1),warn='#1d4e89',pal=['#dc1053','#5c0a2c','#f0588a','#ffd5e1','#5cc6ec','#ffd53d','#fff5f8','#430720'])}
from . import theme_books as TB,theme_bright as TL
THEMES.update(TB.THEMES); THEMES.update(TL.THEMES)
COVERS={**TL.NAMES,**TB.NAMES,'rings':'나이테와 연필','beam':'책에서 나온 빛','books':'책탑을 오르는 사람들','paper':'종이 언덕과 길','grid':'기하 타일','arc':'겹친 고리','flow':'흐르는 선','iso':'계단 그림(원본 계열)'}
def _lin(c): c/=255; return c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4
def _srgb(c): c=max(0,min(1,c)); return round(255*(12.92*c if c<=.0031308 else 1.055*c**(1/2.4)-.055))
def to_lch(h):
    r,g,b=[_lin(int(h[i:i+2],16)) for i in (0,2,4)]
    l,m,s=[max(0,x)**(1/3) for x in (.4122214708*r+.5363325363*g+.0514459929*b,.2119034982*r+.6806995451*g+.1073969566*b,.0883024619*r+.2817188376*g+.6299787005*b)]
    a,B=1.9779984951*l-2.428592205*m+.4505937099*s,.0259040371*l+.7827717662*m-.808675766*s
    return .2104542553*l+.793617785*m-.0040720468*s,math.hypot(a,B),math.degrees(math.atan2(B,a))%360
def from_lch(L,c,h):
    for _ in range(40):
        a,b=c*math.cos(math.radians(h)),c*math.sin(math.radians(h)); l,m,s=(L+.3963377774*a+.2158037573*b)**3,(L-.1055613458*a-.0638541728*b)**3,(L-.0894841775*a-1.291485548*b)**3
        v=(4.0767416621*l-3.3077115913*m+.2309699292*s,-1.2684380046*l+2.6097574011*m-.3413193965*s,-.0041960863*l-.7034186147*m+1.707614701*s)
        if all(-.0005<=x<=1.0005 for x in v): break
        c*=.94
    return '#'+''.join(f'{_srgb(x):02x}' for x in v)
def shade(hexc,t):
    h=hexc.lstrip('#').lower(); h=''.join(x*2 for x in h) if len(h)==3 else h
    if not t.get('main'): return '#'+h
    L,c,H=to_lch(h)
    if c<.012: return '#'+h
    if t.get('lift') and L<.56 and 105<=H<=290: L+=(.56-L)*t['lift']; c=max(c,.115)  # 밝은 테마: 짙은 면을 밝혀도 흰 글자가 읽히는 선까지만
    if 200<=H<=290: k,q=t['main']; return from_lch(L,c*q,k+(H-250)*.4)
    if 105<=H<165:
        k,q=t['acc']
        if t.get('lift') and L<.86: L=.74+L*.16  # 장식용 강조색: 어두운 올리브·갈색으로 가라앉지 않게
        return from_lch(L,c*q,k+(H-140)*.3)
    if 165<=H<200: k,q=t['third']; return from_lch(L,c*q,k)
    if t.get('warn') and (H<35 or H>345) and c>.13: return t['warn']
    return '#'+h
def recolor(html,tid):
    t=THEMES[tid]
    if not t.get('main'): return html
    memo={}
    def f(m):
        k=m.group(1).lower()
        if k not in memo: memo[k]=shade(k,t)
        return memo[k]
    return re.sub(r'(?<![&\w(])#([0-9a-fA-F]{6}|[0-9a-fA-F]{3})(?![0-9a-zA-Z_-])',f,html)
def mix(a,b,k):
    A,B=[[int(x[i:i+2],16) for i in (1,3,5)] for x in (a,b)]; return '#'+''.join(f'{round(p+(q-p)*k):02x}' for p,q in zip(A,B))
def _wave(y,amp,ph,per=1): 
    pts=[(x,y+amp*math.sin(ph+x/794*math.pi*2*per)+amp*.45*math.sin(ph*1.7+x/794*math.pi*4.3*per)) for x in range(-40,875,45)]
    d=f'M-40 1200L{pts[0][0]} {pts[0][1]:.0f}'
    for (x0,y0),(x1,y1) in zip(pts,pts[1:]): d+=f'Q{x0} {y0:.0f} {(x0+x1)/2} {(y0+y1)/2:.0f}'
    return d+f'L880 {pts[-1][1]:.0f}V1200Z'
def _person(x,y,s,c,skin='#f0c39c',hair='#2b2b33',flip=1,pose='walk'):
    """발끝이 (x,y). 키 약 76. 자세: walk stand read sit reach"""
    dk=mix(c,'#000000',.24); pt=hair; sh='#ffffff'
    head=f'<path d="M-2.500-62h5v6h-5z" fill="{mix(skin,"#a8623a",.35)}"/><ellipse cx=".5" cy="-67" rx="5.200" ry="6" fill="{skin}"/><path d="M-5.200-66Q-6.500-75 1-75Q7.500-74.500 6-68Q3-71-.5-70.500Q-3-70-3.200-66.500Q-4-64-4.800-64z" fill="{hair}"/>'
    if pose=='sit': b=f'<path d="M-6-22Q-1-27 5-25L23-21Q26-20 26-17L25 1H19.500L20-13L-4-13z" fill="{pt}"/><path d="M19 0h9q2 1 2 3H19z" fill="{sh}"/><path d="M-7-56Q0-60 7-55L8-24Q0-19-7-23z" fill="{c}"/><path d="M4-51L15-38L22-41" fill="none" stroke="{dk}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/><path d="M16-46L30-50V-38L17-35z" fill="#fff" stroke="{dk}" stroke-width="1"/>'; legs=''
    else:
        L={'walk':'M-5-28H6L16-2H10L1-17L-8-1H-14L-6-16z','stand':'M-6-28H6L6 0H1L0-18L-1.500 0H-6.500z','read':'M-6-28H6L6 0H1L0-18L-1.500 0H-6.500z','reach':'M-6-28H6L11-1H5L0-17L-5 0H-10.500z'}[pose]
        F={'walk':'M10-2h8q2 1 2 3H10zM-14-1h8q1 1 1 3H-14z','stand':'M1 0h7q2 1 2 2.500H1zM-6.500 0h7V2.500H-6.500z','read':'M1 0h7q2 1 2 2.500H1zM-6.500 0h7V2.500H-6.500z','reach':'M5-1h8q2 1 2 3H5zM-10.500 0h7V2.500H-10.500z'}[pose]
        A={'walk':f'<path d="M-3-51L-12-39L-7-29" fill="none" stroke="{dk}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/><path d="M-15-30h15v13h-15z" fill="{mix(c,"#ffffff",.62)}" stroke="{dk}" stroke-width="1"/>','stand':f'<path d="M4-51L10-39L6-29" fill="none" stroke="{dk}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>','read':f'<path d="M4-51L7-40L16-43" fill="none" stroke="{dk}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/><path d="M11-51L24-54V-41L12-38z" fill="#fff" stroke="{dk}" stroke-width="1"/>','reach':f'<path d="M4-52L15-62L20-74" fill="none" stroke="{dk}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>'}[pose]
        b=f'<path d="{L}" fill="{pt}"/><path d="{F}" fill="{sh}"/><path d="M-6.500-56Q0-60 6.500-56L8-26Q0-23-8-26z" fill="{c}"/>'+A
    return f'<g transform="translate({x:.1f} {y:.1f}) scale({s*flip} {s})">{b}{head}</g>'
def art_paper(p,uid,h=1122,y0=0):
    bg,deep,mid,light,acc,pop,paper,ink=p
    o=f'<defs><linearGradient id="s{uid}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{mix(light,"#ffffff",.72)}"/><stop offset=".6" stop-color="{light}"/></linearGradient><filter id="d{uid}" x="-10%" y="-20%" width="120%" height="140%"><feDropShadow dx="0" dy="-7" stdDeviation="9" flood-color="{deep}" flood-opacity=".34"/></filter><filter id="e{uid}"><feDropShadow dx="2" dy="5" stdDeviation="4" flood-color="{deep}" flood-opacity=".32"/></filter></defs><rect width="794" height="1122" fill="url(#s{uid})"/>'
    o+=f'<circle cx="590" cy="560" r="150" fill="{mix(pop,"#ffffff",.62)}" opacity=".55"/><circle cx="590" cy="560" r="108" fill="{mix(pop,"#ffffff",.3)}" opacity=".75"/><circle cx="590" cy="560" r="70" fill="{pop}" filter="url(#e{uid})"/>'
    for x,y,s in ((95,500,1),(690,436,.7)): o+=f'<g transform="translate({x} {y}) scale({s})" filter="url(#e{uid})"><path d="M0 40q-4-26 24-26 8-24 36-18 22-14 38 8 34-2 32 36z" fill="#fff"/></g>'
    ys=[600,668,742,826,918,1012]; cs=[mix(light,mid,.45),mix(light,mid,.85),mix(mid,bg,.6),bg if bg!='#ffffff' else mid,mix(bg if bg!='#ffffff' else mid,deep,.55),deep]
    amp=[26,30,32,34,30,22]; ph=[.4,2.3,4.2,.9,2.9,5.1]
    road=[(585,618,7),(500,676,12),(604,752,18),(330,838,27),(520,934,40),(250,1040,58)]
    for i in range(6):
        o+=f'<path d="{_wave(ys[i],amp[i],ph[i])}" fill="{cs[i]}" filter="url(#d{uid})"/>'
        x,y,w=road[i]; nx,ny,nw=road[i+1] if i<5 else (330,1150,78)
        cp=mix(paper,cs[i],.08)
        yb=ys[i+1]+amp[i+1]*1.45+6 if i<5 else 1140; t=min(1,(yb-y)/(ny-y+40)); bx=x+(nx-x)*t; bw=w+(nw-w)*t
        top=ys[i]+amp[i]*(math.sin(ph[i]+x/794*math.pi*2)+.45*math.sin(ph[i]*1.7+x/794*math.pi*4.3))+2
        o+=f'<path d="M{x-w/2} {top:.0f}C{x-w} {(top+yb)/2:.0f} {bx-bw} {(top+yb)/2-6:.0f} {bx-bw/2:.0f} {yb:.0f}H{bx+bw/2:.0f}C{bx+bw*.4:.0f} {(top+yb)/2-6:.0f} {x+w*.7} {(top+yb)/2:.0f} {x+w/2} {top:.0f}z" fill="{cp}"/>'
        tr=[(120,.5),(180,.4),(700,.45)] if i==1 else [(80,.75),(730,.7),(690,.55)] if i==2 else [(150,.95),(690,1)] if i==3 else [(70,1.25),(735,1.2)] if i==4 else []
        for tx,s in tr:
            ty=ys[i]+amp[i]*(math.sin(ph[i]+tx/794*math.pi*2)+.45*math.sin(ph[i]*1.7+tx/794*math.pi*4.3))+10
            o+=f'<g transform="translate({tx} {ty:.0f}) scale({s})" filter="url(#e{uid})"><rect x="-3" y="-20" width="6" height="26" fill="{mix(deep,"#000000",.2)}"/><path d="M0-86L26-16H-26z" fill="{mix(acc,deep,.18)}"/><path d="M0-86L26-16H0z" fill="{mix(acc,deep,.4)}"/></g>'
        for q,(fx,fc) in {1:(500,pop),3:(330,pop),4:(520,pop)}.items():
            if q==i:
                s={1:.5,3:.85,4:1.1}[i]; fy=ys[i]+amp[i]*(math.sin(ph[i]+(fx+44)/794*math.pi*2)+.45*math.sin(ph[i]*1.7+(fx+44)/794*math.pi*4.3))+14
                o+=f'<g transform="translate({fx+44} {fy:.0f}) scale({s})" filter="url(#e{uid})"><rect x="-2.500" y="-78" width="5" height="82" fill="#fff"/><path d="M2-78H48L38-62L48-46H2z" fill="{fc}"/></g>'
    o+=_person(214,1052,1.25,pop)+_person(300,1070,1.35,acc)+_person(262,1082,1.4,'#ffffff')
    return o
def art_grid(p,uid,rows=5):
    bg,deep,mid,light,acc,pop,paper,ink=p; bg=mid if bg=='#ffffff' else bg; W=794/6
    P='dqbh sbqo hqtp qhcs bdqh pqhs doqb hsqt pbdq'.replace(' ','')
    seq=['b','q','h','d','s','q', 'q','p','o','q','b','h', 'c','h','q','p','t','q', 's','q','d','q','p','o', 'q','t','b','h','q','s']
    cols=[(bg,light),(paper,bg),(pop,deep),(light,mid),(deep,acc),(acc,deep),(mid,paper),(paper,pop),(bg,pop),(light,deep)]
    o=f'<rect width="794" height="{W*rows:.0f}" fill="{paper}"/>'
    for i in range(rows*6):
        r,c=divmod(i,6); a,b=cols[(i*7+r*3)%10]; k=seq[i%30]; x,y=c*W,r*W; rot=(i*5+r)%4*90; s=''
        if k=='q': s=f'<path d="M0 0H100A100 100 0 0 1 0 100z" fill="{b}"/><path d="M0 0H50A50 50 0 0 1 0 50z" fill="{mix(a,b,.45)}"/>'
        if k=='h': s=f'<path d="M0 0A50 50 0 0 0 100 0zM0 50A50 50 0 0 0 100 50z" fill="{b}"/>'
        if k=='d': s=''.join(f'<circle cx="{14+u*24}" cy="{14+v*24}" r="{7.5-(u+v)*.7:.1f}" fill="{b}"/>' for u in range(4) for v in range(4))
        if k=='s': s=f'<path d="M0 100V75H25V50H50V25H75V0H100V100z" fill="{b}"/>'
        if k=='o': s=f'<circle cx="50" cy="50" r="40" fill="{b}"/><circle cx="50" cy="50" r="20" fill="{a}"/>'
        if k=='t': s=f'<path d="M0 100L50 0L100 100z" fill="{b}"/><path d="M50 0L100 100H50z" fill="{mix(b,a,.3)}"/>'
        if k in 'bpco': rot=0 if k!='o' else rot
        if k=='b': s=f'<path d="M50 28Q28 12 6 22V80Q28 70 50 86z" fill="{b}"/><path d="M50 28Q72 12 94 22V80Q72 70 50 86z" fill="{mix(b,a,.35)}"/><path d="M16 38q14-4 26 3M16 52q14-4 26 3" stroke="{a}" stroke-width="4" fill="none"/>'
        if k=='p': s=f'<path d="M12 100Q12 56 50 56Q88 56 88 100z" fill="{b}"/><circle cx="50" cy="32" r="20" fill="{mix(b,"#ffffff",.25)}"/>'
        if k=='c': s=f'<path d="M12 16H88V68H48L28 88V68H12z" fill="{b}"/><circle cx="34" cy="42" r="5.500" fill="{a}"/><circle cx="50" cy="42" r="5.500" fill="{a}"/><circle cx="66" cy="42" r="5.500" fill="{a}"/>'
        o+=f'<g transform="translate({x:.2f} {y:.2f}) scale({(W+.6)/100:.4f})"><rect width="100" height="100" fill="{a}"/><g transform="rotate({rot} 50 50)">{s}</g></g>'
    return o
def art_arc(p,uid):
    bg,deep,mid,light,acc,pop,paper,ink=p; bg=mid if bg=='#ffffff' else bg
    o=f'<defs><linearGradient id="b{uid}" x1="0" y1="0" x2=".7" y2="1"><stop offset="0" stop-color="{mix(bg,deep,.35)}"/><stop offset="1" stop-color="{mix(deep,"#000000",.25)}"/></linearGradient><radialGradient id="g{uid}"><stop offset="0" stop-color="{light}" stop-opacity=".55"/><stop offset="1" stop-color="{light}" stop-opacity="0"/></radialGradient><filter id="f{uid}" x="-30%" y="-30%" width="160%" height="160%"><feDropShadow dx="-14" dy="20" stdDeviation="22" flood-color="#000" flood-opacity=".42"/></filter></defs><rect width="794" height="1122" fill="url(#b{uid})"/><circle cx="640" cy="180" r="420" fill="url(#g{uid})"/>'
    def tube(cx,cy,r,w,c0,c1,k):
        s=f'<g filter="url(#f{uid})">'
        for i in range(16): t=i/15; ww=w*(1-t*.94); s+=f'<circle cx="{cx-t*w*.13:.1f}" cy="{cy-t*w*.13:.1f}" r="{r}" fill="none" stroke="{mix(c0,c1,math.sin(t*math.pi/2))}" stroke-width="{ww:.1f}"/>'
        return s+'</g>'
    o+=tube(690,120,270,120,mix(bg,deep,.5),mix(mid,light,.35),0)+tube(420,330,150,74,mix(acc,deep,.35),mix(acc,"#ffffff",.35),1)+tube(690,520,96,56,mix(pop,deep,.28),mix(pop,"#ffffff",.38),2)+tube(120,470,62,34,mix(mid,deep,.4),mix(light,"#ffffff",.3),3)
    return o
def art_flow(p,uid):
    bg,deep,mid,light,acc,pop,paper,ink=p
    o=f'<rect width="794" height="1122" fill="{paper}"/>'
    for g,(c,off,n) in enumerate([(mid,0,34),(acc,120,26),(pop,215,20)]):
        for i in range(n):
            t=i/n; a=off+i*4.2; o+=f'<path d="M-20 {500+a*1.05:.1f}C{190+a*.3:.1f} {330+a*1.5:.1f} {300-a*.35:.1f} {1010-a*.35:.1f} {540+a*.2:.1f} {740+a*.6:.1f}S{740-a*.1:.1f} {330+a*1.5:.1f} 830 {420+a*1.25:.1f}" fill="none" stroke="{mix(c,paper,abs(t-.5)*1.15)}" stroke-width="{2.6-abs(t-.5)*2.2:.2f}"/>'
    return o
def _book(x,y,s,c,dark,page='#ffffff'):
    return f'<g transform="translate({x} {y}) scale({s})" stroke="{dark}" stroke-width="3" stroke-linejoin="round"><path d="M0 6C-40-22-96-24-140-6V74C-96 56-40 58 0 86C40 58 96 56 140 74V-6C96-24 40-22 0 6z" fill="{c}"/><path d="M0-4C-36-30-88-32-130-16V60C-88 46-36 48 0 74C36 48 88 46 130 60V-16C88-32 36-30 0-4z" fill="{page}"/><path d="M0-4V74" /><path d="M-112 2C-80-8-46-6-18 8M-112 20C-80 10-46 12-18 26M-112 38C-80 28-46 30-18 44M112 2C80-8 46-6 18 8M112 20C80 10 46 12 18 26M112 38C80 28 46 30 18 44" fill="none" stroke-width="2" opacity=".45"/></g>'
def _blob(cx,cy,r,ph,a=.03,n=72):
    P=[]
    for i in range(n):
        t=i/n*2*math.pi; q=r*(1+a*math.sin(3*t+ph)+a*.6*math.sin(5*t-ph*1.6)+a*.35*math.sin(9*t+ph)); P.append((cx+q*math.cos(t),cy+q*math.sin(t)))
    return P
def _path(P,close=True):
    n=len(P); d=''; K=range(n if close else n-1)
    for i in K:
        p0,p1,p2,p3=(P[(i+j)%n] if close else P[max(0,min(n-1,i+j))] for j in (-1,0,1,2))
        if i==0: d=f'M{p1[0]:.1f} {p1[1]:.1f}'
        d+=f'C{p1[0]+(p2[0]-p0[0])/6:.1f} {p1[1]+(p2[1]-p0[1])/6:.1f} {p2[0]-(p3[0]-p1[0])/6:.1f} {p2[1]-(p3[1]-p1[1])/6:.1f} {p2[0]:.1f} {p2[1]:.1f}'
    return d+('z' if close else '')
def _ring(cx,cy,r,ex=1.2,n=96):
    k=r/470; return [(cx+ex*r*(1+(.012+.03*k)*math.sin(3*t+.5+k*.9)+.018*math.sin(5*t-1.1+k*1.4)+.007*math.sin(11*t+k*3))*math.cos(t),cy+r*(1+(.012+.03*k)*math.sin(3*t+.5+k*.9)+.018*math.sin(5*t-1.1+k*1.4)+.007*math.sin(11*t+k*3))*math.sin(t)) for t in (i/n*2*math.pi for i in range(n))]
RING_LABELS=[]  # book.json "ring_labels": 안쪽부터 최대 6개. 비우면 글자 없이
def art_rings(p,uid,labels=None):
    """나이테: 해마다 한 겹씩 쌓인 경력. 가는 선을 촘촘히 겹쳐 결을 만들고, 맨 바깥 한 겹은 연필이 지금 그리는 중"""
    bg,deep,mid,light,acc,pop,paper,ink=p; bg=mid if bg=='#ffffff' else bg; pop=pop if pop!='#ffffff' else mix(acc,'#ffffff',.55)
    o=f'<defs><filter id="r{uid}" x="-15%" y="-60%" width="130%" height="220%"><feDropShadow dx="5" dy="11" stdDeviation="8" flood-color="{ink}" flood-opacity=".45"/></filter><clipPath id="rc{uid}"><rect width="794" height="1122"/></clipPath></defs><rect width="794" height="1122" fill="{bg}"/><g clip-path="url(#rc{uid})">'
    cx,cy=492,896
    B=[(430,deep),(400,light),(356,mid),(326,paper),(280,acc),(256,deep),(226,light),(192,mid),(168,pop),(142,deep),(116,paper),(86,acc),(62,mid),(38,light),(16,deep)]
    for i,(r,c) in enumerate(B):
        nx=B[i+1][0] if i+1<len(B) else 0; dark=to_lch(c[1:])[0]<.62; ln=mix(c,'#ffffff' if dark else ink,.34 if dark else .3)
        o+=f'<path d="{_path(_ring(cx,cy,r))}" fill="{c}"/>'
        q=r-4; k=0
        while q>nx+1: o+=f'<path d="{_path(_ring(cx,cy,q))}" fill="none" stroke="{ln}" stroke-width="{(1.5,.7,1,.7)[k%4]}" opacity="{(.95,.6,.8,.5)[k%4]}"/>'; q-=(3.4,4.6,3.9,5.4)[(k+i)%4]; k+=1
    for i in range(150):  # 물관: 결을 가로지르는 짧은 선
        t=i*2.39996; r=60+(i*53)%352; a=_ring(cx,cy,r,n=360)[int(t%(2*math.pi)/(2*math.pi)*360)%360]; e=_ring(cx,cy,r+13+(i%4)*5,n=360)[int(t%(2*math.pi)/(2*math.pi)*360)%360]; o+=f'<path d="M{a[0]:.1f} {a[1]:.1f}L{e[0]:.1f} {e[1]:.1f}" stroke="{ink}" stroke-width=".9" opacity=".34"/>'
    for i,(t,r) in enumerate(zip(labels or RING_LABELS,(70,124,176,238,305,379))):
        P=_ring(cx,cy,r-5); n0=66+(i%3)*2; band=[c for q,c in B if q>=r][-1]; dk=to_lch(band[1:])[0]<.62; w=len(t)*13+16; m=P[n0+4]; an=math.degrees(math.atan2(P[n0+6][1]-P[n0+2][1],P[n0+6][0]-P[n0+2][0]))
        o+=f'<g transform="translate({m[0]:.1f} {m[1]:.1f}) rotate({an:.1f})"><rect x="{-w/2}" y="-11" width="{w}" height="21" fill="{band}"/><text y="4.500" text-anchor="middle" font-family="Noto Sans KR" font-size="12.500" font-weight="700" fill="{"#ffffff" if dk else ink}">{t}</text></g>'
    Q=_ring(cx,cy,452); a=48; o+=f'<path d="{_path(Q[a-2:96]+Q[:4],False)}" fill="none" stroke="{paper}" stroke-width="9" stroke-linecap="round"/>'
    x,y=Q[a-2]; x,y=max(x,46),y
    # 연필 끝은 왼쪽에서 선이 시작되는 곳
    Q2=[q for q in Q if q[0]>30 and q[1]<cy]; Q2=sorted(Q2,key=lambda q:q[0])[1]; x,y=Q2
    o+=f'<g transform="translate({x:.0f} {y:.0f}) rotate(33) scale(1.5)" filter="url(#r{uid})"><path d="M0 0L50-17Q46-8 51-6Q45 0 51 6Q46 9 50 17z" fill="#efcb9b"/><path d="M0 0L15-5.100Q13 0 15 5.100z" fill="{ink}"/><path d="M50-17H262V-6H51Q46-9 50-17z" fill="{mix(acc,"#ffffff",.4)}"/><path d="M51-6H262V6H51Q45 0 51-6z" fill="{acc}"/><path d="M51 6H262V17H50Q46 9 51 6z" fill="{mix(acc,ink,.34)}"/><path d="M262-17h21V17h-21z" fill="#d9dde2"/><path d="M267-17v34M272-17v34M278-17v34" stroke="#8f98a3" stroke-width="1.300"/><path d="M283-17h20q9 0 9 9V8q0 9-9 9h-20z" fill="#f29aae"/><path d="M283 6h29v2q0 9-9 9h-20z" fill="#d6788f"/></g>'
    T_=_ring(cx,cy,430,n=480); E=sorted([q for q in T_ if q[1]<cy],key=lambda q:q[0])
    def at(px): return min(E,key=lambda q:abs(q[0]-px))[1]
    for px,s_,c,f,ps in ((438,1.02,'#ffffff',1,'walk'),(520,1.06,mix(acc,'#ffffff',.12),1,'read'),(560,1,mid if bg!=mid else pop,-1,'stand'),(668,1.02,pop,1,'reach')): o+=_person(px,at(px)+2,s_,c,hair=ink,flip=f,pose=ps)
    return o+'</g>'
def art_beam(p,uid):
    """펼친 책에서 나온 빛이 바깥 풍경을 비춘다. 나머지 바탕은 원색 한 가지"""
    bg,deep,mid,light,acc,pop,paper,ink=p; bg=mid if bg=='#ffffff' else bg; W='M176 1000L330 1012L840 640V196L560 250z'
    q=[bg,deep,mid,light,acc,pop,paper,ink]
    if bg in(mid,): q[0]=mix(mid,deep,.3)
    sc=art_paper(q,uid+'x')
    ln=mix(bg,'#ffffff',.34)
    o=f'<rect width="794" height="1122" fill="{bg}"/><defs><clipPath id="w{uid}"><path d="{W}"/></clipPath></defs><g fill="none" stroke="{ln}" stroke-width="2.500" stroke-linejoin="round" stroke-linecap="round"><path d="M62 640h74v54H62zM62 658h74M80 632v16M118 632v16M96 676l8 8 16-15M560 1010h120v-66l-60-36-60 36zM600 1010v-38h40v38M620 908v-28h24l-7 8 7 8h-24M42 830q18-24 36 0t36 0M700 880l44-20 44 20-44 20zM716 888v22q28 16 56 0v-22M430 1056l70 0M62 560l20-36 20 36zM132 880a22 22 0 1 0 1 0M132 870v12l9 6"/></g>'
    o+=f'<g clip-path="url(#w{uid})"><g transform="translate(112 0) scale(.905)">{sc}</g></g><path d="{W}" fill="none" stroke="#fff" stroke-width="7" stroke-linejoin="round"/>'
    o+=_book(232,1004,1.02,acc,ink)+_person(438,1086,1.35,'#ffffff',hair=ink)+_person(494,1092,1.3,pop if pop!='#ffffff' else acc,hair=ink,flip=-1)
    return o
def art_books(p,uid):
    """크기가 다른 책을 계단처럼 쌓고 사람이 오른다. 굵은 외곽선은 교과서 삽화의 특징"""
    bg,deep,mid,light,acc,pop,paper,ink=p; bg=mid if bg=='#ffffff' else bg
    o=f'<rect width="794" height="1122" fill="{bg}"/><circle cx="600" cy="520" r="250" fill="{mix(bg,"#ffffff",.16)}"/><circle cx="600" cy="520" r="176" fill="{mix(bg,"#ffffff",.3)}"/>'
    B=[(60,1040,760,86,deep,0),(132,962,700,78,acc,1),(214,888,620,74,paper,0),(296,808,540,80,mid,1),(384,738,440,70,pop if pop!='#ffffff' else light,0),(470,660,360,78,deep,1),(556,592,270,68,acc,0)]
    for x,y,w,h,c,k in B:
        fg=mix(c,'#ffffff',.55) if c in(deep,mid) else mix(c,ink,.55)
        o+=f'<g stroke="{ink}" stroke-width="4" stroke-linejoin="round"><path d="M{x+16} {y}H{x+w}V{y+h}H{x+16}Q{x} {y+h/2} {x+16} {y}z" fill="{c}"/>'+(f'<path d="M{x+w-190} {y+9}H{x+w+20}V{y+h-9}H{x+w-190}Q{x+w-204} {y+h/2} {x+w-190} {y+9}z" fill="#fff"/><path d="M{x+w-180} {y+24}H{x+w}M{x+w-184} {y+38}H{x+w}M{x+w-180} {y+52}H{x+w}" stroke-width="1.600" opacity=".5"/>' if k else f'<path d="M{x+52} {y}V{y+h}M{x+66} {y}V{y+h}" stroke-width="3"/>')+f'</g><rect x="{x+92}" y="{y+h/2-9:.0f}" width="{min(w*.24,w-316):.0f}" height="7" rx="3.500" fill="{fg}"/><rect x="{x+92}" y="{y+h/2+5:.0f}" width="{min(w*.15,w-330):.0f}" height="7" rx="3.500" fill="{fg}"/>'
    for x,y,s,c,f in ((100,1040,1.25,'#ffffff',1),(258,888,1.2,pop if pop!='#ffffff' else acc,1),(430,738,1.2,'#ffffff',1),(640,592,1.3,mid if bg!=mid else pop,1)): o+=_person(x,y+1,s,c,hair=ink,flip=f)
    o+=f'<g stroke="{ink}" stroke-width="4" stroke-linejoin="round"><path d="M700 592V446" fill="none"/><path d="M702 450H776L758 474L776 498H702z" fill="{pop if pop!="#ffffff" else light}"/></g>'
    return o
SCENES={'paper':(art_paper,'150 420 560 702'),'books':(art_books,'300 420 494 620'),'rings':(art_rings,'130 366 560 702'),'beam':(art_beam,'0 420 560 702')}
def cover_html(tid,cid,cl,title,date,logo_w,logo,sub='',scene='paper',chs=()):
    p=THEMES[tid]['pal']; bg,deep,mid,light,acc,pop,paper,ink=p; title0=title; title=[x.lstrip('~') for x in title]; n=max(len(x) for x in title); fs=min(62,int(640/max(8,n)*1.06))
    LG=f'<img {"src" if logo_w else "hidden data-none"}="{logo_w}'
    T='<br>'.join(f'<span style="font-size:.56em;letter-spacing:-.02em">{x[1:]}</span>' if x[0]=='~' else x for x in title0); fs=int(fs*1.22) if title0[0][0]=='~' else fs; F="font-family:'Noto Sans KR','Nanum Gothic',sans-serif;"
    def tx(x,y,c,s,w,t,ex=''): return f'<div style="position:absolute;left:{x}px;top:{y}px;color:{c};font-size:{s}px;font-weight:{w};{F}{ex}">{t}</div>'
    svg=lambda a:f'<svg style="position:absolute;inset:0" width="794" height="1122" viewBox="0 0 794 1122">{a}</svg>'
    lg=lambda y,x=64:f'<div style="position:absolute;left:{x}px;top:{y}px;background:#fff;padding:9px 14px;border-radius:4px"><img src="{logo}" style="height:25px;display:block"></div>'
    if cid=='paper': return svg(art_paper(p,'c'))+tx(64,58,ink,17,700,cl)+LG+f'" style="position:absolute;right:60px;top:56px;height:25px">'+tx(64,150,deep,fs,900,T,'line-height:1.2;letter-spacing:-2.500px;width:680px')+tx(66,150+fs*1.2*len(title)+22,mix(ink,'#ffffff',.18),19,500,sub,'width:600px')+tx(66,150+fs*1.2*len(title)+64,deep,17,700,f'제안서 &nbsp;{date}')
    if cid=='grid': return f'<div style="position:absolute;inset:0;background:{paper}"></div>'+svg(art_grid(p,'c'))+tx(48,704,deep,fs,900,T,'line-height:1.2;letter-spacing:-2.500px;width:700px')+tx(50,704+fs*1.2*len(title)+16,mix(ink,'#ffffff',.2),18,500,sub,'width:640px')+tx(50,1040,ink,16,700,f'{cl}<span style="font-weight:500;margin-left:18px">제안서 {date}</span>')+LG+f'" style="position:absolute;right:50px;top:1040px;height:25px">'
    if cid=='arc': return svg(art_arc(p,'c'))+tx(64,56,'#ffffff',17,700,cl)+tx(64,668,'#ffffff',fs,900,T,'line-height:1.2;letter-spacing:-2.500px;width:690px')+tx(66,668+fs*1.2*len(title)+20,mix(light,'#ffffff',.3),19,500,sub,'width:640px')+tx(66,1032,'#ffffff',17,700,f'제안서 &nbsp;{date}')+LG+f'" style="position:absolute;right:60px;top:1030px;height:27px;filter:brightness(0) invert(1)">'
    if cid=='flow': return svg(art_flow(p,'c'))+tx(64,58,ink,17,700,cl)+LG+f'" style="position:absolute;right:60px;top:56px;height:25px">'+tx(64,140,deep,fs,900,T,'line-height:1.2;letter-spacing:-2.500px;width:690px')+tx(66,140+fs*1.2*len(title)+22,mix(ink,'#ffffff',.2),19,500,sub,'width:640px')+tx(66,1034,ink,17,700,f'제안서 &nbsp;{date}')
    if cid in TL.NAMES: return TL.cover(cid,p,cl,' '.join(x[1:] for x in title0 if x[0]=='~'),[x for x in title0 if x[0]!='~'],date,logo_w,sub)
    if cid in TB.NAMES:
        on='#ffffff' if to_lch((mid if bg=='#ffffff' else bg)[1:])[0]<.74 else ink
        return TB.cover(cid,p,on,SCENES,scene,cl,' '.join(x[1:] for x in title0 if x[0]=='~'),[x for x in title0 if x[0]!='~'],date,logo_w,sub,chs)
    if cid in('rings','beam','books'):
        on='#ffffff' if to_lch((mid if bg=='#ffffff' else bg)[1:])[0]<.74 else ink; A={'rings':art_rings,'beam':art_beam,'books':art_books}[cid]; fl='brightness(0) invert(1)' if on=='#ffffff' else 'brightness(0)'
        small=[x[1:] for x in title0 if x[0]=='~']; big=[x for x in title0 if x[0]!='~']; fs=min(96,int(690/max(5,max(len(x)-.45*x.count(' ') for x in big))*1.13)); y=150+30*bool(small)
        o=svg(A(p,'c'))+f'<div style="position:absolute;left:56px;right:56px;top:52px;border-top:3px solid {on}"></div>'+tx(56,66,on,14.5,700,cl)+(f'<img src="{logo_w}" style="position:absolute;right:56px;top:66px;height:24px;filter:{fl}">' if logo_w else '')+tx(218,66,on,14.5,500,sub,'width:300px')+(tx(498,66,on,14.5,500,date) if logo_w else tx(538,66,on,14.5,500,date,'width:200px;text-align:right'))
        if small: o+=tx(58,132,on,25,700,small[0],'letter-spacing:-.8px')
        return o+tx(53,y+14-fs*.1,on,fs,900,'<br>'.join(big),f'line-height:1.1;letter-spacing:{-fs*.055:.1f}px;white-space:nowrap')
    raise SystemExit(f'표지 이름이 없습니다: {cid} (고를 수 있는 것: {", ".join(COVERS)})')
def divider_html(tid,cid,rn,title,secs,proj,logo,ch):
    p=THEMES[tid]['pal']; bg,deep,mid,light,acc,pop,paper,ink=p; u=f'v{ch}'; F="font-family:'Noto Sans KR','Nanum Gothic',sans-serif;"
    a={'paper':(art_paper,'0 560 794 470'),'grid':(lambda q,k:art_grid(q,k,5),'0 0 794 470'),'arc':(art_arc,'0 0 794 470'),'flow':(art_flow,'0 470 794 470'),'rings':(art_rings,'0 380 794 470'),'beam':(art_beam,'0 300 794 470'),'books':(art_books,'0 560 794 470'),'box':(art_paper,'0 560 794 470'),'folio':(art_books,'0 560 794 470'),'lid':(art_paper,'0 560 794 470'),'planes':(art_rings,'0 380 794 470'),**TL.ARTS}[cid]
    vb=a[1]
    if cid=='grid': vb=f'0 {[0,132.33,190,66,264,132.33][(ch-1)%6]} 794 397'
    H=470 if cid!='grid' else 397
    li=''.join(f'<div style="display:flex;gap:22px;padding:15px 0;border-bottom:1px solid {mix(ink,"#ffffff",.8)}"><b style="color:{mid if cid!="arc" else mid};width:26px">{i+1}</b><span>{re.sub(r"^\d+\.\s*","",s)}</span></div>' for i,s in enumerate(secs))
    return f'<div style="position:absolute;inset:0;background:#fff"></div><svg style="position:absolute;left:0;top:0" width="794" height="{H}" viewBox="{vb}" preserveAspectRatio="xMidYMid slice">{a[0](p,u)}</svg><div style="position:absolute;left:64px;top:{H+44}px;font:700 76px/80px \'Nanum Myeongjo\',serif;color:{mid}">{rn}</div><div style="position:absolute;left:64px;top:{H+134}px;font-size:42px;font-weight:900;color:{deep};letter-spacing:-2px;{F}">{title}</div><div style="position:absolute;left:66px;top:{H+194}px;font-size:14px;color:{mix(ink,"#ffffff",.35)};{F}">{proj} 제안서</div><div style="position:absolute;left:66px;top:{H+246}px;width:460px;font-size:19px;font-weight:600;color:{ink};{F}">{li}</div>'+(f'<img src="{logo}" style="position:absolute;right:56px;bottom:48px;height:40px">' if logo else '')
