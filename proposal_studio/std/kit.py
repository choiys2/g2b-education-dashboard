"""비상 표준 제안서 양식(2024 교실혁명 제안서 기준) — 글·표·상자 부품. 사업 내용은 담지 않는다."""
import base64,re,html as H_
from pathlib import Path
A=str(Path(__file__).resolve().parent.parent/'assets')+'/'
IMG=[Path('img')]  # make.py 가 실행 폴더의 그림 폴더로 바꾼다
_c={}
def uri(p):
    if p not in _c:
        q=Path(p) if '/' in p else next((d/(p+e) for d in IMG for e in ('.jpg','.png') if (d/(p+e)).exists()),None)
        if q is None: raise SystemExit(f'그림 없음: {p} (실행 폴더 img/ 에 넣어 주세요)')
        _c[p]=f"data:image/{'png' if q.suffix=='.png' else 'jpeg'};base64,"+base64.b64encode(q.read_bytes()).decode()
    return _c[p]
V=uri(A+'logo_visang.png'); VS=uri(A+'logo_vivasam.jpg')
def md(s):
    s=str(s).replace('\n','<br>'); return re.sub(r'\*\*(.+?)\*\*',r'<b>\1</b>',s)
def li(items,c='dot'): return f'<ul class="{c}">'+''.join(f'<li>{md(x)}</li>' for x in items)+'</ul>'
def band(t): return f'<div class="band"><svg viewBox="0 0 716 32" preserveAspectRatio="none"><path d="M0 0H716V32H0Z" fill="url(#gb)"/><path d="M0 0H8L34 32H0Z" fill="#c9def0"/><path d="M12 32L24 8L36 32Z" fill="#7cc242"/><path d="M680 0H716V32Z" fill="#0f8fa3"/><path d="M680 0L716 32H700Z" fill="#0a6f86"/></svg><span>{md(t)}</span></div>'
def sub(t,r=''): return f'<div class="sub"><i></i><i></i><span>{md(t)}</span><em>{r}</em></div>'
def para(t): return f'<p class="para">{md(t)}</p>'
def lead(t):
    """쪽 머리 설명글. 이 쪽에서 다루는 것 → 어떻게 하는지 → 왜 그렇게 정했는지를 이어지는 2~3문장으로 쓴다(~합니다)"""
    return f'<p class="lead">{md(t)}</p>'
def gj(t):
    """'~합니다'를 개조식('~함')으로. 따옴표 안의 말은 그대로 둔다"""
    def f(s):
        s=re.sub(r'(듣|묻)습니다',lambda m:{'듣':'들음','묻':'물음'}[m[1]],s); s=s.replace('돕습니다','도움').replace('만듭니다','만듦').replace('습니다','음')
        for a,b in (('포함했음','포함함'),('했음','함'),('적었음','적음'),('따랐음','따름'),('넣었음','넣음'),('나타냈음','나타냄'),('나눴음','나눔'),('되었음','됨'),('왔음','옴'),('갖음','가짐'),('만들었음','만듦')): s=s.replace(a,b)
        return re.sub(r'([가-힣])니다',lambda m:chr(ord(m[1])-1) if (ord(m[1])-0xAC00)%28==17 else m[0],s)
    return ''.join(x if i%2 else f(x) for i,x in enumerate(re.split(r'("[^"]*"|“[^”]*”)',t))) if isinstance(t,str) else t
def note(t): return f'<p class="note">{md(t)}</p>'
def tbl(head,rows,w=None,c='navy',center=(),lab=0,merge=(),cls=''):
    """c: navy|gray|lite  lab: 앞에서 몇 칸을 회색 이름칸으로  merge: 같은 값 세로 병합할 열"""
    o=f'<table class="t {c} {cls}">'
    if w: o+='<colgroup>'+''.join(f'<col style="width:{x}%">' for x in w)+'</colgroup>'
    if head: o+='<thead><tr>'+''.join(f'<th>{md(h)}</th>' for h in head)+'</tr></thead>'
    o+='<tbody>'; n=len(rows); skip=set()
    for i,r in enumerate(rows):
        o+='<tr>'
        for j,x in enumerate(r):
            if (i,j) in skip: continue
            rs=1
            if j in merge and x!='':
                while i+rs<n and rows[i+rs][j]=='' : skip.add((i+rs,j)); rs+=1
            k=('lb ' if j<lab else '')+('c' if j in center or j<lab else '')
            o+=f'<td class="{k}"'+(f' rowspan="{rs}"' if rs>1 else '')+f'>{md(x)}</td>'
        o+='</tr>'
    return o+'</tbody></table>'
def ph(items,h=150,cols=None,cap='br'):
    n=cols or len(items)
    return f'<div class="ph" style="grid-template-columns:repeat({n},1fr)">'+''.join(f'<figure><img src="{uri(i)}" style="height:{h}px">'+(f'<figcaption>[{md(c)}]</figcaption>' if c else '')+'</figure>' for i,c in items)+'</div>'
def stamp(x=0,y=0,t='예 시'): return f'<div class="stamp" style="right:{x}px;top:{y}px">{t}</div>'
def key(lines): return f'<div class="key"><div class="kp"><b>Key</b><b>Point</b></div><svg width="34" height="34" viewBox="0 0 34 34" fill="none" stroke="#9aa4ad" stroke-width="2"><circle cx="17" cy="9" r="6"/><path d="M5 32c1-9 6-13 12-13s11 4 12 13M12 22l5 6 5-6"/></svg><div>'+''.join(f'<p>{md(x)}</p>' for x in lines)+'</div></div>'
def status(t,lines): return f'<div class="stat"><div>{t}</div><ul>'+''.join(f'<li>{md(x)}</li>' for x in lines)+'</ul></div>'
def sisa(lines,arrow=True): return (f'<svg class="dn" viewBox="0 0 120 26"><path d="M8 2C30 14 45 16 52 17L50 11L62 25L74 11L72 17C80 16 95 14 114 2C95 9 80 11 62 11S28 9 8 2Z" fill="#cfd4d9"/></svg>' if arrow else '')+'<div class="sisa"><b>시/사/점</b>'+''.join(f'<p>{md(x)}</p>' for x in lines)+'</div>'
def scope(rows,h=('사업범위','사업 추진 계획')):
    o=f'<div class="scope"><div class="sh"><span>{h[0]}</span><span>{h[1]}</span></div>'
    for l,it in rows: o+=f'<div class="sr"><div class="sl"><i></i>{md(l)}<i></i></div><ul>'+''.join(f'<li>{md(x)}</li>' for x in it)+'</ul></div>'
    return o+'</div>'
def cards4(cs):
    o='<div class="c4">'
    for i,(t,p,a,box) in enumerate(cs): o+=f'<div><h4><em>{i+1:02d}</em>{t}</h4><div class="pill">{p}</div>{li(a)}<div class="bx">{box}</div></div>'
    return o+'</div>'
def pairs(rows):
    return '<div class="pairs">'+''.join(f'<div class="pr"><div><h5 class="g">{a}</h5>{li(x,"sq")}</div><div><h5 class="b">{b}</h5>{li(y,"sq")}</div></div>' for a,x,b,y in rows)+'</div>'
def hexes(title,hs,cards):
    s=f'<div class="ht"><i></i><i></i>{title}<i></i><i></i></div><svg viewBox="0 0 700 150" class="hx">'
    n=len(hs); st=700/n
    for i,(a,b) in enumerate(hs):
        x=st*(i+.5)
        if i: s+=f'<path d="M{x-st+62} 75H{x-62}" stroke="#0067b1" stroke-width="2"/><circle cx="{x-st/2}" cy="75" r="4.5" fill="#0067b1"/>'
    for i,(a,b) in enumerate(hs):
        x=st*(i+.5); s+=f'<path d="M{x} 8L{x+58} 41V109L{x} 142L{x-58} 109V41Z" fill="#fff" stroke="#0067b1" stroke-width="8"/><text x="{x}" y="50" class="hn">{i+1}</text><path d="M{x-9} 56h18" stroke="#333"/><text x="{x}" y="82" class="hl">{a}</text><text x="{x}" y="102" class="hl">{b}</text>'
    s+='</svg><div class="tabc">'+''.join(f'<div><h5>{t}</h5>{li(l)}</div>' for t,l in cards)+'</div>'
    return s
def circ(rows):
    return '<div class="circ">'+''.join(f'<div class="cr"><div class="ci"><b>{md(a)}</b></div><i></i><div class="cb">{li(l)}</div></div>' for a,l in rows)+'</div>'
def chev(ts,cols=None):
    C=['#bcd4ec','#5d9bd5','#1c3f74','#11213d','#0a7fc0']
    o=f'<div class="chev" style="grid-template-columns:repeat({len(ts)},1fr)">'
    for i,(t,l) in enumerate(ts): o+=f'<div><h5 style="background:{(cols or C)[i]};color:{"#1c2f4a" if i==0 and not cols else "#fff"}">{t}</h5><div>{li(l,"no")}</div></div>'
    return o+'</div>'
def vchev(head,rows,w):
    C=['#eaeef3','#d5e2f0','#a9c4e2','#6f9bcc','#33598f','#1b3a68','#1b3a68']
    o='<table class="t gray vch"><colgroup>'+''.join(f'<col style="width:{x}%">' for x in w)+'</colgroup><thead><tr>'+''.join(f'<th>{h}</th>' for h in head)+'</tr></thead><tbody>'
    n=len(rows)
    for i,r in enumerate(rows):
        c=C[i if n>4 else i+1]; nx=C[(i if n>4 else i+1)+1]
        fg='#1c2f4a' if (i if n>4 else i+1)<3 else '#fff'
        o+=f'<tr><td class="vc"><div style="background:{c};color:{fg};--n:{nx}">{md(r[0])}</div></td>'+''.join(f'<td class="{"c" if j==0 and not isinstance(x,list) else ""}">{md(x) if not isinstance(x,list) else li(x)}</td>' for j,x in enumerate(r[1:]))+'</tr>'
    return o+'</tbody></table>'
def flow(cells): return '<div class="flow">'+''.join(f'<div><h6>{i+1}</h6>{li(c)}</div>' for i,c in enumerate(cells))+'</div>'
def sheet(rows):
    """프로그램 구성안: [(이름, html)] 또는 [(이름,값,이름,값[,꼬리표])]"""
    o='<table class="sheet"><colgroup><col style="width:12.5%"><col style="width:37%"><col style="width:13%"><col></colgroup>'
    for r in rows:
        if len(r)==1: o+=f'<tr><td class="hd" colspan="4">{r[0]}</td></tr>'
        elif len(r)==2: o+=f'<tr><th>{md(r[0])}</th><td colspan="3">{r[1]}</td></tr>'
        elif len(r)==3: o+=f'<tr><th>{md(r[0])}</th><td colspan="3" class="nm">{r[1]}<em>{r[2]}</em></td></tr>'
        else: o+=f'<tr><th>{r[0]}</th><td class="c">{r[1]}</td><th>{r[2]}</th><td class="c">{r[3]}</td></tr>'
    return o+'</table>'
def exam(h,t='평가 문항'): return f'<div class="rel" style="border:1.500px solid #333;padding:11px 16px 12px;background:#fff;margin:12px 2px 4px"><div style="position:absolute;left:14px;top:-10px;background:#333;color:#fff;font-size:11.500px;padding:2px 12px">{t}</div><div style="font-size:13px;line-height:1.62;padding-top:5px">{h}</div></div>'
def form(n,t,*b): return f'<div class="rel" style="border:1.500px solid #333;padding:14px 18px 12px;background:#fff;margin-top:4px"><div style="position:absolute;left:0;top:0;background:#17305a;color:#fff;font-size:12px;padding:3px 14px">서식 {n}</div><div style="text-align:center;font-size:18px;font-weight:800;margin:6px 0 10px">{t}</div>'+''.join(b)+'</div>'
from .figs import counted as _ct
for _n in 'pairs hexes circ chev vchev flow cards4'.split(): globals()[_n]=_ct(globals()[_n])
def page(ch,sec,sb,*body,lim=1):
    return dict(k='c',ch=ch,sec=sec,sb=sb,body=''.join(body))
HEXG='<svg class="art" viewBox="0 0 794 130"><defs><linearGradient id="h1" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#8fc3e8"/><stop offset="1" stop-color="#1f74b5"/></linearGradient><linearGradient id="ln" x1="0" x2="1"><stop offset="0" stop-color="#0a7fc0" stop-opacity="0"/><stop offset="1" stop-color="#0a83c2"/></linearGradient><linearGradient id="gb" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="#2b4a78"/><stop offset="1" stop-color="#1b2f55"/></linearGradient></defs><path d="M8 95V42L130 60L150 95Z" fill="#ececec"/><path d="M8 0H158L118 52L74 28Z" fill="#8bd24a"/><path d="M8 0H104L74 28L8 62Z" fill="#3fae49"/><path d="M104 0H158L118 52L92 38Z" fill="#a6de63"/><path d="M74 26L107 43V78L74 95L41 78V43Z" fill="url(#h1)"/><path d="M74 26L107 43L74 60L41 43Z" fill="#a9d3f0" opacity=".75"/><path d="M74 60V95L41 78V43Z" fill="#2a80bf" opacity=".45"/><path d="M110 95.500H794" stroke="url(#ln)" stroke-width="2.500"/><g stroke="#dcdcdc" fill="none"><path d="M640 18L668 40L700 14L735 50L772 30M668 40L690 66L735 50L752 84M640 18L622 44L668 40"/></g><g fill="#fff" stroke="#d3d3d3" stroke-width="2"><circle cx="722" cy="20" r="9"/><circle cx="690" cy="52" r="12"/><circle cx="737" cy="50" r="13"/><circle cx="776" cy="52" r="9"/><circle cx="668" cy="40" r="5"/><circle cx="640" cy="18" r="4"/><circle cx="700" cy="14" r="4"/><circle cx="622" cy="44" r="4"/><circle cx="700" cy="118" r="6"/><circle cx="752" cy="112" r="4"/></g><g fill="none" stroke="#c4c4c4" stroke-width="1.600"><path d="M685 55l5-7 5 7zM731 46h12v8h-12zM772 52h8M776 48v8M719 20h6"/></g></svg>'
ROM=['Ⅰ','Ⅱ','Ⅲ','Ⅳ','Ⅴ','Ⅵ']
CSS=r'''
@page{size:210mm 297mm;margin:0}*{box-sizing:border-box;margin:0;padding:0}
@font-face{font-family:Cir;src:local('Noto Sans CJK KR'),local('WenQuanYi Zen Hei');size-adjust:90%;unicode-range:U+2460-2473}
body{font-family:Cir,'Nanum Gothic',sans-serif;color:#222;font-size:13px;line-height:1.45;-webkit-print-color-adjust:exact;word-break:keep-all;overflow-wrap:anywhere}
.pg{width:794px;height:1122.5px;position:relative;overflow:hidden;background:#fff;page-break-after:always;--k:1}
.art{position:absolute;left:0;top:0;width:794px;height:130px}
.rn{position:absolute;left:41px;top:42px;width:66px;text-align:center;color:#fff;font:34px/36px 'Nanum Myeongjo',serif}
.ct{position:absolute;left:120px;top:42px;font-size:24px;font-weight:700;color:#3a3a3a;letter-spacing:-.5px}
.rb{position:absolute;right:14px;top:78px;height:29px;padding:0 20px;border-radius:9px;background:#0a83c2;color:#fff;font-size:11.5px;font-weight:700;line-height:29px;letter-spacing:-.4px}
.bd{position:absolute;left:39px;right:39px;top:113px;height:966px}
.sec{font-size:18px;font-weight:700;color:#4a4a4a;margin-bottom:7px}.sb{font-size:15.5px;color:#222;margin-bottom:8px;font-weight:700}
.lead{font-size:13.300px;line-height:1.58;margin-bottom:11px;letter-spacing:-.25px;color:#222;word-break:keep-all;text-wrap:pretty}
.para{font-size:13.3px;line-height:1.5;margin-bottom:10px;letter-spacing:-.25px}
.note{font-size:11.3px;color:#555;margin-top:6px;line-height:1.45}
.band{position:relative;height:32px;margin:3px 0 calc(9px*var(--k))}.band svg{position:absolute;width:100%;height:100%}.band span{position:absolute;left:46px;top:6px;color:#fff;font-weight:700;font-size:14.3px;letter-spacing:-.2px}
.sub{display:flex;align-items:center;margin:calc(9px*var(--k)) 0 calc(6px*var(--k));font-weight:700;font-size:13.6px;padding-left:6px}.sub i{width:13px;height:13px;border-radius:50%;background:#7fd0ee;margin-right:-4px}.sub i+i{background:#0a7fc0;margin-right:7px}.sub em{margin-left:auto;font-style:normal;font-size:11px;font-weight:400;color:#555}
table{border-collapse:collapse;width:100%}
.t{font-size:12px;line-height:1.42;table-layout:fixed}.t td,.t th{border:1px solid #8d949c;padding:calc(4.2px*var(--k)) 7px;vertical-align:middle}.t th{font-weight:700}
.navy th{background:#11213d;color:#fff;border-color:#4d5a72}.gray th{background:#c9cacc;color:#222}.lite th{background:#a5d6da;color:#1d3b40}.dark th{background:#6d6e71;color:#fff}
.t td.c{text-align:center}.t td.lb{background:#ececec;font-weight:700}.hl td{background:#fff}
.dash td{border-style:dotted;border-width:1.5px}.nv td.lb{background:#17305a;color:#fff;border-color:#51658a}
.sm{font-size:11.2px}.sm td,.sm th{padding:calc(3px*var(--k)) 5px}
ul{list-style:none}.dot li{padding-left:11px;position:relative}.dot li:before{content:'·';position:absolute;left:2px;font-weight:900}.sq li{padding-left:13px;position:relative}.sq li:before{content:'';position:absolute;left:1px;top:.55em;width:5px;height:5px;background:#444}.no li{padding:1px 0}
.ph{display:grid;gap:calc(7px*var(--k)) 12px;margin:calc(4px*var(--k)) 0}.ph img{width:100%;object-fit:cover;display:block}.ph figcaption{text-align:center;font-size:12px;margin-top:4px}
.stamp{position:absolute;border:4px double #b5524a;color:#b5524a;font-weight:800;font-size:19px;padding:2px 14px;transform:rotate(18deg);background:rgba(255,255,255,.75);letter-spacing:3px;z-index:5}
.key{background:#efefef;border-radius:3px 14px 0 14px;display:flex;align-items:center;gap:20px;padding:11px 16px 11px 112px;position:relative;margin:calc(8px*var(--k)) 0 calc(10px*var(--k));min-height:74px}.kp{position:absolute;left:14px;top:-7px;background:#0b2a63;color:#fff;border-radius:6px;padding:5px 10px 7px;line-height:1.1;font-size:15px;box-shadow:-5px 5px 0 #b9d7ee}.kp:after{content:'';position:absolute;right:10px;bottom:-11px;border:6px solid transparent;border-top-color:#0b2a63}.kp b{display:block;font-weight:400}.kp b+b{padding-left:14px}.key>svg{display:none}.key p{font-size:13px;line-height:1.65}
.stat{display:flex;border:3px solid #0a83c2;margin-top:calc(10px*var(--k));background:#fff}.stat>div{background:#b7d8ef;width:132px;display:flex;align-items:center;justify-content:center;font-size:17px;color:#24415d;letter-spacing:1px}.stat ul{flex:1;padding:8px 14px}.stat li{padding-left:19px;position:relative;font-size:12.3px;margin:2px 0}.stat li:before{content:'☑';position:absolute;left:0;color:#5f7f9b}
.dn{display:block;width:120px;height:26px;margin:6px auto 0}
.sisa{border-top:3px solid #0067b1;border-bottom:3px solid #0067b1;background:#ececec;padding:21px 32px 10px;position:relative;margin-top:21px}.sisa>b{position:absolute;top:-17px;left:50%;transform:translateX(-50%);background:#0067b1;color:#fff;border-radius:16px;padding:3px 28px;font-size:17px;letter-spacing:2px;font-weight:400}.sisa p{background:#9fcdf0;text-align:center;margin:calc(6px*var(--k)) 0;padding:calc(6px*var(--k)) 10px;font-size:13.2px;font-weight:700;color:#16324d}
.scope{background:#e9effa;padding:0 14px 12px;position:relative;margin-top:4px;clip-path:polygon(0 0,100% 0,100% 100%,26px 100%,0 calc(100% - 26px))}.sh{display:flex;gap:26px;margin:0 -8px 12px}.sh span{background:#77787b;color:#fff;border-radius:9px 9px 0 0;text-align:center;padding:5px;font-size:13px;flex:1}.sh span:first-child{flex:0 0 138px}
.sr{display:flex;gap:28px;margin-bottom:calc(10px*var(--k))}.sl{width:124px;flex:none;background:#fff;border:2px solid #222;display:flex;align-items:center;justify-content:center;text-align:center;font-weight:700;font-size:14px;position:relative;line-height:1.35}.sl i{position:absolute;width:17px;height:1px;background:#222;transform:rotate(45deg);left:0;top:8px}.sl i:last-child{left:auto;right:0;top:auto;bottom:8px}.sr ul{flex:1;background:#fff;padding:calc(8px*var(--k)) 14px}.sr li{padding-left:22px;position:relative;font-size:12.6px;margin:calc(3px*var(--k)) 0}.sr li:before{content:'☑';position:absolute;left:1px;color:#4b77a8}
.c4{display:grid;grid-template-columns:1fr 1fr;gap:6px 12px;margin-top:4px}.c4>div{border:2px solid #8fc7e8;padding:0 11px 10px}.c4 h4{background:#12aee6;color:#fff;margin:0 -13px calc(9px*var(--k));text-align:center;font-size:14.5px;padding:7px 0;position:relative;text-shadow:0 1px 1px #0878a0}.c4 em{position:absolute;left:12px;top:-6px;font-style:normal;font-size:23px;font-weight:400;background:#12aee6;border-radius:50%;width:38px;height:38px;line-height:38px;opacity:.95;color:#c9f0ff}.pill{background:#0a83c2;color:#fff;border-radius:16px;text-align:center;font-weight:700;padding:5px;margin-bottom:calc(8px*var(--k));font-size:12.8px}.c4 .dot{font-size:13px;margin-bottom:calc(8px*var(--k))}.bx{background:#eaf1fa;padding:calc(8px*var(--k)) 10px;font-size:11.8px}
.pairs{margin-top:6px}.pr{display:grid;grid-template-columns:1fr 1fr;border:1px solid #777;margin-bottom:calc(11px*var(--k))}.pr>div{padding:5px}.pr>div+div{border-left:1px solid #777}.pr h5{color:#fff;text-align:center;font-size:13.4px;padding:9px 4px;border:1px solid #fff;outline:1px solid #888}.g{background:#6d6e71}.b{background:#4f7ea3}.pr ul{padding:calc(9px*var(--k)) 12px;font-size:12.4px}
.ht{text-align:center;font-size:21px;color:#1a3f7a;margin:calc(8px*var(--k)) 0 4px;font-weight:700}.ht i{display:inline-block;width:12px;height:14px;border-radius:6px;background:#0b3d91;margin:0 -2px}.ht i:nth-of-type(odd){background:#8fb4e2;margin-left:16px}.ht i:nth-of-type(2){margin-right:16px}
.hx{width:100%;display:block}.hn{font-size:19px;text-anchor:middle;fill:#333}.hl{font-size:13.500px;font-weight:700;text-anchor:middle;fill:#3c4a5a}
.tabc{display:grid;grid-template-columns:1fr 1fr;gap:calc(12px*var(--k)) 24px;margin-top:8px}.tabc h5{background:#0a83c2;color:#fff;width:82%;margin:0 auto;border-radius:6px 6px 0 0;text-align:center;font-size:13px;padding:6px}.tabc ul{border:1.5px solid #0a83c2;background:#ececec;padding:calc(9px*var(--k)) 11px;font-size:12.2px}
.cr{display:flex;align-items:center;margin:calc(9px*var(--k)) 0}.ci{width:84px;height:84px;border-radius:50%;border:3.5px solid #12665c;display:flex;align-items:center;justify-content:center;text-align:center;font-size:16px;color:#2a6d9c;line-height:1.35;flex:none}.cr>i{width:30px;height:1.500px;background:#5c93b4;position:relative}.cr>i:after{content:'';position:absolute;right:0;top:-34px;width:3px;height:68px;background:#12665c}.cb{flex:1;border:1px solid #777;border-radius:7px;padding:calc(9px*var(--k)) 18px;font-size:12.6px}
.chev{display:grid;gap:5px;margin:4px 0 calc(8px*var(--k))}.chev h5{clip-path:polygon(0 0,calc(100% - 13px) 0,100% 50%,calc(100% - 13px) 100%,0 100%,13px 50%);text-align:center;padding:8px 14px;font-size:13px}.chev>div:first-child h5{clip-path:polygon(0 0,calc(100% - 13px) 0,100% 50%,calc(100% - 13px) 100%,0 100%)}.chev>div>div{border:1px solid #999;margin-top:3px;padding:calc(7px*var(--k)) 13px;font-size:12px}
.vch td.vc{padding:0 0 0 0;border:0;height:1px}.vch td.vc div{height:100%;min-height:70px;display:flex;align-items:center;justify-content:center;text-align:center;font-weight:700;position:relative;margin:0 10px;font-size:13px}.vch td.vc div:after{content:'';position:absolute;left:0;bottom:-14px;width:100%;height:14px;background:inherit;clip-path:polygon(0 0,100% 0,50% 100%);z-index:2}
.flow{display:grid;grid-template-columns:repeat(4,1fr);gap:4px}.flow>div{border:1px solid #9aa5b1;border-radius:4px;padding-bottom:6px;font-size:11.4px}.flow h6{background:#0a6cb5;color:#fff;text-align:center;font-size:13px;margin:5px 0 5px;border-left:4px solid #cfe6f7}.flow ul{padding:0 6px}
.sheet{font-size:12px;line-height:1.45;table-layout:fixed;border-bottom:1.5px solid #888}.sheet th{background:#11213d;color:#fff;font-weight:400;border:1px solid #4d5a72;padding:4px;font-size:12px}.sheet>tbody>tr>td{border-top:1.5px solid #9b9b9b;border-bottom:1.5px solid #9b9b9b;padding:calc(5px*var(--k)) 9px}.sheet .nm{font-size:13.2px;font-weight:700;position:relative}.sheet .nm em{position:absolute;right:3px;top:3px;bottom:3px;background:#2fae4a;color:#fff;font-style:normal;font-size:12px;border-radius:4px;padding:3px 10px;display:flex;align-items:center}.sheet td.c{text-align:center}.sheet .hd{background:#11213d;color:#fff;font-weight:700;padding:5px 12px!important}
.sheet .t{font-size:11.4px;line-height:1.38}.sheet .t td,.sheet .t th{padding:calc(2.700px*var(--k)) 5px;border:1px solid #a9adb2}.sheet .t th{background:#d9dbde;color:#222;font-weight:700}
.box{border:1.300px solid #666;padding:calc(8px*var(--k)) 13px;font-size:12.200px;line-height:1.55;background:#fff}.box2{background:#f3f3f3;padding:calc(7px*var(--k)) 12px;line-height:1.55}
.ft{position:absolute;left:14px;right:14px;top:1088px;border-top:1.500px solid #cfcfcf}.ft:before{content:'';position:absolute;left:324px;top:-3px;width:102px;height:5px;background:#6d6e71}.ft b{position:absolute;left:12px;top:8px;font-size:11px;color:#26496f}.ft span{position:absolute;left:0;right:0;top:7px;text-align:center;font-size:12px}.ft img{position:absolute;right:10px;top:4px;height:19px}
.rel{position:relative}
'''
