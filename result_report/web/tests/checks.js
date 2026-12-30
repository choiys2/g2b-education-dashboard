// 자체 점검 회귀 시험(v1.7): 파일명·만족도 예시값·이전 건 잔존·중복 파일·이수 0명·공문 초과·접근성
const h=require('./h'); const fs=require('fs'); const JSZip=require('jszip'); const path=require('path');
let fail=0; const ok=(c,m)=>{ console.log((c?'  ✔ ':'  ✘ ')+m); if(!c) fail++; };
const SV=async p=>{ for(let i=0;i<6;i++) for(let j=0;j<5;j++) await h.fill(p,`sv_${i}_${j}`,String([[20,10,5,0,0],[18,12,5,0,0],[21,9,5,0,0],[22,8,5,0,0],[19,11,5,0,0],[20,10,5,0,0]][i][j])); await h.fill(p,'resp','35'); };
if(!process.argv[2]){ console.error('사용법: node checks.js <빌드한 결과보고_자동화.html>'); process.exit(2); }
(async()=>{
  const b=await h.launch(); const F=require('path').resolve(process.argv[2]||'');
  h.makeRaw('out/r1.xlsx',{gisu:'T2610-01',n:40}); h.makeRaw('out/r2.xlsx',{gisu:'T2610-02',n:30,seed:1});
  console.log('T1 파일명'); { const {p}=await h.open(b,F); await p.setInputFiles('#raw',['out/r1.xlsx']); await p.waitForTimeout(600); await h.basic(p); await SV(p);
    await h.fill(p,'f_수신처','전북/완주:교육지원청?<A>"B"');
    const [dl]=await Promise.all([p.waitForEvent('download',{timeout:60000}),p.click('#dlAll')]); await dl.saveAs('out/t1.zip'); const z=await JSZip.loadAsync(fs.readFileSync('out/t1.zip')); const names=Object.keys(z.files);
    ok(!names.some(n=>/[:*?"<>|]/.test(n.replace(/\/$/,''))),'금지 글자 없음'); ok(names.filter(n=>n.endsWith('/')).join()==='내부용/','폴더는 내부용/ 하나뿐'); ok(names.length>=11,`파일 ${names.length}개`);
    ok(p.errs.length===0,'콘솔 오류 없음 '+p.errs.join()); await p.context().close(); }
  console.log('T2 만족도 예시값'); { const {p}=await h.open(b,F); const demo=await p.inputValue('#resp'); await p.setInputFiles('#raw',['out/r1.xlsx']); await p.waitForTimeout(600); await h.basic(p);
    ok(demo==='253','시연 화면에는 예시값 표시'); ok(await p.inputValue('#resp')==='', '원본 올린 뒤 조사 인원 비어 있음'); ok((await p.textContent('#st4')).includes('조사 인원 없음'),'4단계 상태: 조사 인원 없음');
    await p.click('#runVerify'); await p.waitForFunction(()=>document.getElementById('runVerify').textContent==='다시 검증',null,{timeout:60000});
    ok((await p.evaluate(()=>window.__rr.verifyText())).includes('오류  만족도 조사 인원이 0입니다'),'검증이 만족도 미입력을 오류로 알림'); await p.context().close(); }
  console.log('T3 이전 건 값 잔존'); { const {ctx,p}=await h.open(b,F); await p.setInputFiles('#raw',['out/r1.xlsx']); await p.waitForTimeout(600); await h.basic(p); await h.fill(p,'f_관할청','이전교육청'); await h.fill(p,'f_문서번호','VS-OLD-1'); await SV(p); await p.waitForTimeout(800);
    const p2=await ctx.newPage(); p2.on('dialog',d=>d.accept()); await p2.route('https://cdnjs.cloudflare.com/**',r=>{ const u=r.request().url(); const f=u.includes('jszip')?'jszip/dist/jszip.min.js':'xlsx/dist/xlsx.full.min.js'; r.fulfill({path:path.join(__dirname,'node_modules',f),contentType:'application/javascript'}); }); await p2.route('https://fonts.**',r=>r.abort()); await p2.goto('file://'+F); await p2.waitForTimeout(2000);
    await p2.setInputFiles('#raw',['out/r2.xlsx']); await p2.waitForTimeout(800);
    ok(!(await p2.evaluate(()=>document.getElementById('caseBanner').hidden)),'다른 기수 → 잔존값 배너 표시'); console.log('     ',(await p2.textContent('#caseBannerText')).slice(0,90));
    ok((await p2.textContent('#checks')).includes('관할청'),'점검 카드에 관할청 불일치 경고');
    await p2.click('.mode2 [data-v="work"]'); await p2.click('#caseReset'); await p2.waitForTimeout(500);
    const v=await p2.evaluate(()=>({g:document.getElementById('f_관할청').value,d:document.getElementById('f_문서번호').value,r:document.getElementById('resp').value,hid:document.getElementById('caseBanner').hidden,kind:[...new Set(window.__rr.state().rows.map(r=>r['관할교육청']))]}));
    ok(v.g===''&&v.d==='','초기화 후 관할청·문서번호 비어 있음'); ok(v.hid,'배너 닫힘'); ok(v.kind.join()==='○○교육지원청','명단 관할교육청이 원본 값 유지: '+v.kind.join());
    await p2.fill('#f_문서번호','NEW-1'); await p2.waitForTimeout(500); const p3=await ctx.newPage(); await p3.route('https://cdnjs.cloudflare.com/**',r=>{ const u=r.request().url(); const f=u.includes('jszip')?'jszip/dist/jszip.min.js':'xlsx/dist/xlsx.full.min.js'; r.fulfill({path:path.join(__dirname,'node_modules',f),contentType:'application/javascript'}); }); await p3.route('https://fonts.**',r=>r.abort()); await p3.goto('file://'+F); await p3.waitForTimeout(1800);
    await p3.setInputFiles('#raw',['out/r2.xlsx']); await p3.waitForTimeout(700); ok(await p3.evaluate(()=>document.getElementById('caseBanner').hidden),'같은 기수 다시 열면 배너 없음');
    p3.on('dialog',d=>d.accept()); await p3.click('.mode2 [data-v="work"]'); await p3.click('#newCase'); await p3.waitForTimeout(400); ok((await p3.inputValue('#f_문서번호'))==='','[새 건 시작] 버튼으로 비움'); await ctx.close(); }
  console.log('T4 중복 파일'); { const {p}=await h.open(b,F); fs.copyFileSync('out/r1.xlsx','out/r1 (1).xlsx'); await p.setInputFiles('#raw',['out/r1.xlsx','out/r1 (1).xlsx']); await p.waitForTimeout(800);
    const info=await p.textContent('#fileInfo'); ok(info.includes('40건 읽음')&&info.includes('같아 제외'),'동일 내용 파일은 제외: '+info.slice(0,80));
    h.makeRaw('out/r1b.xlsx',{gisu:'T2610-01',n:50}); await p.setInputFiles('#rawAdd',['out/r1b.xlsx']); await p.waitForTimeout(800); const i2=await p.textContent('#fileInfo'); ok(i2.includes('겹치는 40건 제외')&&i2.includes('50건 읽음'),'일부 겹침은 겹친 행만 제외: '+i2.slice(0,90)); await p.context().close(); }
  console.log('T5 이수 0명·과정 한도·공문 초과'); { h.makeRaw('out/z.xlsx',{n:30,doneEvery:1}); const {p}=await h.open(b,F); await p.setInputFiles('#raw',['out/z.xlsx']); await p.waitForTimeout(600); await h.basic(p); await SV(p);
    ok((await p.textContent('#checks')).includes('이수자가 0명'),'점검 카드: 이수자 0명');
    const courses=[['B','15시간/1학점'],['아주긴과정명'.repeat(25),'15시간/1학점']]; h.makeRaw('out/lc.xlsx',{n:20,courses}); await p.setInputFiles('#raw',['out/lc.xlsx']); await p.waitForTimeout(700); await h.basic(p); await SV(p);
    await p.click('#runVerify'); await p.waitForFunction(()=>document.getElementById('runVerify').textContent==='다시 검증',null,{timeout:60000}); const vt=await p.evaluate(()=>window.__rr.verifyText()); ok(/공문이 1페이지를 넘을 수 있습니다 — 연수과정/.test(vt),'공문 초과 칸 이름 표시: '+(vt.match(/공문이 1페이지[^\n]*/)||[''])[0]); await p.context().close(); }
  console.log('T6 접근성'); { const {p}=await h.open(b,F); const r=await p.evaluate(()=>['outMsg','profMsg','parseMsg','lpvMsg','boardMsg','sumMsg'].filter(i=>document.getElementById(i).getAttribute('role')!=='status'||false));
    ok(r.length===0,'안내 문구 role=status: 빠진 곳 '+r.join()); const unl=await p.evaluate(()=>[...document.querySelectorAll('input,select,textarea')].filter(el=>!el.closest('label')&&!el.getAttribute('aria-label')&&!(el.id&&document.querySelector(`label[for="${el.id}"]`))&&el.type!=='hidden').map(el=>el.id||el.type)); console.log('     이름 없는 입력칸:',unl.join()||'없음'); await p.context().close(); }
  await b.close(); console.log(fail?`\n실패 ${fail}건`:'\n모두 통과'); process.exit(fail?1:0);
})();
