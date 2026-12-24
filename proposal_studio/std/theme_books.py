"""비상 교재 표지의 구성 문법을 옮긴 표지 4종. 원본 그림은 쓰지 않고 틀·격자·그림 창·굵은 제목의 관계만 가져온다.
box 입체 상자(세로 제목) · folio 둥근 종이철(검은 격자) · lid 열린 뚜껑(연결선과 마디) · planes 겹친 판(기울기 색)"""
D="font-family:'Black Han Sans','Noto Sans KR',sans-serif;"; S="font-family:'Noto Sans KR','Nanum Gothic',sans-serif;"
def _t(x,y,c,s,w,t,ex='',f=S): return f'<div style="position:absolute;left:{x}px;top:{y}px;color:{c};font-size:{s}px;font-weight:{w};{f}{ex}">{t}</div>'
def _lum(h): return sum(w*(v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4) for w,v in zip((.2126,.7152,.0722),(int(h[i:i+2],16)/255 for i in (1,3,5))))
def _len(x): return max(1,len(x)-.62*x.count(' '))
def _logo(l,c,y=1042): return f'<img src="{l}" style="position:absolute;left:0;right:0;margin:auto;top:{y}px;height:26px;filter:{"brightness(0) invert(1)" if c=="#ffffff" else "brightness(0)"}">' if l else ''
def _win(art,p,u,x,y,w,h,vb): return f'<svg x="{x}" y="{y}" width="{w}" height="{h}" viewBox="{vb}" preserveAspectRatio="xMidYMid slice">{art(p,u)}</svg>'
def _svg(b): return f'<svg style="position:absolute;inset:0" width="794" height="1122.500" viewBox="0 0 794 1122.500">{b}</svg>'
def cover(cid,p,on,arts,scene,cl,small,big,date,logo,sub,chs=()):
    bg,deep,mid,light,acc,pop,paper,ink=p; bg=mid if bg=='#ffffff' else bg; K='#141414'; U=cid[:2]+bg[1:]; R='ⅠⅡⅢⅣⅤⅥ'; art,vb=arts[scene]
    node=lambda x,y,c=K,f='#fff',r=7: f'<circle cx="{x}" cy="{y}" r="{r}" fill="{f}" stroke="{c}" stroke-width="3"/>'
    if cid=='box':
        one=' '.join(big); n=_len(one); vert=n<=11.5
        o=f'<rect width="794" height="1122.500" fill="{bg}"/><path d="M84 92L176 0H794L712 92z" fill="{light}"/><path d="M712 92L794 0V900L712 986z" fill="{light}" /><path d="M712 92L794 0V900L712 986z" fill="{bg}" opacity=".18"/><rect x="84" y="92" width="628" height="894" fill="#fff" stroke="{K}" stroke-width="2"/><path d="M712 92L794 0M712 986L794 900M84 92L176 0" stroke="{K}" stroke-width="1.600"/>'
        o+=f'<g stroke="{K}" stroke-width="1.300" fill="none"><path d="M226 92V986M226 906H712M84 906H226M664 92V986M290 170L226 92M664 170L712 92M290 640L226 706H712M290 170V640"/></g>'+_win(art,p,U,290,170,374,470,vb)+f'<rect x="290" y="170" width="374" height="470" fill="none" stroke="{K}" stroke-width="2"/>'+node(712,92)+node(226,906)+node(664,906)
        h=_svg(o); fs=min(116,int(772/n)) if vert else min(74,int(410/max(map(_len,big))))
        if vert: h+=f'<div style="position:absolute;left:84px;top:112px;width:142px;text-align:center;color:{K};font-size:{fs}px;line-height:1;{D}">'+''.join(f'<div style="height:{fs*.38:.0f}px"></div>' if c==' ' else f'<div style="height:{fs}px">{c}</div>' for c in one)+'</div>'
        else: h+=_t(246,726,K,fs,400,'<br>'.join(big),'line-height:1.08;white-space:nowrap',D)
        y=730 if vert else 726+fs*1.08*len(big)+10
        if small: h+=_t(248,y,K,27 if vert else 18,900,small,'letter-spacing:-1px;width:404px;line-height:1.3')
        if vert: h+=_t(248,y+48,bg if bg!='#ffffff' else mid,20,800,sub,'letter-spacing:-.5px')
        if vert and chs: h+=_t(248,y+92,'#555',14,700,' &nbsp;·&nbsp; '.join(chs[:4]),'width:404px;letter-spacing:-.4px;line-height:1.6')
        h+=_t(248,926,K,16,700,cl)+_t(500,926,K,16,700,date,'width:148px;text-align:right')
        return h+(_logo(logo,'#ffffff') or _t(0,1036,'#ffffff',19,800,'제 안 서' if vert else sub,'width:794px;text-align:center'))
    if cid=='folio':
        c='#ffffff' if _lum(bg)<.15 else K; fs=min(118,int(600/max(map(_len,big)))); ty=150+(34 if small else 0); gy=int(max(430,ty+fs*1.08*len(big)+46))
        o=f'<rect width="794" height="1122.500" fill="#fff"/><path d="M-4 78H616Q738 78 738 200V1130H-4z" fill="{bg}" stroke="{K}" stroke-width="3.500"/><path d="M0 1010H794M738 200V1122" stroke="{K}" stroke-width="3.500"/><g stroke="{K}" stroke-width="1.500" fill="none"><path d="M270 {gy}V1010M74 {gy}V1010"/><path d="M74 {gy}H738M270 {gy+62}H738" stroke-dasharray="5 4"/></g>'
        o+=_win(art,p,U,270,gy+62,466,948-gy,vb)+f'<rect x="270" y="{gy+62}" width="466" height="{948-gy}" fill="none" stroke="{K}" stroke-width="2.500"/>'+node(738,1010)+node(270,gy,r=5)+node(74,gy,r=5)+f'<rect x="74" y="64" width="148" height="29" rx="14.500" fill="{K}"/>'
        h=_svg(o)+_t(74,68,'#fff',13.5,700,cl,'width:148px;text-align:center')
        if small: h+=_t(76,124,c,24,800,small,'letter-spacing:-.8px')
        h+=_t(72,ty,c,fs,400,'<br>'.join(big),'line-height:1.08;white-space:nowrap;letter-spacing:-1px',D)+_t(288,gy+17,c,19,800,sub,'letter-spacing:-.5px;width:432px;text-align:right')
        h+=_t(92,956,c,16,800,date)+f'<div style="position:absolute;left:92px;top:{gy+18}px;color:{c};font-size:15px;line-height:1.7;font-weight:700;{S}">'+(''.join(f'<div style="margin-bottom:9px"><b style="display:inline-block;width:24px">{R[i]}</b>{x}</div>' for i,x in enumerate(chs[:6])) or '제안서')+'</div>'
        return h+_logo(logo,'#ffffff' if on=='#ffffff' else K,1052)
    if cid=='lid':
        c=on; fs=min(112,int(560/max(map(_len,big)))); x,y,w,h_=64,470,470,520; a2=acc if acc!=bg else pop
        o=f'<rect width="794" height="1122.500" fill="{bg}"/><path d="M{x} {y}L{x+92} {y-74}H{x+w+92}L{x+w} {y}z" fill="{a2}"/><path d="M{x+w} {y}L{x+w+92} {y-74}V{y+h_-74}L{x+w} {y+h_}z" fill="{mix(a2,"#000000",.2)}"/><g fill="none" stroke="{a2}" stroke-width="4"><path d="M{x+92} {y-74}V0M{x+w+92} {y-74}H794M{x+w+92} {y+h_-74}V1130M{x} {y+h_}V1130"/><path d="M{x+w+92} {y+90}h56M{x+w+92} {y+210}h56M{x+w+92} {y+330}h56" stroke-width="2.500"/></g>'
        o+=_win(art,p,U,x,y,w,h_,vb)+f'<rect x="{x}" y="{y}" width="{w}" height="{h_}" fill="none" stroke="{a2}" stroke-width="5"/>'+''.join(node(*q,a2,bg) for q in ((x+92,y-74),(x+w+92,y-74),(x+w+92,y+h_-74),(x,y+h_)))+''.join(node(x+w+92,y+k,a2,a2,5) for k in (90,210,330))
        h=_svg(o); r=f'width:560px;text-align:right'
        if small: h+=_t(170,74,c,25,800,small,r+';letter-spacing:-.8px')
        h+=_t(170,126,c,fs,400,'<br>'.join(big),r+';line-height:1.08;white-space:nowrap;letter-spacing:-1px',D)
        for k,(a,b) in zip((90,210,330),(('발주',cl),('구분',sub.split('(')[0].strip() or '제안서'),('제출',date))): h+=_t(x+w+102,y+k+8,c,12.5,700,a)+_t(x+w+102,y+k+27,c,15.5,900,b,'width:130px;line-height:1.3;letter-spacing:-.5px')
        return h+_logo(logo,c)
    # planes
    c=on; fs=min(132,int(640/max(map(_len,big)))); g=[(66,150,96),(186,150,128),(330,150,404)]
    o=f'<defs><linearGradient id="{U}1" x1="0" y1="0" x2="1" y2=".7"><stop offset=".05" stop-color="{mix(mid,deep,.25)}"/><stop offset="1" stop-color="{acc}"/></linearGradient><linearGradient id="{U}2" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{acc}"/><stop offset="1" stop-color="{mix(mid,deep,.2)}"/></linearGradient><filter id="{U}s" x="-10%" y="-10%" width="125%" height="125%"><feDropShadow dx="-7" dy="12" stdDeviation="10" flood-color="{ink}" flood-opacity=".33"/></filter></defs><rect width="794" height="1122.500" fill="{bg}"/>'
    for i,(x,y,w) in enumerate(g): o+=f'<path d="M{x} {y}L{x+w} {y+w*.62:.0f}V{y+w*.62+318:.0f}L{x} {y+318}z" fill="url(#{U}{1 if i!=1 else 2})" filter="url(#{U}s)"/>'+''.join(f'<path d="M{x} {y+k*18}L{x+w} {y+w*.62+k*18:.0f}" stroke="#fff" stroke-width=".8" opacity=".2"/>' for k in range(1,18))
    h=_svg(o)+f'<div style="position:absolute;left:392px;top:330px;transform:skewY(31.800deg);transform-origin:0 0;color:#fff;{S}font-size:19px;font-weight:800;line-height:1.7;letter-spacing:-.5px">{cl}<br>{sub}<br>{date}</div>'
    y=1000-fs*1.06*len(big)
    if small: h+=_t(62,y-46,c,27,800,small,'letter-spacing:-.8px')
    h+=_t(58,y,c,fs,400,'<br>'.join(big),'line-height:1.06;white-space:nowrap;letter-spacing:-1.5px',D)
    return h+_logo(logo,c,1050)
def mix(a,b,k):
    A,B=[[int(x[i:i+2],16) for i in (1,3,5)] for x in (a,b)]; return '#'+''.join(f'{round(p+(q-p)*k):02x}' for p,q in zip(A,B))
NAMES={'box':'입체 상자와 세로 제목','folio':'둥근 종이철과 격자','lid':'열린 뚜껑과 그림 창','planes':'겹친 판'}
T_=lambda name,src,main,acc,third,pal,**k: dict(name=name,src=src,main=main,acc=acc,third=third,pal=pal,**k)
THEMES={
 'bk_teal':T_('교재 청록·남색','비상 고등 자습서&평가문제집 표지 색감',(272,.95),(190,1.1),(60,1.1),['#46b4ae','#1d2756','#3c50a0','#cfeeec','#f5a21b','#ff7352','#ffffff','#141a33']),
 'bk_amber':T_('교재 호박·청록','비상 고등 자습서 표지 색감',(196,.85),(75,1.25),(35,1.2),['#f3a116','#0f3d42','#1f8088','#fde6b8','#38a89d','#e8542f','#fffaf0','#0f2a2e']),
 'bk_kraft':T_('교재 갈색 종이·보라','비상 기출문제집 표지 색감',(308,.9),(182,1.1),(60,1),['#aa8c78','#32124a','#64328c','#e9ddd2','#00a591','#f4d35e','#fbf7f2','#24102f']),
 'bk_lime':T_('교재 연두·주황','비상 중학 평가문제집 표지 색감',(146,.85),(50,1.3),(255,1),['#98c814','#17401f','#2f7d3a','#e6f4bd','#e65a00','#fff3d6','#fcfff4','#12300f']),
 'bk_indigo':T_('교재 남보라·노랑','비상 중학 국어 자습서 표지 색감',(274,1.05),(92,1.2),(8,1),['#3c50a8','#141a48','#5a6cc8','#d9def4','#f7d020','#ff86a8','#f8f9ff','#10143a']),
 'bk_red':T_('교재 빨강·연보라','비상 중학 수학 자습서 표지 색감',(300,.8),(22,1.25),(245,1),['#e61e32','#38235c','#8c78b4','#f3dfe6','#7cc142','#64bef0','#fffafb','#24163c'],warn='#1d4e89')}
