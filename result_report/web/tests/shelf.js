// 서가(책장형) 시험: 자동 저장·개인정보 미저장·제출 완료 이동·새 책·이어 쓰기·삭제
const h=require('./h'); if(!process.argv[2]){ console.error('사용법: node shelf.js <빌드한 html>'); process.exit(2); }
const OFF=require('path').resolve(process.argv[2]); let fail=0; const ok=(c,m)=>{ console.log((c?'  ✔ ':'  ✘ ')+m); if(!c) fail++; };
(async()=>{ const b=await h.launch(); h.makeRaw('out/s1.xlsx',{gisu:'SH-01',n:30}); h.makeRaw('out/s2.xlsx',{gisu:'SH-02',n:25,seed:2});
 const {p}=await h.open(b,OFF);
 ok(await p.evaluate(()=>!document.body.classList.contains('shelfview')),'책이 없으면 작업대로 시작');
 await p.setInputFiles('#raw',['out/s1.xlsx']); await p.waitForTimeout(700); await h.basic(p); await p.waitForTimeout(1200);
 ok((await p.textContent('#coverOrg')).includes('○○교육지원청'),'표지 카드: '+(await p.textContent('#coverOrg'))+' / '+(await p.textContent('#coverTitle')));
 const books=await p.evaluate(()=>JSON.parse(localStorage.getItem('rr:books')||'{}')); const ids=Object.keys(books); ok(ids.length===1,'입력하면 책 1권이 자동 저장됨');
 const bk=books[ids[0]]; ok(bk.pct>=20&&bk.stepLabel&&!bk.done,`진행 ${bk.pct}% · ${bk.stepLabel} · ${bk.note}`);
 const raw=JSON.stringify(books); ok(!/J\d{9}/.test(raw)&&!/010-\d{4}-\d{4}/.test(raw)&&!/가상\d/.test(raw),'저장 내용에 나이스번호·휴대폰·수강자 이름이 없음');
 await p.click('.mode2 [data-v="shelf"]'); await p.waitForTimeout(300);
 ok(await p.evaluate(()=>getComputedStyle(document.getElementById('shelf')).display!=='none'&&getComputedStyle(document.querySelector('.grid')).display==='none'),'서가 보기: 작업 화면은 숨김');
 ok((await p.textContent('#shelfTitle')).includes('진행 중 1권'),'서가 제목: '+(await p.textContent('#shelfTitle')));
 ok(await p.locator('.bk').count()===1,'서가에 책 1권'); await p.screenshot({path:'out/shelf_1.png'});
 // 다운로드 → 제출 완료로 이동
 await p.click('.mode2 [data-v="work"]'); for(let i=0;i<6;i++) await h.fill(p,`sv_${i}_0`,'10'); await h.fill(p,'resp','10'); await h.fill(p,'f_문서번호','VS-1');
 const [dl]=await Promise.all([p.waitForEvent('download',{timeout:120000}),p.click('#dlAll')]); await p.waitForTimeout(1500);
 const b2=await p.evaluate(()=>Object.values(JSON.parse(localStorage.getItem('rr:books'))));
 ok(b2.length===1&&b2[0].done&&b2[0].pct===100,'ZIP을 받으면 제출 완료로 이동');
 // 새 책 → 두 번째 원본 → 두 권
 await p.click('.mode2 [data-v="shelf"]'); const fc=p.waitForEvent('filechooser',{timeout:3000}).catch(()=>null); await p.click('#newBook'); const f=await fc; ok(!!f,'새 책 펴내기 → 파일 선택창이 열림'); if(f) await f.setFiles('out/s2.xlsx'); await p.waitForTimeout(800);
 await h.fill(p,'f_수신처','△△교육청'); await h.fill(p,'f_사업명','두번째 사업'); await h.fill(p,'f_연수명','두번째 연수'); await h.fill(p,'f_예산','5000000'); await h.fill(p,'f_단가1','30000'); await h.fill(p,'f_단가2','60000'); await p.waitForTimeout(1500);
 ok(Object.keys(await p.evaluate(()=>JSON.parse(localStorage.getItem('rr:books')))).length===2,'새 책이 따로 저장됨(2권)');
 // 새로고침 후에도 서가로 시작, 첫 책 열기
 await p.reload(); await p.waitForTimeout(2500); ok(await p.evaluate(()=>document.body.classList.contains('shelfview')),'새로고침: 책이 있으면 서가로 시작'); await p.screenshot({path:'out/shelf_2.png'});
 const done=p.locator('.shelf-row.done .bk-open'); ok(await done.count()===1,'제출 완료 칸에 1권'); await done.first().click(); await p.waitForTimeout(500);
 ok(await p.inputValue('#f_문서번호')==='VS-1'&&(await p.inputValue('#f_수신처')).includes('○○'),'책을 열면 입력값 복원'); ok(await p.isVisible('#bookBanner'),'원본 다시 올리라는 안내: '+(await p.textContent('#bookBanner')).slice(0,40));
 await p.setInputFiles('#raw',['out/s1.xlsx']); await p.waitForTimeout(1200); ok(!(await p.isVisible('#bookBanner')),'원본을 올리면 안내가 사라짐');
 // 삭제 2단계
 await p.click('.mode2 [data-v="shelf"]'); const del=p.locator('.bk-del').first(); await del.click(); ok((await p.locator('.bk-del.confirm').count())===1,'삭제는 한 번 더 눌러야 함'); await p.locator('.bk-del.confirm').click(); await p.waitForTimeout(300); ok(await p.locator('.bk').count()===1,'삭제 후 1권');
 ok(p.errs.length===0,'화면 오류 없음 '+p.errs.join()); await b.close(); console.log(fail?`\n실패 ${fail}건`:'\n서가 시험: 모두 통과'); process.exit(fail?1:0); })();
