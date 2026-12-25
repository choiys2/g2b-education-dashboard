"""ex.cjs 결과 → 편집되는 PPTX. python topptx.py <dir> <out.pptx> [글꼴]"""
import sys,json,glob,os
from pptx import Presentation
from pptx.util import Emu,Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE,MSO_CONNECTOR
from pptx.enum.text import PP_ALIGN,MSO_ANCHOR
from pptx.oxml.ns import qn
from lxml import etree
import itertools
from pptx.oxml.shapes.groupshape import CT_GroupShape
from pptx.shapes.shapetree import _BaseShapes
# 도형 번호를 이어서 매긴다. 기본값은 도형을 더할 때마다 한 쪽 전체를 다시 세어, 도형이 수천 개면 몇 분이 걸린다
NO=itertools.count(10); CT_GroupShape._next_shape_id=_BaseShapes._next_shape_id=property(lambda s:next(NO))
D,OUT=sys.argv[1:3]; FONT=sys.argv[3] if len(sys.argv)>3 else '맑은 고딕'
E=lambda v:Emu(int(round(v*9525))); FN={'go':FONT,'pen':'나눔손글씨 펜' if FONT!='NanumGothic' else 'Nanum Pen Script','my':'바탕' if FONT!='NanumGothic' else 'NanumMyeongjo'}
SC=.985
P=Presentation(); P.slide_width=E(794); P.slide_height=E(1123); BL=P.slide_layouts[6]
AL={'center':PP_ALIGN.CENTER,'right':PP_ALIGN.RIGHT,'end':PP_ALIGN.RIGHT,'justify':PP_ALIGN.LEFT}
rgb=lambda c:RGBColor(*[max(0,min(255,int(x))) for x in c])
def fl(sh,f,ln):
    if f: sh.fill.solid(); sh.fill.fore_color.rgb=rgb(f)
    else: sh.fill.background()
    if ln and ln[1]: sh.line.color.rgb=rgb(ln[1]); sh.line.width=Pt(max(.25,ln[0]*.75)); dash(sh.line,ln[2])
    else: sh.line.fill.background()
    st=sh._element.find(qn('p:style'))
    if st is not None: sh._element.remove(st)
def dash(l,d):
    if d in('dashed','dotted'):
        from pptx.enum.dml import MSO_LINE; l.dash_style=MSO_LINE.DASH if d=='dashed' else MSO_LINE.ROUND_DOT
def run(p,r):
    q=p.add_run(); q.text=r['s'].replace('\x0b',' '); f=q.font; f.size=Pt(round(r['z']*.75*SC*2)/2 if False else round(r['z']*.75*SC,1)); f.bold=bool(r['b'])
    if r.get('c'): f.color.rgb=rgb(r['c'])
    rp=q._r.get_or_add_rPr(); n=FN[r.get('f','go')]
    for t in('a:latin','a:ea','a:cs'):
        e=etree.SubElement(rp,qn(t)); e.set('typeface',n)
def fill(tf,ps,al,l=None):
    for i,rs in enumerate(ps):
        p=tf.paragraphs[0] if i==0 else tf.add_paragraph(); p.alignment=AL.get(al,PP_ALIGN.LEFT)
        if l: p.line_spacing=Pt(round(l*.75,1))
        for r in rs: run(p,r)
        if not rs: p.font.size=Pt(8)
def roomy(it):
    """왼쪽 정렬 한 줄이 상자보다 넉넉히 짧은가. 줄바꿈을 끄면 일부 프로그램이 글을 가운데로 옮기므로 이때는 켜 둔다"""
    if it['a'] in ('center','right','end'): return False
    return all(sum((1 if ord(c)>255 else .6)*q['z'] for q in ln for c in q['s'])*1.12<it['r'][2] for ln in it['p'])
def tb(s,x,y,w,h,ps,al,l,one,anchor=MSO_ANCHOR.TOP,nw=False):
    ps=[q for q in ps] 
    if not any(ps): return
    if one:
        g=60
        if al=='center': x-=g/2; w+=g
        elif al in('right','end'): x-=g; w+=g
        else: w+=g
    else: w+=5; 
    t=s.shapes.add_textbox(E(x),E(y),E(max(w,4)),E(max(h,4))); f=t.text_frame; f.margin_left=f.margin_right=f.margin_top=f.margin_bottom=0; f.word_wrap=not nw; f.vertical_anchor=anchor; fill(f,ps,al,l); return t
def ff(s,it):
    for g in ([it['g']] if it.get('f') else [[q] for q in it['g']]):
        g=[q for q in g if len(q['pts'])>1]
        if not g: continue
        b=None
        for q in g:
            pt=[(int(a*9525),int(c*9525)) for a,c in q['pts']]
            if b is None: b=s.shapes.build_freeform(*pt[0],scale=1.0)
            else: b.move_to(*pt[0])
            b.add_line_segments(pt[1:],close=q['cl'] or bool(it.get('f')))
        try: sh=b.convert_to_shape()
        except Exception: continue
        fl(sh,it.get('f'),it.get('ln'))
def cell_border(tc,c,w=.5):
    pr=tc.get_or_add_tcPr()
    for t in('a:lnL','a:lnR','a:lnT','a:lnB'):
        l=etree.SubElement(pr,qn(t)); l.set('w',str(int(w*12700))); sf=etree.SubElement(l,qn('a:solidFill')); k=etree.SubElement(sf,qn('a:srgbClr')); k.set('val','%02X%02X%02X'%tuple(int(v) for v in c))
def table(s,it):
    X,Y=it['X'],it['Y']; nr,nc=len(Y)-1,len(X)-1
    if nr<1 or nc<1: return
    g=s.shapes.add_table(nr,nc,E(X[0]),E(Y[0]),E(X[-1]-X[0]),E(Y[-1]-Y[0])); t=g.table
    tp=t._tbl.tblPr
    for a in('firstRow','bandRow'): tp.set(a,'0')
    sid=tp.find(qn('a:tableStyleId')); 
    if sid is not None: sid.text='{2D5ABB26-0587-4C30-8999-92F81FD0307C}'
    for i in range(nc): t.columns[i].width=E(X[i+1]-X[i])
    for i in range(nr): t.rows[i].height=E(Y[i+1]-Y[i])
    for c in it['cs']:
        if c['x1']<=c['x0'] or c['y1']<=c['y0']: continue
        ce=t.cell(c['y0'],c['x0'])
        if c['x1']-c['x0']>1 or c['y1']-c['y0']>1:
            try: ce.merge(t.cell(c['y1']-1,c['x1']-1))
            except Exception: pass
        ce.margin_left=ce.margin_right=E(min(c['pl'] or 5,8)-1.5); ce.margin_top=ce.margin_bottom=0; ce.vertical_anchor=MSO_ANCHOR.TOP if c['va']=='top' else MSO_ANCHOR.MIDDLE
        ps=c['p']
        if not any(ps): 
            ps=[[]]
        h=Y[c['y1']]-Y[c['y0']]
        fill(ce.text_frame,ps,c['a'],c['l'] if any(ps) else None)
        if not any(ps): ce.text_frame.paragraphs[0].font.size=Pt(6)
        for yy in range(c['y0'],c['y1']):
            for xx in range(c['x0'],c['x1']):
                k=t.cell(yy,xx)._tc; cell_border(k,c['bc'])
                pr=k.get_or_add_tcPr(); 
                if c['bg']: sf=etree.SubElement(pr,qn('a:solidFill')); q=etree.SubElement(sf,qn('a:srgbClr')); q.set('val','%02X%02X%02X'%tuple(int(v) for v in c['bg']))
                else: etree.SubElement(pr,qn('a:noFill'))
for f in sorted(glob.glob(D+'/*.json')):
    s=P.slides.add_slide(BL)
    for it in json.load(open(f)):
        t=it['t']; r=it.get('r')
        if t=='img':
            if it.get('f'): s.shapes.add_picture(f"{D}/{it.get('f')}",E(r[0]),E(r[1]),E(r[2]),E(r[3]))
        elif t in('box','el'):
            if r[2]<.4 or r[3]<.4: continue
            rad=it.get('rad',0); k=MSO_SHAPE.OVAL if t=='el' or (rad>=min(r[2],r[3])/2-.6 and abs(r[2]-r[3])<2 and rad>2) else MSO_SHAPE.ROUNDED_RECTANGLE if rad>1 else MSO_SHAPE.RECTANGLE
            sh=s.shapes.add_shape(k,E(r[0]),E(r[1]),E(r[2]),E(r[3]))
            if k==MSO_SHAPE.ROUNDED_RECTANGLE: sh.adjustments[0]=min(.5,rad/min(r[2],r[3]))
            fl(sh,it.get('f'),it.get('ln'))
        elif t=='ln':
            a=it['p']; c=s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT,E(a[0]),E(a[1]),E(a[2]),E(a[3])); 
            if it['c']: c.line.color.rgb=rgb(it['c'])
            c.line.width=Pt(max(.25,it['w']*.75)); dash(c.line,it['d'])
        elif t=='fr': ff(s,it)
        elif t=='tx': tb(s,r[0],r[1],r[2],r[3],it['p'],it['a'],it['l'],it['one'],nw=bool(it.get('nw')) and not roomy(it))
        elif t=='stx':
            q=tb(s,r[0],r[1],r[2],r[3],it['p'],it['a'],None,1,MSO_ANCHOR.MIDDLE)
            if q is not None and it.get('rot'):
                cx,cy=r[0]+r[2]/2,r[1]+r[3]/2; q.left,q.top,q.width,q.height=E(cx-90),E(cy-10),E(180),E(20); q.rotation=it['rot']
        elif t=='tbl': table(s,it)
P.save(OUT); print(OUT,len(P.slides),os.path.getsize(OUT)//1024,'KB')
