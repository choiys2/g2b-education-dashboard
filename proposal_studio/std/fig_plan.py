"""그림 구조 먼저 잡기. 제안서를 쓰기 전에 쪽마다 어떤 그림으로 보여 줄지 정한다. (AI 호출 없음)
  python3 -m proposal_studio.std.fig_plan <실행폴더> --draft 쪽목록.txt   쪽목록 한 줄: 쪽 | 배점 | 주장 | 항목 수(없어도 됨. 스튜디오 구조표처럼 '그림 이름(아이디)'도 받음)
  python3 -m proposal_studio.std.fig_plan <실행폴더>                      점검만
  python3 -m proposal_studio.std.fig_plan <실행폴더> --ok                 점검을 통과하면 확정
결과는 실행 폴더의 figs.json. 확정하지 않으면 make 가 제안서를 만들지 않는다."""
import hashlib,json,re,sys
from pathlib import Path
from .iso_types import T,WORDS
W=json.loads((Path(__file__).parent/'fig_words.json').read_text())
FORM=('도식','표','사진','서식','화면')
LIGHT={'cake','piggy','fireworks','treasure','dandelion','moneytree','carousel','lunchbox'}  # 심사가 딱딱한 사업에는 가벼워 보이는 그림
def known():
    from . import dio,figs,kit
    return set(T)|set(dio.__all__)|{k for m in (figs,kit) for k,v in vars(m).items() if hasattr(v,'__wrapped__')}
def groups(text):
    """제안요청서 말 → 개념 묶음. 앞에 나온 말(제목)일수록 조금 더 친다"""
    o={}
    for g,ws in W.items():
        v=sum(len(w)*10+(5 if text.find(w)<12 else 0) for w in ws if w in text)
        if v: o[g]=v
    return o
def match(text,n=4,items=0,used=(),name=''):
    """쪽의 주장에 맞는 그림 후보. 같은 점수면 사업 이름마다 순서가 달라진다"""
    G=groups(text); Q=set(WORDS(text)); s=int(hashlib.sha1(name.encode()).hexdigest()[:8],16); o=[]
    for i,(k,m) in enumerate(T.items()):
        if k in used or k in LIGHT or (items and not m['lo']<=items<=m['hi']) or m['v']: continue
        v=G.get(m['g'],0)+20*len(Q&set(WORDS(m['kw'])))
        if v: o.append((-v,((i+1)*2654435761^s)&0xffffffff,k))
    return [k for _,_,k in sorted(o)[:n]]
def draft(name,rows):
    used=[]; P=[]
    for r in rows:
        a=[x.strip() for x in r.split('|')]+['']*4; text=a[2]; n=int(a[3]) if a[3].isdigit() else 0; q=re.search(r'\((\w+)\)$',a[3])
        if a[3] in FORM or q: # 스튜디오에서 정한 구조표를 그대로 받는다
            f=q[1] if q else ''; used.append(f); P.append(dict(at=a[0],score=float(a[1] or 0),claim=text,n=0,rel=T[f]['g'] if f in T else '',form='도식' if q else a[3],fig=f,alt=[])); continue
        c=match(text,4,n,used,name)
        if c: used.append(c[0])
        G=groups(text); P.append(dict(at=a[0],score=float(a[1] or 0),claim=text,n=n,rel=T[c[0]]['g'] if c else max(G,key=G.get) if G else '',form='도식' if c else '',fig=c[0] if c else '',alt=c[1:]))
    return dict(name=name,ok=False,pages=P,new=[])
def check(d,book=None):
    """(막는 문제, 살펴볼 것)"""
    bad,see=[],[]; P=d.get('pages',[]); N=d.get('new',[]); kn=known(); cnt={}
    if not P: bad.append('쪽 목록이 비어 있습니다')
    if book and d.get('name')!=book: bad.append(f"다른 사업의 그림 구조입니다: {d.get('name')} → {book}")
    for i,p in enumerate(P):
        at=p.get('at') or f'{i+1}번째 줄'
        if not p.get('claim'): bad.append(f'{at}: 주장이 없습니다')
        if p.get('form') not in FORM: bad.append(f"{at}: 보여 줄 방법을 정하세요({'·'.join(FORM)}). 맞는 그림이 없으면 새로 그립니다"); continue
        if p['form']!='도식': continue
        f=p.get('fig')
        if f not in kn: bad.append(f'{at}: 그림 이름이 없습니다 {f!r}'); continue
        if f in T and p.get('n') and not T[f]['lo']<=p['n']<=T[f]['hi']: bad.append(f"{at}: {f}는 항목 {T[f]['lo']}~{T[f]['hi']}개, 지금 {p['n']}개")
        cnt[f]=cnt.get(f,0)+1
        if i and P[i-1].get('fig')==f and P[i-1].get('form')=='도식': bad.append(f'{at}: 앞 쪽과 같은 그림입니다({f})')
        if f in LIGHT: see.append(f"{at}: {T[f]['name']}은 가벼워 보일 수 있습니다. 심사 분위기를 확인하세요")
    bad+=[f'{k}: {v}번 씁니다. 4번까지만 씁니다' for k,v in cnt.items() if v>4]
    if N:
        for x in N:
            if x.get('id') not in kn: bad.append(f"새 도식 {x.get('id')!r}를 아직 그리지 않았습니다")
            elif x['id'] not in cnt: bad.append(f"새 도식 {x['id']}를 쓰는 쪽이 없습니다")
    else: bad.append('이번에 새로 더할 도식이 없습니다. 이 RFP에만 있는 장면을 1~3종 그려 new 에 적으세요')
    top=[p for p in sorted(P,key=lambda p:-p.get('score',0))[:3] if p.get('score') and p.get('form') not in ('도식','화면','서식')]
    see+=[f"{p['at']}: 배점이 큰 쪽인데 {p.get('form') or '방법 미정'}입니다" for p in top]
    iso=sum(v for k,v in cnt.items() if k in T)
    if len(P)>=20 and iso*4>len(P): see.append(f'입체 도식이 {iso}개로 많습니다. {len(P)}쪽이면 {len(P)//5}개 안팎이 알맞습니다. 나머지는 표·사진·서식으로 바꿔 보세요')
    return bad,see
def gate(run,project):
    """make 가 부른다. 확정된 그림 구조가 없으면 멈춘다"""
    f=Path(run)/'figs.json'
    if not f.exists(): raise SystemExit('그림 구조를 먼저 잡으세요: python3 -m proposal_studio.std.fig_plan <실행폴더> --draft 쪽목록.txt')
    d=json.loads(f.read_text()); bad,_=check(d,project)
    if not d.get('ok') or bad: raise SystemExit('그림 구조가 확정되지 않았습니다(fig_plan --ok)\n- '+'\n- '.join(bad or ['점검은 통과했습니다. 확정만 하면 됩니다']))
    return [p['fig'] for p in d['pages'] if p['form']=='도식']
def show(d):
    for p in d['pages']:
        f=p.get('fig'); nm=T[f]['name'] if f in T else f; print(f"{p.get('at',''):8} {p.get('score',0):>4g}점  {p.get('claim','')[:38]}\n{'':16}→ {p.get('form') or '새로 그릴 자리'} {nm or ''}"+(f" ({f})" if f else '')+('   다른 후보 '+', '.join(f"{T[k]['name']}({k})" for k in p.get('alt',[]) if k in T) if p.get('alt') else ''))
def main(a):
    run=Path(a[0]); f=run/'figs.json'; name=json.loads((run/'book.json').read_text())['project']
    if '--draft' in a:
        if f.exists() and json.loads(f.read_text()).get('ok'): raise SystemExit('이미 확정한 그림 구조가 있습니다. 다시 잡으려면 figs.json 의 ok 를 false 로 바꾸세요')
        rows=[x for x in Path(a[a.index('--draft')+1]).read_text().splitlines() if x.strip() and not x.startswith('#')]; d=draft(name,rows)
    else: d=json.loads(f.read_text())
    bad,see=check(d,name); show(d)
    for x in bad: print('막힘:',x)
    for x in see: print('살펴보기:',x)
    if '--ok' in a and bad: raise SystemExit('확정하지 않았습니다')
    d['ok']=bool('--ok' in a or (d.get('ok') and not bad)); f.write_text(json.dumps(d,ensure_ascii=False,indent=1)); print('확정' if d['ok'] else '아직 확정 전')
if __name__=='__main__': main(sys.argv[1:])
