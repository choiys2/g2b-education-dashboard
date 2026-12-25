"""표준 양식으로 한 권을 엮는다. 사용: python -m proposal_studio.std.make <실행폴더> [--pptx]
실행 폴더: book.json(사업 정보) + *.py(장마다 PG=[page(...)]) + img/ . 결과: out/book.html·book.pdf·book.pptx
제안 내용·사진·증빙은 반드시 비공개 실행 폴더에만 둔다."""
import sys,json,importlib.util,subprocess,os,shutil
from pathlib import Path
from . import kit
from .kit import *
from .cover import ART
from . import theme as TH
from . import dio as DIO, figs as FG
HERE=Path(__file__).resolve().parent
RL=['I','II','III','IV','V','VI','VII','VIII']
def load(run,name):
    sp=importlib.util.spec_from_file_location('book_'+name,run/(name+'.py')); m=importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m.PG
def build(run):
    cf=json.loads((run/'book.json').read_text()); CL,PROJ,TITLE,DATE,CH,LOOK=[cf.get(k) for k in ('client','project','title','date','chapters','look')]; LOOK=LOOK or {}
    from . import fig_plan
    want=fig_plan.gate(run,PROJ) if cf.get('fig_plan',True) else []
    FG.USED.clear(); DIO.LOOK[0]=cf.get('dio_look','flat')
    TH.RING_LABELS[:]=cf.get('ring_labels',[])[:6]
    tid,cid=cf.get('theme','sky'),cf.get('cover','paper'); ARTS=[]
    if tid not in TH.THEMES: raise SystemExit(f'테마 이름이 없습니다: {tid} (고를 수 있는 것: {", ".join(TH.THEMES)})')
    def art(h): ARTS.append(h); return f'<section class="pg" data-kind="d"><!--ART{len(ARTS)-1}--></section>'
    blind,plain=cf.get('blind',False),cf.get('numbering')=='plain'; LV,LVS=('','') if blind else (V,VS)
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
    if plain:
        for i,p in enumerate(P): p['no']=str(i+2)  # 조견표가 1쪽
    secs={}
    for p in P:
        L=secs.setdefault(p['ch'],[])
        if p['sec'] and p['sec'] not in [x[0] for x in L]: L.append((p['sec'],p['no']))
    def subs(ch,sec):
        # 목차에 글머리(가·나·다)까지 두 줄로 싣는다. book.json "toc":"full"
        L=[(p['sb'],p['no']) for p in P if p['ch']==ch and p['sec']==sec and p['sb']]; h=(len(L)+1)//2
        c=lambda q:'<div style="flex:1">'+''.join(f'<div style="display:flex;font-size:{cf.get("toc_fs",11.4)}px;line-height:{1.6 if not cf.get("toc_fs") else 1.5};color:#444;letter-spacing:-.3px"><span style="flex:1;white-space:nowrap;overflow:hidden">{t}</span><span style="width:26px;text-align:right;color:#0a5f96;font-weight:700">{n}</span></div>' for t,n in q)+'</div>'
        return f'<div style="display:flex;gap:18px;padding:2px 14px 0 50px">{c(L[:h])}{c(L[h:])}</div>'
    def contents():
        o=''
        for ch in sorted(secs):
            o+=f'<div style="display:flex;height:31px;margin-top:{(16 if cf.get('toc')=='full' else 26) if ch>1 else 0}px"><i style="width:9px;background:#0a7fb8"></i><b style="width:27px;text-align:center;color:#0a5f96;font:700 18px/31px \'Nanum Myeongjo\'">{ROM[ch-1]}</b><span style="width:272px;background:#0a83c2;color:#fff;font-weight:700;font-size:17.5px;line-height:31px;padding-left:25px">{CH[ch-1]}</span><i style="flex:1;background:#cfcfcf;border-right:4px solid #0a83c2"></i></div>'+''.join(f'<div style="display:flex;font-size:{13.5 if cf.get("toc")=="full" else 14.5}px;padding:{6 if cf.get("toc")=="full" else 8}px 14px 0 42px{";font-weight:700" if cf.get("toc")=="full" else ""}"><span style="flex:1">{s}</span><span style="width:52px">{n}</span></div>'+(subs(ch,s) if cf.get('toc')=='full' else '') for s,n in secs[ch])
        return f'''<section class="pg" data-kind="d"><svg style="position:absolute;inset:0" width="794" height="1122" viewBox="0 0 794 1122"><defs><pattern id="hy" width="4" height="4" patternUnits="userSpaceOnUse"><rect width="4" height="4" fill="#8d8d8d"/><path d="M0 0H4M0 0V4" stroke="#a9a9a9"/></pattern></defs>{ICON}<rect width="160" height="1122" fill="url(#hy)"/><path d="M0 0H700L160 78L60 44Z" fill="#a8dcb0"/><path d="M130 0H360L160 78Z" fill="#6cc24a"/><path d="M0 0H130L160 78L20 24Z" fill="#4cb35a" opacity=".9"/></svg><div style="position:absolute;left:-24px;top:196px;width:320px;text-align:center;transform:rotate(-90deg);font-size:66px;color:#fff;letter-spacing:1px">Contents</div><div style="position:absolute;left:200px;top:104px;font-weight:800;color:#26496f;font-size:15px">{CL}<div style="font-size:11.5px;color:#666;font-weight:400;margin-top:3px">{PROJ}</div></div><div style="position:absolute;left:200px;right:66px;top:168px"><div class="tocb">{o}</div></div></section>'''
    def rng(ch,sec):
        L=[p['no'] for p in P if p['ch']==ch and p['sec']==sec]
        if plain: return f'{L[0]}~{L[-1]}' if len(L)>1 else L[0]
        return f"{L[0]}~{L[-1].split('-')[1]}" if len(L)>1 else L[0]
    def guide():
        # 배점표 원문이 없어 일반적인 평가 관점 순서로만 안내
        R=[(CH[c-1],s) for c in sorted(secs) for s,_ in secs[c]]
        look=LOOK
        rows='';prev=None
        for c in sorted(secs):
            for i,(s,_) in enumerate(secs[c]):
                rows+='<tr>'+(f'<td rowspan="{len(secs[c])}" class="c" style="background:#ececec;font-weight:700">{CH[c-1]}</td>' if i==0 else '')+f'<td class="c">{s[3:]}</td><td>{look.get(s,"")}</td><td class="c">{rng(c,s)}</td></tr>'
        return f'<section class="pg" data-kind="d" style="background:linear-gradient(#f1f1f1,#fff 90px)"><div style="margin:42px 40px 14px;text-align:center;font-size:25px;font-weight:800;border-top:1px solid #ccc;border-bottom:1px solid #ccc;padding:11px;background:#fafafa">제안서 평가를 위한 조견표</div><table class="t dark" style="margin:0 40px;width:714px;font-size:13.5px"><colgroup><col style="width:22%"><col style="width:23%"><col style="width:41%"><col style="width:14%"></colgroup><thead><tr style="height:62px"><th>평가부문</th><th>제안 항목</th><th>중점적으로 보실 내용</th><th>해당<br>페이지</th></tr></thead><tbody>'+rows.replace('<tr>','<tr style="height:57px">')+'</tbody></table></section>'
    def abbr():
        A_=cf.get('abbr'); return '' if not A_ else '<div style="position:absolute;left:200px;right:66px;bottom:60px"><div style="font-weight:800;font-size:14px;color:#17305a;margin-bottom:6px">약어표</div>'+tbl(['약어','풀이','이 제안서에서의 뜻'],A_,[14,40,46],c='gray',center=(0,))+'</div>'
    def guide2():
        # 배점표가 있을 때: 평가 요소마다 답한 쪽을 자동으로 찾는다. 열쇠는 장-절-글머리 (예 3-1-가)
        key={}
        for p in P: key.setdefault(f"{p['ch']}-{p['sec'].split('.')[0]}-{(p['sb'] or '').split('.')[0]}",p['no'])
        rows=''; SC=any(r[1] for part in cf['guide'] for r in part['rows'])  # 세부 배점이 없으면 배점 칸을 뺀다
        for part in cf['guide']:
            for i,(e,s,k,a) in enumerate(part['rows']):
                miss=[x for x in k if x not in key]
                if miss: raise SystemExit(f'조견표에 없는 쪽: {miss}')
                rows+='<tr style="height:64px">'+(f'<td rowspan="{len(part["rows"])}" class="c" style="background:#ececec;font-weight:700">{part["name"]}<br>{part["score"]}점</td>' if i==0 else '')+f'<td>{md(e)}</td>{f'<td class="c"><b>{s}</b></td>' if SC else ''}<td>{md(a)}</td><td class="c"><b>{", ".join(key[x] for x in k)}</b></td></tr>'
        pk=cf.get('guide_pick',[]); pick='' if not pk else '<div style="margin:20px 40px 0"><div style="font-weight:800;font-size:15px;color:#17305a;margin-bottom:8px">시간이 짧다면 먼저 봐 주실 쪽</div><div style="display:grid;grid-template-columns:repeat('+str(len(pk))+',1fr);gap:10px">'+''.join(f'<div style="border:1.5px solid #0a83c2;background:#fff"><div style="background:#0a83c2;color:#fff;font-weight:800;font-size:17px;padding:5px 11px">{key[k]}쪽</div><div style="padding:9px 11px 11px;font-size:12.2px;line-height:1.5"><b>{t}</b><br>{w}</div></div>' for k,t,w in pk)+'</div></div>'
        return f'<section class="pg" data-kind="d" data-no="1" style="background:linear-gradient(#f1f1f1,#fff 90px)"><div style="margin:42px 40px 10px;text-align:center;font-size:25px;font-weight:800;border-top:1px solid #ccc;border-bottom:1px solid #ccc;padding:11px;background:#fafafa">제안서 평가를 위한 조견표</div><p style="margin:0 44px 12px;font-size:13.3px;line-height:1.6">{md(cf.get("guide_lead",""))}</p><table class="t dark" style="margin:0 40px;width:714px;font-size:13px"><colgroup><col style="width:14%"><col style="width:29%">{'<col style="width:7%"><col style="width:35%">' if SC else '<col style="width:41%">'}<col style="width:15%"></colgroup><thead><tr style="height:46px"><th>평가항목</th><th>평가 요소</th>{'<th>배점</th>' if SC else ''}<th>이 제안서의 답</th><th>쪽</th></tr></thead><tbody>{rows}</tbody></table>{pick}<div class="ft"><b>{CL}</b><span>{"- 1 -" if plain else ""}</span></div></section>'
    if cid!='iso': cover=lambda: art(TH.cover_html(tid,cid,CL,TITLE,DATE,LV,LVS,cf.get('subtitle',''),cf.get('scene','paper'),CH))
    H=[cover(),contents().replace('</section>',abbr()+'</section>')]+([] if cf.get('guide') is False else [guide2() if cf.get('guide') else guide()]);last=None
    for p in P:
        if p['ch']!=last and cf.get('dividers',True): H.append(divider(p['ch'],[s for s,_ in secs[p['ch']]]) if cid=='iso' else art(TH.divider_html(tid,cid,ROM[p['ch']-1],CH[p['ch']-1],[s for s,_ in secs[p['ch']]],PROJ,LVS,p['ch']))); last=p['ch']
        H.append(f'<section class="pg" data-kind="c" data-no="{p["no"]}">{head(p["ch"])}<div class="bd"><div class="in">'+(f'<div class="sec">{p["sec"]}</div>' if p['sec'] else '')+(f'<div class="sb">{p["sb"]}</div>' if p['sb'] else '')+p['body']+f'</div></div><div class="ft"><b>{CL}</b><span>{f"- {p['no']} -" if plain else p["no"]}</span>'+('' if blind else f'<img src="{V}">')+f'</div></section>')
    JS=r'''<script>addEventListener('load',async()=>{await document.fonts.ready;const R=[];for(const g of document.querySelectorAll('.pg[data-kind=c]')){const b=g.querySelector('.bd'),n=g.querySelector('.in'),H=966;const f=k=>{g.style.setProperty('--k',k);return n.getBoundingClientRect().height<=H};for(const z of [1.14,1.11,1.08,1.05,1.02,1]){n.style.zoom=z;if(f(z>1?1.15:.45))break}let lo=.45,hi=2.6;if(f(hi))lo=hi;else for(let i=0;i<12;i++){const m=(lo+hi)/2;f(m)?lo=m:hi=m}f(lo);let w=0;n.querySelectorAll('*').forEach(e=>{if(e.closest('svg')&&e.tagName!='svg')return;const q=e.getBoundingClientRect();w=Math.max(w,q.right-b.getBoundingClientRect().right)});R.push([g.dataset.no,+lo.toFixed(2),Math.round(H-n.getBoundingClientRect().height),Math.round(w)])}window.__R=R;const tb=document.querySelector('.tocb');if(tb){let z=1;while(tb.getBoundingClientRect().height>918&&z>.72){z-=.01;tb.style.zoom=z}window.__TOC=tb.getBoundingClientRect().height>918?0:z}document.body.dataset.ready=1})</script>'''
    html='<!doctype html><meta charset=utf-8><link rel=stylesheet href="https://fonts.googleapis.com/css2?family=Nanum+Gothic:wght@400;700;800&family=Nanum+Myeongjo:wght@400;700&family=Nanum+Pen+Script&family=Black+Han+Sans&family=Noto+Sans+KR:wght@500;600;700;900&display=block"><style>'+CSS+'</style><body>'+HEXG.replace('class="art"','style="position:absolute;width:0;height:0"')+''.join(H)+JS
    html=TH.recolor(DIO.fill(html,run/'out'/'dio'),tid)
    many={k:v for k,v in FG.USED.items() if v>cf.get('fig_max',4) and k!='scene'}
    if many: print('되풀이된 도식(다른 그림으로 바꿀 것):',', '.join(f'{k} {v}번' for k,v in sorted(many.items(),key=lambda x:-x[1])))
    miss=[k for k in dict.fromkeys(want) if not FG.USED.get(k)]
    if miss: print('그림 구조에는 있는데 본문에 없는 도식:',', '.join(miss))
    for i,a in enumerate(ARTS): html=html.replace(f'<!--ART{i}-->',a)
    words=re.sub(r'<style.*?</style>|<script.*?</script>|<[^>]+>',' ',html,flags=re.S); hit=[w for w in cf.get('blind_words',[]) if blind and w in words]
    if hit: raise SystemExit(f'평가본에 업체를 알 수 있는 말이 있습니다: {hit}')
    body=len(P)+1+(len(secs) if cf.get('dividers',True) else 0)
    if cf.get('limit'): print(f"쪽수 {body} / 한도 {cf['limit']}"); 
    if cf.get('limit') and body>cf['limit']: print('!! 쪽수 한도를 넘었습니다')
    bad={w:words.count(w) for w in cf.get('avoid',[]) if w in words}
    if bad: print('고칠 말:',bad)
    o=run/'out'; o.mkdir(exist_ok=True); f=o/'book.html'; f.write_text(html); return f,len(H)
def main(a):
    if a and a[0]=='--themes':
        for k,v in TH.THEMES.items(): print(k,v['name'],'·',v['src'])
        print('표지:',', '.join(f'{k} {v}' for k,v in TH.COVERS.items())); return
    run=Path(a[0]).resolve(); f,n=build(run); o=f.parent
    r=subprocess.run(['node',str(HERE/'shot.cjs'),str(f),str(o/'book.pdf')],capture_output=True,text=True,timeout=170); print(r.stdout.strip() or r.stderr[-800:])
    if '--pptx' in a:
        ex=o/'items'; shutil.rmtree(ex,ignore_errors=True); q=(n+3)//4
        ps=[subprocess.Popen(['node',str(HERE/'export_items.cjs'),str(f),str(ex),str(i*q+1),str(i*q+q)]) for i in range(4) if i*q<n]
        if any(p.wait() for p in ps): raise SystemExit('도형 추출 실패')
        subprocess.run([sys.executable,str(HERE/'to_pptx.py'),str(ex),str(o/'book.pptx')],check=True)
if __name__=='__main__': main(sys.argv[1:])
