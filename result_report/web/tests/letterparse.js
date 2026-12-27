// 공문 붙여넣기 해석 시험: 줄바꿈 CRLF·전각 콜론·날짜 표기·탭 구분·빈 입력·무관한 글
const h=require('./h'); if(!process.argv[2]){ console.error('사용법: node letterparse.js <빌드한 html>'); process.exit(2); }
const OFF=require('path').resolve(process.argv[2]); let fail=0; const ok=(c,m)=>{ console.log((c?'  ✔ ':'  ✘ ')+m); if(!c) fail++; };
const base=(o={})=>({번호:'VS-2026-965',일자:'2026-10-27',수신:'대전광역시교육연수원',참조:'',제목:'[비바샘연수원] 대전교육연수원 2026 학교 성장 미래교육 역량강화 원격직무연수',결재:'CP 김다희    Core 리더 최영선    Cell 리더 유정규',...o});
const mk=(o,nl='\n')=>{ const v=base(o); return [`문 서 번 호 : ${v.번호}`,`발 행 일 자 : ${v.일자}`,`수          신 : ${v.수신}`,`참          조 : ${v.참조}`,`제          목 : ${v.제목}`,'','가. 사 업 명 : 2026 학교 성장 미래교육 역량강화 원격직무연수','나. 연수기간 : 2026-04-20~2026-10-23','다. 연수종별 : 직무연수 / 1학점(15차시)','라. 연수대상 : 대전광역시교육청 유·초·중·고 교원 및 교육전문직, 일반직','','주관부서 : 연수콘텐츠기획1 Cell      담당자 : 김다희      E-mail : kimdh10@visang.com      Tel : 02-6970-6215',`결재라인 : ${v.결재}`].join(nl); };
(async()=>{ const b=await h.launch(); const {p}=await h.open(b,OFF); const P=t=>p.evaluate(t=>window.__rr.parseLetter(t),t);
  let r=await P(mk({})); ok(r.문서번호==='VS-2026-965'&&r.발행일자==='2026-10-27'&&r.수신처==='대전광역시교육연수원','기본 형식: 문서번호·발행일자·수신 '+r.문서번호+' / '+r.발행일자+' / '+r.수신처);
  ok(r.공문제목&&r.공문제목.startsWith('[비바샘연수원]'),'제목 '+(r.공문제목||'').slice(0,30)); ok(r.공급자담당자==='김다희'&&r.공급자이메일==='kimdh10@visang.com'&&r.공급자전화==='02-6970-6215','담당자·이메일·전화'); ok(/CP 김다희/.test(r.결재라인||'')&&/Cell 리더 유정규/.test(r.결재라인||''),'결재라인 '+(r.결재라인||'')); ok(r.주관부서==='연수콘텐츠기획1 Cell','주관부서 '+r.주관부서);
  ok(r.사업명&&r.기간표기==='2026-04-20~2026-10-23'&&/대전광역시교육청/.test(r.연수대상||''),'사업명·연수기간·연수대상'); ok(!('참조' in r)||r.참조==='','참조가 비어 있으면 비움(다음 줄 \'제목\'을 참조로 잘못 읽지 않음): ['+(r.참조||'')+']');
  r=await P(mk({},'\r\n')); ok(r.문서번호==='VS-2026-965'&&r.수신처==='대전광역시교육연수원'&&r.공급자전화==='02-6970-6215','줄바꿈 CRLF(윈도우 복사)');
  r=await P(mk({}).replace(/ : /g,' ： ')); ok(r.문서번호==='VS-2026-965','전각 콜론(：)'); 
  r=await P(mk({일자:'2026.10.27.'})); ok(r.발행일자==='2026-10-27','발행일자 점 표기 → '+r.발행일자);
  r=await P(mk({일자:'2026. 10. 7'})); ok(r.발행일자==='2026-10-07','발행일자 "2026. 10. 7" → '+r.발행일자);
  r=await P(mk({참조:'장학사 홍길동'})); ok(r.참조==='장학사 홍길동','참조 값이 있으면 읽음: '+(r.참조||''));
  r=await P(mk({번호:'VS-2026-1,001'})); console.log('     (참고) 쉼표 포함 번호:',r.문서번호);
  r=await P(mk({결재:'CP 김다희\tCore 리더 최영선\tCell 리더 유정규'})); ok(/CP 김다희/.test(r.결재라인||'')&&/Core 리더 최영선/.test(r.결재라인||''),'결재라인 탭 구분');
  r=await P(''); ok(Object.keys(r).length===0,'빈 붙여넣기 → 빈 결과'); r=await P('안녕하세요 그냥 문장입니다'); ok(Object.keys(r).length===0,'관계없는 글 → 빈 결과(엉뚱한 값을 넣지 않음)');
  r=await P('문 서 번 호 : '+'가'.repeat(500)); ok((r.문서번호||'').length<=500,'아주 긴 값도 오류 없이 처리');
  // UI: 붙여넣기 후 안내 문구
  await p.fill('#letterPaste',mk({})); await p.click('#parseLetter'); const msg=await p.textContent('#parseMsg'); ok(/칸을 채웠습니다/.test(msg),'화면 안내: '+msg.slice(0,60)); await p.fill('#letterPaste','엉뚱한 글'); await p.click('#parseLetter'); ok(/찾은 값이 없습니다/.test(await p.textContent('#parseMsg')),'못 찾았을 때 안내');
  ok(p.errs.length===0,'화면 오류 없음'); await b.close(); console.log(fail?`\n실패 ${fail}건`:'\n모두 통과'); process.exit(fail?1:0); })();
