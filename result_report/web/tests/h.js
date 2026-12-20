// 시험 도우미: 완성본 HTML 을 열고 가상 원본(xlsx)을 만든다. 사용법은 tests/README.md
const { chromium } = require('playwright-core'); const path=require('path'); const X=require('xlsx'); const fs=require('fs');
const os=require('os'); const S=fs.mkdtempSync(path.join(os.tmpdir(),'rr-test-'));
exports.S=S; process.chdir(S); fs.mkdirSync('out',{recursive:true});
exports.launch=async()=>chromium.launch({executablePath:process.env.CHROME||undefined,args:['--no-sandbox']});  // CHROME=크롬 경로(없으면 playwright 기본)
exports.open=async(browser,file,ctxOpts={})=>{
  const ctx=await browser.newContext({acceptDownloads:true,viewport:{width:1360,height:900},...ctxOpts}); const p=await ctx.newPage();
  const errs=[]; p.on('pageerror',e=>errs.push('pageerror: '+e.message)); p.on('console',m=>{ if(m.type()==='error'&&!/fonts|ERR_FAILED|net::/.test(m.text())) errs.push('console: '+m.text()); });
  await p.route('https://cdnjs.cloudflare.com/**',r=>{ const u=r.request().url(); const f=u.includes('jszip')?'jszip/dist/jszip.min.js':'xlsx/dist/xlsx.full.min.js'; r.fulfill({path:path.join(__dirname,'node_modules',f),contentType:'application/javascript'}); });
  await p.route('https://fonts.**',r=>r.abort());
  await p.goto('file://'+file); await p.waitForTimeout(2200);
  p.errs=errs; return {ctx,p};
};
const cols=["기수","시도교육청","구분","과정명","연수시간","연수기간","성명","생년월일","나이스식별번호","휴대폰번호","이수번호","관할교육청","학교명","직위","점수","학교구분"];
exports.makeRaw=(file,{gisu='T2610-01',n=40,courses,period='2026-04-01 ~ 2026-06-30',office='○○교육지원청',seed=0,doneEvery=6,noNeisEvery=0}={})=>{
  courses=courses||[["AI 수업 설계 실전","15시간/1학점"],["에듀테크 활용 수업","15시간/1학점"],["학급경영 노하우","30시간/2학점"]];
  const rows=[cols]; for(let i=0;i<n;i++){ const c=courses[i%courses.length], done=doneEvery? i%doneEvery!==0:true;
    rows.push([gisu,"테스트",i%2?"초등학교":"중학교",c[0],c[1],period,`가상${seed}_${i}`,`19${80+i%15}0${1+i%9}${10+i%18}`,(noNeisEvery&&i%noNeisEvery===0)?"":`J1${String(10000000+i+seed*1000).slice(-8)}0`,`010-0000-${String(1000+i).slice(-4)}`,done?`T-${seed}-${i}`:"",office,`가상학교${i%7}`,"교사",done?"이수":"미이수","공립"]); }
  const wb=X.utils.book_new(); X.utils.book_append_sheet(wb,X.utils.aoa_to_sheet(rows),"Sheet1"); X.writeFile(wb,file); return file; };
exports.fill=async(p,id,v)=>p.evaluate(([id,v])=>{const el=document.getElementById(id); el.value=v; el.dispatchEvent(new Event('input'));},[id,v]);
exports.basic=async(p)=>{ const f=exports.fill; await f(p,'f_연수명','시험 연수'); await f(p,'f_사업명','시험 사업'); await f(p,'f_수신처','○○교육지원청'); await f(p,'f_예산','5000000'); await f(p,'f_단가1','30000'); await f(p,'f_단가2','45000'); await f(p,'f_단가0','20000'); };
