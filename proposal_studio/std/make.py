"""표준 양식으로 한 권을 엮는다. 사용: python -m proposal_studio.std.make <실행폴더> [--pptx]
실행 폴더: book.json(사업 정보) + *.py(장마다 PG=[page(...)]) + img/ . 결과: out/book.html·book.pdf·book.pptx
제안 내용·사진·증빙은 반드시 비공개 실행 폴더에만 둔다."""
import sys,json,importlib.util,subprocess,os,shutil
from pathlib import Path
from . import kit
from .kit import *
from .cover import ART
HERE=Path(__file__).resolve().parent
RL=['I','II','III','IV','V','VI','VII','VIII']
def load(run,name):
    sp=importlib.util.spec_from_file_location('book_'+name,run/(name+'.py')); m=importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m.PG
def build(run):
    cf=json.loads((run/'book.json').read_text()); CL,PROJ,TITLE,DATE,CH,LOOK=[cf.get(k) for k in ('client','project','title','date','chapters','look')]; LOOK=LOOK or {}
    kit.IMG[:]=[run/'img']; sys.path.insert(0,str(run))
    P=[p for m in cf['modules'] for p in load(run,m)]
    def head(ch): return HEXG+f'<div class="rn">{RL[ch-1]}</div><div class="ct">{CH[ch-1]}</div><div class="rb">{PROJ}</div>'
    ICON='<g fill="#fff" stroke="#d6d6d6" stroke-width="2">'+''.join(f'<circle cx="{x}" cy="{y}" r="{r}"/>' for x,y,r in [(420,60,14),(500,40,6),(560,95,34),(610,55,18),(680,120,34),(768,132,26),(460,140,20),(520,160,6),(380,30,5),(745,60,8),(640,175,14),(705,190,6)])+'</g><g fill="none" stroke="#cfcfcf" stroke-width="3"><path d="M545 82h30v20h-30zM540 108h40M664 108q8-10 16 0q8-10 16 0v22q-8-10-16 0q-8-10-16 0zM757 126h22v16h-22zM763 126v-6h10v6M453 136h14M453 143h14M604 56l5 5 9-11"/></g>'
    def divider(ch,secs): return f'''<section class="pg dv" data-kind="d"><svg style="position:absolute;inset:0" width="794" height="1122" viewBox="0 0 794 1122"><defs><pattern id="hz" width="3" height="3" patternUnits="userSpaceOnUse"><rect width="3" height="3" fill="#8b8b8b"/><path d="M0 0H3M0 0V3" stroke="#a5a5a5" stroke-width=".8"/></pattern></defs>{ICON}<path d="M0 0H470L0 135Z" fill="#6cc24a"/><path d="M0 0H310L52 56Z" fill="#43a83c"/><path d="M0 0H20L52 56L0 90Z" fill="#8bd24a"/><path d="M0 366H794" stroke="#cfcfcf"/><path d="M194 366V1122" stroke="#dcdcdc"/><rect x="194" y="218" width="600" height="148" fill="url(#hz)"/><path d="M560 366L794 318V366Z" fill="#777" opacity=".45"/><path d="M76 218h28v9H85v19h-9zM76 362h28v-9H85v-19h-9z" fill="#c9c9c9"/><rect x="166" y="192" width="26" height="24" fill="#0a83c2"/></svg>
    <div style="position:absolute;left:98px;top:196px;color:#a9a9a9;font-size:16px">Chapter</div><div style="position:absolute;left:206px;top:196px;font-size:12.5px;color:#444">{PROJ} 제안서</div><div style="position:absolute;left:100px;top:244px;width:92px;text-align:center;font:84px/100px 'Nanum Myeongjo',serif;color:#0a6cb5;font-weight:700">{RL[ch-1]}</div><div style="position:absolute;left:234px;top:258px;font-size:38px;font-weight:800;color:#fff;letter-spacing:-1.5px;text-shadow:1px 2px 2px #555">{CH[ch-1]}</div><div style="position:absolute;left:232px;top:446px;font-size:19px;font-weight:700;line-height:2.75;color:#333">{'<br>'.join(secs)}</div><div style="position:absolute;left:92px;top:848px;transform:rotate(-90deg);font-size:62px;color:#ededed;transform-origin:center">Contents</div><img src="{VS}" style="position:absolute;right:42px;bottom:46px;height:44px"></section>'''
    def cover():
        return f'''<section class="pg" data-kind="d" style="background:#2bc3f3">{ART}<div style="position:absolute;left:35px;top:44px;color:#fff;font-weight:800;font-size:16px">{CL}</div><img src="{V}" style="position:absolute;right:42px;top:42px;height:25px;filter:brightness(0) invert(1)"><div style="position:absolute;left:66px;top:298px;width:390px;height:358px;background:#24586a"></div><div style="position:absolute;left:31px;top:268px;width:390px;height:358px;background:#fff;border:8px solid #2f8295;text-align:center"><div style="margin-top:62px;font-size:25px;line-height:1.55;font-weight:800;color:#1c3f74;letter-spacing:-1px">{'<br>'.join(TITLE)}</div><div style="margin-top:30px;font-size:19px;color:#5c6a74;font-weight:700">제/안/서 &nbsp;{DATE}</div><div style="border-top:1px solid #bbb;margin:22px 0 0;padding-top:16px"><img src="{VS}" style="height:44px"></div></div></section>'''
    nums={};cnt={}
    for p in P: cnt[p['ch']]=cnt.get(p['ch'],0)+1; p['no']=f"{ROM[p['ch']-1]}-{cnt[p['ch']]}"
    secs={}
    for p in P:
        L=secs.setdefault(p['ch'],[])
        if p['sec'] and p['sec'] not in [x[0] for x in L]: L.append((p['sec'],p['no']))
    def contents():
        o=''
        for ch in sorted(secs):
            o+=f'<div style="display:flex;height:31px;margin-top:{26 if ch>1 else 0}px"><i style="width:9px;background:#0a7fb8"></i><b style="width:27px;text-align:center;color:#0a5f96;font:700 18px/31px \'Nanum Myeongjo\'">{ROM[ch-1]}</b><span style="width:272px;background:#0a83c2;color:#fff;font-weight:700;font-size:17.5px;line-height:31px;padding-left:25px">{CH[ch-1]}</span><i style="flex:1;background:#cfcfcf;border-right:4px solid #0a83c2"></i></div>'+''.join(f'<div style="display:flex;font-size:14.5px;padding:8px 14px 0 42px"><span style="flex:1">{s}</span><span style="width:52px">{n}</span></div>' for s,n in secs[ch])
        return f'''<section class="pg" data-kind="d"><svg style="position:absolute;inset:0" width="794" height="1122" viewBox="0 0 794 1122"><defs><pattern id="hy" width="4" height="4" patternUnits="userSpaceOnUse"><rect width="4" height="4" fill="#8d8d8d"/><path d="M0 0H4M0 0V4" stroke="#a9a9a9"/></pattern></defs>{ICON}<rect width="160" height="1122" fill="url(#hy)"/><path d="M0 0H700L160 78L60 44Z" fill="#a8dcb0"/><path d="M130 0H360L160 78Z" fill="#6cc24a"/><path d="M0 0H130L160 78L20 24Z" fill="#4cb35a" opacity=".9"/></svg><div style="position:absolute;left:-24px;top:196px;width:320px;text-align:center;transform:rotate(-90deg);font-size:66px;color:#fff;letter-spacing:1px">Contents</div><div style="position:absolute;left:200px;top:104px;font-weight:800;color:#26496f;font-size:15px">{CL}<div style="font-size:11.5px;color:#666;font-weight:400;margin-top:3px">{PROJ}</div></div><div style="position:absolute;left:200px;right:66px;top:168px">{o}</div></section>'''
    def rng(ch,sec):
        L=[p['no'] for p in P if p['ch']==ch and p['sec']==sec]; return f"{L[0]}~{L[-1].split('-')[1]}" if len(L)>1 else L[0]
    def guide():
        # 배점표 원문이 없어 일반적인 평가 관점 순서로만 안내
        R=[(CH[c-1],s) for c in sorted(secs) for s,_ in secs[c]]
        look=LOOK
        rows='';prev=None
        for c in sorted(secs):
            for i,(s,_) in enumerate(secs[c]):
                rows+='<tr>'+(f'<td rowspan="{len(secs[c])}" class="c" style="background:#ececec;font-weight:700">{CH[c-1]}</td>' if i==0 else '')+f'<td class="c">{s[3:]}</td><td>{look.get(s,"")}</td><td class="c">{rng(c,s)}</td></tr>'
        return f'<section class="pg" data-kind="d" style="background:linear-gradient(#f1f1f1,#fff 90px)"><div style="margin:42px 40px 14px;text-align:center;font-size:25px;font-weight:800;border-top:1px solid #ccc;border-bottom:1px solid #ccc;padding:11px;background:#fafafa">제안서 평가를 위한 조견표</div><table class="t dark" style="margin:0 40px;width:714px;font-size:13.5px"><colgroup><col style="width:22%"><col style="width:23%"><col style="width:41%"><col style="width:14%"></colgroup><thead><tr style="height:62px"><th>평가부문</th><th>제안 항목</th><th>중점적으로 보실 내용</th><th>해당<br>페이지</th></tr></thead><tbody>'+rows.replace('<tr>','<tr style="height:57px">')+'</tbody></table></section>'
    H=[cover(),contents(),guide()];last=None
    for p in P:
        if p['ch']!=last: H.append(divider(p['ch'],[s for s,_ in secs[p['ch']]])); last=p['ch']
        H.append(f'<section class="pg" data-kind="c" data-no="{p["no"]}">{head(p["ch"])}<div class="bd"><div class="in">'+(f'<div class="sec">{p["sec"]}</div>' if p['sec'] else '')+(f'<div class="sb">{p["sb"]}</div>' if p['sb'] else '')+p['body']+f'</div></div><div class="ft"><b>{CL}</b><span>{p["no"]}</span><img src="{V}"></div></section>')
    JS=r'''<script>addEventListener('load',async()=>{await document.fonts.ready;const R=[];for(const g of document.querySelectorAll('.pg[data-kind=c]')){const b=g.querySelector('.bd'),n=g.querySelector('.in'),H=966;const f=k=>{g.style.setProperty('--k',k);return n.getBoundingClientRect().height<=H};for(const z of [1.14,1.11,1.08,1.05,1.02,1]){n.style.zoom=z;if(f(z>1?1.15:.45))break}let lo=.45,hi=2.6;if(f(hi))lo=hi;else for(let i=0;i<12;i++){const m=(lo+hi)/2;f(m)?lo=m:hi=m}f(lo);let w=0;n.querySelectorAll('*').forEach(e=>{if(e.closest('svg')&&e.tagName!='svg')return;const q=e.getBoundingClientRect();w=Math.max(w,q.right-b.getBoundingClientRect().right)});R.push([g.dataset.no,+lo.toFixed(2),Math.round(H-n.getBoundingClientRect().height),Math.round(w)])}window.__R=R;document.body.dataset.ready=1})</script>'''
    html='<!doctype html><meta charset=utf-8><link rel=stylesheet href="https://fonts.googleapis.com/css2?family=Nanum+Gothic:wght@400;700;800&family=Nanum+Myeongjo:wght@400;700&family=Nanum+Pen+Script&display=block"><style>'+CSS+'</style><body>'+HEXG.replace('class="art"','style="position:absolute;width:0;height:0"')+''.join(H)+JS
    o=run/'out'; o.mkdir(exist_ok=True); f=o/'book.html'; f.write_text(html); return f,len(H)
def main(a):
    run=Path(a[0]).resolve(); f,n=build(run); o=f.parent
    r=subprocess.run(['node',str(HERE/'shot.cjs'),str(f),str(o/'book.pdf')],capture_output=True,text=True,timeout=170); print(r.stdout.strip() or r.stderr[-800:])
    if '--pptx' in a:
        ex=o/'items'; shutil.rmtree(ex,ignore_errors=True); q=(n+3)//4
        ps=[subprocess.Popen(['node',str(HERE/'export_items.cjs'),str(f),str(ex),str(i*q+1),str(i*q+q)]) for i in range(4) if i*q<n]
        if any(p.wait() for p in ps): raise SystemExit('도형 추출 실패')
        subprocess.run([sys.executable,str(HERE/'to_pptx.py'),str(ex),str(o/'book.pptx')],check=True)
if __name__=='__main__': main(sys.argv[1:])
