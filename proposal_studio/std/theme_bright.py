"""밝고 맑은 테마 4종과 표지 4종. 바탕은 연하게, 물건은 선명하게, 글자는 짙은 잉크색으로.
call 화면 두 개로 만난 사람들 · tiles 화상 수업 화면판 · shelf 책등 위에서 읽는 사람들 · bubble 겹친 말풍선"""
import math
from .theme_books import T_,_t,_len,_svg,D,S,mix
NAMES={'call':'화면으로 만난 두 사람','tiles':'화상 수업 화면판','shelf':'책등 위에서 읽는 사람들','bubble':'겹친 말풍선'}
# lift: 본문의 짙은 남색 계열을 얼마나 밝힐지(0~1)
THEMES={
 'lt_sky':T_('맑은 하늘·레몬','밝은 테마',(243,1.3),(96,1.25),(172,1.1),['#d6f0ff','#0b4f8a','#2ea7f0','#eef9ff','#ffd93b','#ff7f6b','#ffffff','#123a5e'],lift=.8),
 'lt_mint':T_('새싹 민트·살구','밝은 테마',(172,1.1),(55,1.25),(245,1.05),['#d3f6e8','#0a6457','#1fc4a3','#effcf7','#ffb38a','#ffe066','#ffffff','#0f4a42'],lift=.8),
 'lt_peach':T_('복숭아·하늘','밝은 테마',(22,1.15),(238,1.1),(85,1.2),['#ffe3d8','#a63c2e','#ff8a70','#fff4ef','#6cc5f2','#ffd35a','#ffffff','#5e2a26'],lift=.85,warn='#1769aa'),
 'lt_lilac':T_('라일락·연두','밝은 테마',(298,1.15),(128,1.15),(350,1.05),['#e9e2ff','#51389c','#9a7ff0','#f7f4ff','#b6e36a','#ff9ec4','#ffffff','#35285f'],lift=.75)}
SK=('#f7cfae','#eeb98f','#f3c6a5'); HR=('#3a3138','#5b3a2e','#2c3448','#7a4b33')
def bust(x,y,s,shirt,skin=SK[0],hair=HR[0],style=0,headset='',glass=0,flip=1):
    """어깨 아래 가운데가 (x,y). 폭 약 130, 키 약 150"""
    dk=mix(shirt,'#000000',.2); b=''
    if style==1: b=f'<path d="M-41-58C-50-108-42-149 0-149C42-149 50-108 41-58C30-50 22-56 22-70H-22C-22-56-30-50-41-58z" fill="{hair}"/>'
    if style==2: b=f'<circle cx="4" cy="-151" r="15" fill="{hair}"/>'
    o=b+f'<path d="M-66 0C-66-36-46-50-18-55H18C46-50 66-36 66 0z" fill="{shirt}"/><path d="M-13-76H13V-55Q0-40-13-55z" fill="{mix(skin,"#a8623a",.28)}"/><path d="M-18-55L0-40L18-55L26-52L4-27H-4L-26-52z" fill="{mix(shirt,"#ffffff",.6)}"/><circle cx="-31" cy="-99" r="6" fill="{skin}"/><circle cx="31" cy="-99" r="6" fill="{skin}"/><path d="M-31-108C-31-136 31-136 31-108V-98C31-78 14-66 0-66C-14-66-31-78-31-98z" fill="{skin}"/>'
    o+={0:f'<path d="M-34-100C-41-139-20-150 6-148C34-148 40-126 34-100C31-108 30-116 24-122C10-116-12-118-24-122C-30-116-31-108-34-100z" fill="{hair}"/>',1:f'<path d="M-33-98C-34-130-16-140 4-139C24-139 33-124 33-98C24-104 14-112 8-122C-2-110-18-102-33-98z" fill="{hair}"/>',2:f'<path d="M-33-102C-36-134-18-143 2-143C24-143 36-130 33-102C28-116 18-124 2-124C-14-124-28-116-33-102z" fill="{hair}"/>'}[style]
    o+=f'<g fill="#33292c"><ellipse cx="-11.500" cy="-98" rx="2.600" ry="3.400"/><ellipse cx="11.500" cy="-98" rx="2.600" ry="3.400"/></g><path d="M-8-83Q0-75 8-83" fill="none" stroke="#a24a3c" stroke-width="2.600" stroke-linecap="round"/><circle cx="-20" cy="-88" r="5" fill="#ff8f80" opacity=".35"/><circle cx="20" cy="-88" r="5" fill="#ff8f80" opacity=".35"/>'
    if glass: o+='<g fill="none" stroke="#33292c" stroke-width="2.200"><circle cx="-11.500" cy="-98" r="8.500"/><circle cx="11.500" cy="-98" r="8.500"/><path d="M-3-99H3"/></g>'
    if headset: o+=f'<path d="M-36-100C-38-158 38-158 36-100" fill="none" stroke="{headset}" stroke-width="6" stroke-linecap="round"/><rect x="-43" y="-110" width="13" height="24" rx="6" fill="{headset}"/><rect x="30" y="-110" width="13" height="24" rx="6" fill="{headset}"/><path d="M-37-88Q-34-70-15-70" fill="none" stroke="{headset}" stroke-width="3"/><circle cx="-13" cy="-70" r="4" fill="{headset}"/>'
    return f'<g transform="translate({x} {y}) scale({s*flip} {s})">{o}</g>'
def book(x,y,s,c,ink):
    return f'<g transform="translate({x} {y}) scale({s})"><path d="M0 8C-34-12-78-14-118-2V66C-78 54-34 56 0 76C34 56 78 54 118 66V-2C78-14 34-12 0 8z" fill="{c}"/><path d="M0 0C-32-20-74-22-108-10V54C-74 42-32 44 0 64C32 44 74 42 108 54V-10C74-22 32-20 0 0z" fill="#fff"/><path d="M0 0V64M-92 6C-66-1-38 1-16 13M-92 20C-66 13-38 15-16 27M-92 34C-66 27-38 29-16 41M92 6C66-1 38 1 16 13M92 20C66 13 38 15 16 27" fill="none" stroke="{ink}" stroke-width="2.500" opacity=".35"/></g>'
def pencil(x,y,s,a,c,ink): return f'<g transform="translate({x} {y}) rotate({a}) scale({s})"><path d="M0 0L22-9V9z" fill="#f7d9b8"/><path d="M0 0L8-3.300V3.300z" fill="{ink}"/><path d="M22-9H112V9H22z" fill="{c}"/><path d="M22-3H112V3H22z" fill="#fff" opacity=".35"/><path d="M112-9h9V9h-9z" fill="#dfe5ea"/><path d="M121-9h8q7 0 7 9t-7 9h-8z" fill="#ff9aa8"/></g>'
def bar(x,y,w,c,ink): return f'<path d="M{x} {y+40}V{y+22}Q{x} {y} {x+22} {y}H{x+w-22}Q{x+w} {y} {x+w} {y+22}V{y+40}z" fill="{c}"/>'+''.join(f'<circle cx="{x+24+i*18}" cy="{y+20}" r="5.500" fill="#fff" opacity="{.95-.2*i}"/>' for i in range(3))
def win(x,y,w,h,c,bg,ink,body,uid):
    return f'<g filter="url(#{uid}s)"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="22" fill="#fff"/></g><clipPath id="{uid}c"><path d="M{x} {y+40}H{x+w}V{y+h-22}Q{x+w} {y+h} {x+w-22} {y+h}H{x+22}Q{x} {y+h} {x} {y+h-22}z"/></clipPath><g clip-path="url(#{uid}c)"><rect x="{x}" y="{y+40}" width="{w}" height="{h-40}" fill="{bg}"/>{body}</g>'+bar(x,y,w,c,ink)
def _sh(u,c): return f'<filter id="{u}s" x="-15%" y="-15%" width="135%" height="140%"><feDropShadow dx="0" dy="14" stdDeviation="15" flood-color="{c}" flood-opacity=".22"/></filter>'
def art_call(p,u):
    bg,deep,mid,light,acc,pop,paper,ink=p; dash=f'fill="none" stroke="{mid}" stroke-width="5" stroke-dasharray="2 15" stroke-linecap="round"'
    o=f'<defs>{_sh(u+"a",deep)}{_sh(u+"b",deep)}</defs><rect width="794" height="1122.500" fill="{bg}"/><circle cx="640" cy="620" r="330" fill="{light}"/><path d="M0 930Q220 850 430 925T794 900V1122.500H0z" fill="{mix(bg,mid,.28)}"/>'
    A=f'<circle cx="255" cy="640" r="150" fill="{mix(acc,"#ffffff",.35)}"/>'+bust(255,850,1.75,mid,SK[0],HR[0],1,ink)+book(255,828,1.15,pop,ink)
    B=f'<circle cx="580" cy="800" r="118" fill="{mix(mid,"#ffffff",.55)}"/>'+bust(575,985,1.5,acc,SK[2],HR[2],0,'',1)+pencil(640,915,1.05,-38,pop,ink)
    o+=win(64,470,390,372,mid,mix(acc,'#ffffff',.72),ink,A,u+'a')+f'<path d="M462 540C600 520 650 560 648 628" {dash}/><path d="M330 862C330 930 350 960 396 960" {dash}/>'+win(410,650,322,330,pop,mix(mid,'#ffffff',.8),ink,B,u+'b')
    o+=f'<g transform="translate(560 500)"><path d="M-54-34H54Q70-34 70-18V20Q70 36 54 36H4L-20 60V36H-54Q-70 36-70 20V-18Q-70-34-54-34z" fill="{acc}"/><circle cx="-28" cy="1" r="7" fill="{ink}"/><circle cy="1" r="7" fill="{ink}"/><circle cx="28" cy="1" r="7" fill="{ink}"/></g>'
    return o
def art_tiles(p,u):
    bg,deep,mid,light,acc,pop,paper,ink=p; g=12; w=(794-64*2-g*2)/3; h=168; o=f'<rect width="794" height="1122.500" fill="{bg}"/><rect x="40" y="432" width="714" height="604" rx="30" fill="#fff"/>'
    C=[mid,mix(acc,'#ffffff',.25),mix(mid,'#ffffff',.62),mix(pop,'#ffffff',.35),light,acc,mix(mid,'#ffffff',.72),mix(pop,'#ffffff',.1),mix(acc,'#ffffff',.5)]
    P={0:(1,HR[0],SK[0],'#ffffff',ink,0),2:(0,HR[1],SK[1],pop,'',0),3:(2,HR[2],SK[2],mid,'',1),5:(0,HR[0],SK[0],paper,ink,1),6:(1,HR[3],SK[1],acc if acc!=mid else pop,'',0),7:(2,HR[0],SK[0],light,ink,0)}
    for i in range(9):
        x=64+(i%3)*(w+g); y=478+(i//3)*(h+g); a=''
        if i in P: s,hr,sk,sh,hs,gl=P[i]; a=bust(x+w/2,y+h+4,1.02,sh,sk,hr,s,hs,gl)
        elif i==1: a=book(x+w/2,y+66,.72,mid,ink)
        elif i==4: a=f'<path d="M{x+58} {y+38}H{x+w-58}Q{x+w-40} {y+38} {x+w-40} {y+56}V{y+98}Q{x+w-40} {y+116} {x+w-58} {y+116}H{x+w/2-4}L{x+w/2-30} {y+140}V{y+116}H{x+58}Q{x+40} {y+116} {x+40} {y+98}V{y+56}Q{x+40} {y+38} {x+58} {y+38}z" fill="{pop}"/><path d="M{x+68} {y+66}H{x+w-68}M{x+68} {y+88}H{x+w-100}" stroke="#fff" stroke-width="8" stroke-linecap="round"/>'
        else: a=pencil(x+50,y+126,1.15,-38,mid,ink)
        o+=f'<clipPath id="{u}t{i}"><rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="{h}" rx="16"/></clipPath><g clip-path="url(#{u}t{i})"><rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="{h}" fill="{C[i]}"/>{a}</g>'
    return o+''.join(f'<circle cx="{74+i*20}" cy="455" r="6.500" fill="{c}"/>' for i,c in enumerate((pop,acc,mid)))
def art_shelf(p,u):
    from .theme import _person
    bg,deep,mid,light,acc,pop,paper,ink=p; o=f'<rect width="794" height="1122.500" fill="{bg}"/><circle cx="560" cy="640" r="196" fill="{light}"/><circle cx="560" cy="640" r="132" fill="{mix(acc,"#ffffff",.35)}"/>'
    B=[(74,250,mid),(58,320,pop),(86,216,acc),(48,290,deep),(70,356,mix(mid,'#ffffff',.45)),(92,268,paper),(54,396,acc),(78,310,mid),(62,236,pop),(88,430,mix(mid,'#ffffff',.3)),(60,342,deep),(74,384,acc)]; x=-14; T=[]
    for i,(w,h,c) in enumerate(B):
        y=1122.5-h; fg='#ffffff' if c in(deep,mid,pop) else ink; T.append((x+w/2,y))
        o+=f'<rect x="{x}" y="{y}" width="{w-3}" height="{h+10}" rx="6" fill="{c}"/><rect x="{x}" y="{y}" width="8" height="{h+10}" rx="4" fill="#fff" opacity=".28"/><path d="M{x} {y+26}H{x+w-3}M{x} {y+h-60}H{x+w-3}" stroke="{fg}" stroke-width="4" opacity=".55"/>'+(f'<rect x="{x+w/2-8}" y="{y+58}" width="13" height="{min(110,h-180)}" rx="6.500" fill="{fg}" opacity=".7"/>' if i%3!=2 else f'<circle cx="{x+w/2-2}" cy="{y+72}" r="13" fill="{fg}" opacity=".7"/>'); x+=w
    pl=((1,1.55,acc,1,'reach'),(4,1.5,pop,1,'read'),(6,1.5,mid,1,'walk'),(9,1.75,pop,-1,'read'),(2,1.35,mid,1,'sit'))
    for i,s,c,f,k in pl: o+=_person(T[i][0],T[i][1]-2,s,c,hair=ink,flip=f,pose=k)
    return o+book(170,650,.6,pop,ink)+f'<path d="M112 790C118 760 130 735 146 712" fill="none" stroke="{mid}" stroke-width="4" stroke-dasharray="1 12" stroke-linecap="round"/>'
def art_bubble(p,u):
    bg,deep,mid,light,acc,pop,paper,ink=p
    b=lambda cx,cy,rx,ry,c,t,op=1: f'<path d="M{cx-rx} {cy}A{rx} {ry} 0 1 1 {cx+rx} {cy}A{rx} {ry} 0 0 1 {cx+(rx*.25 if t>0 else -rx*.05):.0f} {cy+ry*.96:.0f}L{cx+t*rx*.62:.0f} {cy+ry*1.32:.0f}L{cx+(rx*.62 if t>0 else -rx*.62):.0f} {cy+ry*.77:.0f}A{rx} {ry} 0 0 1 {cx-rx} {cy}z" fill="{c}" opacity="{op}"/>'
    o=f'<rect width="794" height="1122.500" fill="{bg}"/>'+b(560,610,250,205,acc,1)+b(250,720,232,196,mid,-1,.94)+b(590,900,150,118,pop,1)
    o+=f'<clipPath id="{u}q"><ellipse cx="250" cy="720" rx="232" ry="196"/></clipPath><g clip-path="url(#{u}q)">'+bust(250,922,2.05,pop,SK[0],HR[0],1,ink)+f'</g><clipPath id="{u}r"><ellipse cx="560" cy="610" rx="250" ry="205"/></clipPath><g clip-path="url(#{u}r)">'+bust(608,820,2.0,'#ffffff',SK[2],HR[1],0)+'</g>'+book(590,880,.86,mid,ink)
    return o
ARTS={'call':(art_call,'0 440 794 470'),'tiles':(art_tiles,'40 470 714 423'),'shelf':(art_shelf,'0 640 794 470'),'bubble':(art_bubble,'0 410 794 470')}
def cover(cid,p,cl,small,big,date,logo,sub):
    bg,deep,mid,light,acc,pop,paper,ink=p; fs=min(118,int(640/max(map(_len,big)))); h=_svg(ARTS[cid][0](p,'c'+cid[0])); y=162
    h+=_t(58,58,deep,16,800,cl)+(f'<img src="{logo}" style="position:absolute;right:58px;top:56px;height:26px">' if logo else '')
    if small: h+=_t(60,112,deep,26,800,small,'letter-spacing:-.8px')
    h+=_t(55,y,ink,fs,400,'<br>'.join(big),'line-height:1.08;white-space:nowrap;letter-spacing:-1.5px',D)
    if cid=='shelf': return h+_t(60,y+fs*1.08*len(big)+16,ink,18,700,f'{sub} &nbsp;·&nbsp; {date}','letter-spacing:-.4px')
    return h+_t(60,1062,ink,17,800,sub,'letter-spacing:-.4px')+_t(534,1062,ink,17,800,date,'width:200px;text-align:right')
