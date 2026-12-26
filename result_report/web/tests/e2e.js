// 종단 시험: 가상 원본 2기수 → 화면 조작 → ZIP → 독립 계산(앱 코드 미사용)·LibreOffice 재계산과 대조. 사용법: node e2e.js <오프라인.html> (BUDGET=2000000 로 교육기부 경우)
if(!process.argv[2]){ console.error('사용법: node e2e.js <오프라인 또는 완성본.html>'); process.exit(2); }
const h=require('./h'); const fs=require('fs'); const X=require('xlsx'); const JSZip=require('jszip'); const {execSync}=require('child_process'); const path=require('path');
const OUT=path.join(h.S,'e2e'); fs.mkdirSync(OUT,{recursive:true}); let fail=0; const ok=(c,m)=>{ console.log((c?'  ✔ ':'  ✘ ')+m); if(!c) fail++; };
const pad=n=>String(n).padStart(2,'0');
// ── 가상 원본(실제 RMS 열 구성): 기수 2개, 과정 4개(1학점·2학점·1학점 미만), 일부 중복 인원
const cols=["기수","시도교육청","구분","과정명","연수시간","연수기간","성명","생년월일","나이스식별번호","휴대폰번호","이수번호","관할교육청","학교명","직위","점수","학교구분"];
const COURSES=[["생성형 AI 수업 설계 실전","15시간/1학점"],["에듀테크 활용 수업 노하우","15시간/1학점"],["학급경영 핵심 전략","30시간/2학점"],["디지털 시민성 특강","480분/0학점"]];
const POS=["교사","교사","교사","교감","교장","특수교사","기간제교사","장학사"]; const TYPES=["초등학교","중학교","고등학교","특수학교","교육청"];
const person=p=>({name:`가상${String.fromCharCode(65+p%26)}${pad(p)}`,birth:`19${70+p%25}${pad(1+p%12)}${pad(1+p%28)}`,neis:(p%9===0)?'':`J${String(200000000+p).slice(-9)}`,phone:`010-77${pad(p%100)}-${String(1000+p).slice(-4)}`,school:`가상학교${p%11}`,type:TYPES[p%5],pos:POS[p%8]});
const gisus=[["EE2610-01","2026-04-06 ~ 2026-07-31",0,60,0],["EE2610-02","2026-08-03 ~ 2026-10-30",40,45,1]];
const raw=[]; const files=[];
for(const [g,per,start,n,off] of gisus){ const rows=[cols]; for(let i=0;i<n;i++){ const p=start+i, P=person(p), c=COURSES[(i+off)%4], done=(i*7+p)%5!==0;
    const r=[g,"테스트도",P.type==="교육청"?"교육청":P.type,c[0],c[1],per,P.name,P.birth,P.neis,P.phone,done?`EE-${p}-${i}`:"","○○교육지원청",P.school,P.pos,done?"이수":"미이수",""];
    rows.push(r); raw.push({g,c,P,done}); }
  const wb=X.utils.book_new(); X.utils.book_append_sheet(wb,X.utils.aoa_to_sheet(rows),"Sheet1"); const f=path.join(OUT,`RMS_${g}.xlsx`); X.writeFile(wb,f); files.push(f); }
// ── 정답(앱 코드 미사용): 과정별 이수, 청구액, 교육기부, 이수 인원, 나이스 누락자
const credit=t=>/0학점/.test(t)?0:/2학점/.test(t)?2:1; const price={0:20000,1:30000,2:45000}, BUDGET=+process.env.BUDGET||6000000;
const exp={참여:raw.length,이수:raw.filter(r=>r.done).length,과정:{}};
for(const r of raw){ const k=r.c[0]; exp.과정[k]=exp.과정[k]||{학점:credit(r.c[1]),이수:0}; if(r.done) exp.과정[k].이수++; }
exp.산정=Object.values(exp.과정).reduce((a,c)=>a+c.이수*price[c.학점],0); exp.청구=Math.min(exp.산정,BUDGET); exp.기부=exp.산정-exp.청구;
exp.이수인원=new Set(raw.filter(r=>r.done).map(r=>r.P.name+r.P.birth)).size; exp.실인원=new Set(raw.map(r=>r.P.name+r.P.birth)).size;
exp.neis=new Set(raw.filter(r=>r.done&&!r.P.neis).map(r=>r.P.name+r.P.birth)).size;
console.log('정답(독립 계산):',JSON.stringify({참여:exp.참여,이수:exp.이수,실인원:exp.실인원,산정:exp.산정,청구:exp.청구,기부:exp.기부,나이스누락자:exp.neis}));
const LETTER=`문 서 번 호 : VS-2026-1001\n\n발 행 일 자 : 2026-11-05\n\n수          신 : 테스트도 ○○교육지원청\n\n참          조 : 장학사 홍길동\n\n제          목 : [비바샘연수원] 2026 ○○ AI·디지털 교원 역량강화 원격직무연수 결과보고\n\n\n        가. 사 업 명 : 2026 ○○ AI·디지털 교원 역량강화 원격직무연수\n        나. 연수기간 : 2026-04-06~2026-10-30\n        다. 연수종별 : 직무연수\n        라. 연수대상 : ○○교육지원청 관내 교원 및 교육전문직원\n\n주관부서 : 연수콘텐츠기획1 Cell\n담당자 : 김담당            E-mail : test@example.com            Tel : 02-0000-0000\n결재라인 :        CP 김담당                Core 리더 이리더                Cell 리더 박리더\n`;
const REVIEWS=['수업에 바로 적용할 수 있는 사례가 많아 좋았습니다','에듀테크 도구 활용법을 알게 되어 유익했습니다','강사님 설명이 친절하고 이해하기 쉬웠어요','자료가 잘 정리되어 있어 다시 보기 편합니다','언제든 시간에 맞춰 들을 수 있어 편했습니다','구글 도구를 학급에 바로 써 봤어요','영상 소리가 작은 구간이 있었습니다','분량이 조금 많아 기간이 빠듯했습니다','더 구체적인 현장 사례가 있으면 좋겠어요','감사합니다','좋았어요','없음'].join('\n');
(async()=>{
  const b=await h.launch(); const ctx=await b.newContext({acceptDownloads:true,viewport:{width:1360,height:900}}); const p=await ctx.newPage(); const errs=[],net=[];
  p.on('pageerror',e=>errs.push(e.message)); p.on('dialog',d=>d.accept()); await p.route('**/*',r=>{ const u=r.request().url(); if(/^(file|data|blob):/.test(u)) return r.continue(); net.push(u.split('/')[2]); r.abort(); });
  await p.goto('file://'+path.resolve(process.argv[2])); await p.waitForTimeout(2500);
  console.log('\n[1] 원본 2개 한꺼번에 올리기'); await p.setInputFiles('#raw',files); await p.waitForTimeout(900);
  console.log('    ',(await p.textContent('#fileName')).slice(0,60),'|',await p.textContent('#fileInfo'));
  const st=await p.evaluate(()=>{const s=window.__rr.state().s; return {참여:s.총.참여,이수:s.총.이수,실인원:s.인원.신청인원,이수인원:s.인원.이수인원,과정:s.과정.length};});
  ok(st.참여===exp.참여&&st.이수===exp.이수,`참여 ${st.참여}/${exp.참여} · 이수 ${st.이수}/${exp.이수}`); ok(st.실인원===exp.실인원&&st.이수인원===exp.이수인원,`실인원 ${st.실인원}/${exp.실인원} · 이수인원 ${st.이수인원}/${exp.이수인원}`); ok(st.과정===4,'과정 4개(기수 합산)');
  console.log('\n[2] 사업 정보·단가·예산'); const F=h.fill;
  await F(p,'f_연수명','2026 ○○ AI·디지털 교원 역량강화 원격직무연수'); await F(p,'f_사업명','2026 ○○ AI·디지털 교원 역량강화 원격직무연수'); await F(p,'f_수신처','○○교육지원청'); await F(p,'f_수신담당자','홍길동 장학사');
  await F(p,'f_예산',String(BUDGET)); await F(p,'f_단가1','30000'); await F(p,'f_단가2','45000'); await F(p,'f_단가0','20000'); await F(p,'f_청구일자','2026-11-05'); await F(p,'f_공급자담당자','김담당'); await F(p,'f_공급자이메일','test@example.com'); await F(p,'f_명단시트','○○교육지원청_수강자');
  console.log('\n[3] 그룹웨어 공문 붙여넣기'); await p.fill('#letterPaste',LETTER); await p.click('#parseLetter'); await p.waitForTimeout(300);
  const lf=await p.evaluate(()=>['문서번호','발행일자','결재라인','주관부서','공문제목'].map(k=>document.getElementById('f_'+k).value)); ok(lf[0]==='VS-2026-1001'&&lf[1]==='2026-11-05','문서번호·발행일자 자동 입력: '+lf.slice(0,2).join(', ')); ok(/CP 김담당/.test(lf[2]),'결재라인 자동 입력');
  await F(p,'f_사업명','2026 ○○ AI·디지털 교원 역량강화 원격직무연수'); await F(p,'f_수신처','○○교육지원청');
  console.log('\n[4] 만족도·후기·총평 초안'); const C=[[40,25,6,0,0],[38,27,6,0,0],[41,23,7,0,0],[42,22,7,0,0],[39,26,6,0,0],[40,24,7,0,0]]; await F(p,'resp','71'); for(let i=0;i<6;i++) for(let j=0;j<5;j++) await F(p,`sv_${i}_${j}`,String(C[i][j]));
  await F(p,'reviewsRaw',REVIEWS); await p.waitForTimeout(300); console.log('    ',(await p.textContent('#rvHint')).slice(0,100));
  await p.click('#genSummary'); const sum=await p.inputValue('#summaryDraft'); ok(sum.split('\n').length===8,'총평 8줄'); ok(sum.includes(`${exp.이수}건`)&&sum.includes('82')||sum.includes(String(exp.이수)),'총평 수치가 정답과 일치(이수 '+exp.이수+')'); await p.click('#applySummary');
  console.log('\n[5] 나이스 누락자'); const nm=await p.evaluate(()=>window.__rr.neis().length); ok(nm===exp.neis,`누락자 ${nm}/${exp.neis}명`); 
  console.log('\n[6] 검증 → ZIP'); await p.click('#runVerify'); await p.waitForFunction(()=>document.getElementById('runVerify').textContent==='다시 검증',null,{timeout:90000}); const vt=await p.evaluate(()=>window.__rr.verifyText()); console.log(vt.split('\n').filter(l=>/통과 \d|오류  |확인  /.test(l)).map(l=>'     '+l).join('\n'));
  ok(!/오류  /.test(vt),'검증 오류 0건'); ok(!/형식 확인 필요/.test(vt),'정상 자료에 형식 오경고 없음'); ok(!/조사 인원\(.*이수/.test(vt),'조사 인원 오경고 없음(71명 ≤ 이수 84건)');
  const [dl]=await Promise.all([p.waitForEvent('download',{timeout:120000}),p.click('#dlAll')]); const zf=path.join(OUT,'result.zip'); await dl.saveAs(zf);
  ok(net.every(n=>/fonts/.test(n)),'외부 접속은 글꼴뿐: '+[...new Set(net)].join(',')); ok(errs.length===0,'화면 오류 없음 '+errs.join()); await b.close();
  // ── 산출물 독립 검사
  const z=await JSZip.loadAsync(fs.readFileSync(zf)); const names=Object.keys(z.files).filter(n=>!n.endsWith('/')); console.log('\n[7] ZIP 산출물',names.length,'개:\n     '+names.join('\n     '));
  const get=async n=>z.file(names.find(x=>x.startsWith(n))).async('uint8array');
  const dir=path.join(OUT,'x'); fs.mkdirSync(dir,{recursive:true}); for(const n of names){ fs.writeFileSync(path.join(dir,n.replace(/\//g,'__')),await z.file(n).async('uint8array')); }
  const text=async n=>{ const zz=await JSZip.loadAsync(await get(n)); const s=await zz.file('Contents/section0.xml').async('string'); return [...s.matchAll(/<hp:t>([^<]*)<\/hp:t>/g)].map(m=>m[1]).join('\n'); };
  // 청구서
  const inv=X.read(await get('붙임3'),{type:'array'}); const ws=inv.Sheets[inv.SheetNames[0]]; const rows=X.utils.sheet_to_json(ws,{header:1,defval:''}); const flat=rows.map(r=>r.join('|'));
  const money=v=>Number(String(v).replace(/[^\d-]/g,''));
  let sumLines=0, linesOk=true; for(const k of Object.keys(exp.과정)){ const line=flat.find(l=>l.includes(k)); if(!line){ linesOk=false; console.log('     청구서에 과정 없음:',k); continue; } const nums=line.split('|').filter(v=>v!==''&&!isNaN(Number(v))).map(Number); const need=exp.과정[k]; if(!nums.includes(need.이수)||!nums.includes(need.이수*price[need.학점])) { linesOk=false; console.log('     불일치',k,nums,need); } sumLines+=need.이수*price[need.학점]; }
  ok(linesOk,'청구서 과정별 인원·금액이 정답과 일치'); ok(flat.some(l=>l.includes(String(exp.청구))||l.includes(exp.청구.toLocaleString())),`청구 금액 ${exp.청구.toLocaleString()}원 표시`);
  // LibreOffice 재계산으로 수식 검증
  try{ const lo=path.join(OUT,'lo'); fs.mkdirSync(lo,{recursive:true}); fs.copyFileSync(path.join(dir,names.find(n=>n.startsWith('붙임3')).replace(/\//g,'__')),path.join(lo,'inv.xlsx'));
    execSync(`cd ${lo} && soffice --headless --convert-to csv inv.xlsx >/dev/null 2>&1`,{timeout:120000}); const t2=fs.readFileSync(path.join(lo,'inv.csv'),'utf8').replace(/,/g,'');
    ok(t2.includes(String(exp.청구)),'LibreOffice 재계산 결과에도 청구 금액 '+exp.청구.toLocaleString()+'원'); ok(exp.기부===0||t2.includes(String(exp.기부)),'교육기부 '+exp.기부.toLocaleString()+'원 반영');
    ok(Object.entries(exp.과정).every(([k,v])=>t2.split('\n').some(l=>l.includes(k)&&l.includes(String(v.이수*price[v.학점])))),'재계산된 과정별 금액이 정답과 일치'); }catch(e){ ok(false,'LibreOffice 재계산 실패: '+String(e.message).slice(0,80)); }
  // 명단
  const lst=X.read(await get('붙임2'),{type:'array'}); const lrows=X.utils.sheet_to_json(lst.Sheets[lst.SheetNames[0]],{header:1,defval:''}); ok(lrows.length-1===exp.이수,`명단 행 ${lrows.length-1}/${exp.이수}(이수자만)`); ok(lrows[0].includes('나이스식별번호')||lrows[0].some(c=>/나이스/.test(c)),'명단 머리글에 나이스 열');
  const noNeis=lrows.slice(1).filter(r=>{ const i=lrows[0].findIndex(c=>/나이스/.test(c)); return !String(r[i]).trim(); }).length; const wantBlank=raw.filter(r=>r.done&&!r.P.neis).length; ok(noNeis===wantBlank,`명단의 나이스번호 빈 행 ${noNeis}/${wantBlank}(문자 보낼 대상이 표시됨)`);
  { const ref=lst.Sheets[lst.SheetNames[0]]['!ref']; ok(ref&&ref.endsWith(String(exp.이수+1)),'명단 시트 사용 범위가 실제 데이터와 일치: '+ref); const iref=ws['!ref']; console.log('     청구서 사용 범위:',iref); }
  // 결과보고서·공문 본문
  const rt=await text('붙임1'); const lt=await text('결과보고 공문'); const pc=(exp.이수/exp.참여*100).toFixed(2);
  ok(rt.includes(String(exp.이수))&&rt.includes(String(exp.참여)),'결과보고서에 참여·이수 수치'); ok(!/완주/.test(rt),'결과보고서에 예전 양식(완주) 문구 없음'); ok(rt.includes('○○교육지원청'),'결과보고서에 기관명');
  ok(lt.includes('VS-2026-1001')&&lt.includes(exp.청구.toLocaleString()+'원')&&lt.includes(pc+'%')&&!lt.includes('【'),`공문: 문서번호·청구 ${exp.청구.toLocaleString()}원·이수율 ${pc}% 일치, 빈칸 없음`);
  console.log('     공문 본문 발췌:\n'+lt.split('\n').filter(l=>/문서번호|수 *신|제 *목|사 업|연수기간|연수종별|연수대상|명|원|%/.test(l)).slice(0,14).map(l=>'       '+l).join('\n'));
  fs.writeFileSync(path.join(OUT,'exp.json'),JSON.stringify(exp)); console.log(fail?`\n실패 ${fail}건`:'\n자체 종단 시험: 모두 통과'); process.exit(fail?1:0);
})();
