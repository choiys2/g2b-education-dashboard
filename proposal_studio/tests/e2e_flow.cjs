// 제안서 스튜디오 전체 흐름 시험: 저장소·AI·내려받기를 흉내 내고 레이더→RFP→분석→전략→기획→집필→디자인→점검→제출→실행을 실제로 눌러 본다.
const { chromium } = require('playwright'); const fs = require('fs');
const [HTML, OLD, OUT] = process.argv.slice(2);
const spec = JSON.parse(fs.readFileSync(OLD + '/keris_final/spec.json'));
const plan = Object.assign(JSON.parse(fs.readFileSync(OLD + '/keris_final/plan.json')), { scene: '가상 학교 세 곳에 강사가 찾아가는 하루' });
const lib = Object.assign(JSON.parse(fs.readFileSync(OLD + '/library/비상교육.json')), { key: 'visang' });
const rfpText = fs.readFileSync(OLD + '/keris_final/rfp.txt', 'utf8');
const log = [], fail = [];
const ok = (name, cond, extra) => { (cond ? log : fail).push((cond ? '✅ ' : '❌ ') + name + (extra ? ' — ' + extra : '')); };
(async () => {
  const b = await chromium.launch();
  const pg = await b.newPage({ viewport: { width: 1366, height: 900 }, deviceScaleFactor: 1 });
  const errs = []; pg.on('pageerror', e => errs.push(e.message)); pg.on('console', m => { if (m.type() === "error" && !/ERR_TUNNEL|ERR_NAME|net::/.test(m.text())) errs.push('console: ' + m.text()) });
  await pg.addInitScript(([spec, plan, lib]) => {
    const st = { 'library/visang': lib }; const subs = []; window.__st = st; window.__dl = []; window.__asks = [];
    const kids = c => Object.keys(st).filter(k => k.startsWith(c + '/') && k.split('/').length === c.split('/').length + 1);
    const mk = p => ({ exists: p in st, data: () => JSON.parse(JSON.stringify(st[p])), id: p.split('/').pop() });
    const fire = () => setTimeout(() => subs.forEach(s => s()), 5);
    const db = {
      collection: c => ({ onSnapshot(cb) { const f = () => cb({ docs: kids(c).map(mk) }); subs.push(f); setTimeout(f, 5); return () => { const i = subs.indexOf(f); if (i >= 0) subs.splice(i, 1) } }, get: async () => ({ docs: kids(c).map(mk) }) }),
      doc: p => ({ onSnapshot(cb) { const f = () => cb(mk(p)); subs.push(f); setTimeout(f, 5); return () => { const i = subs.indexOf(f); if (i >= 0) subs.splice(i, 1) } }, get: async () => mk(p),
        set: async d => { st[p] = JSON.parse(JSON.stringify(d)); fire() }, update: async d => { st[p] = Object.assign({}, st[p] || {}, JSON.parse(JSON.stringify(d))); fire() }, delete: async () => { delete st[p]; fire() } })
    };
    const page = (hd, i) => ({ heading: hd, blocks: [{ type: 'lead', text: `${hd}의 핵심은 **학교 현장 맞춤 운영**입니다.` }, { type: 'bullets', title: '추진 내용', items: ['권역별 운영 체계 구축', '사전 진단 후 주제 확정', '만족도 4.5점 이상 관리'] },
      i % 2 ? { type: 'cycle', items: [{ title: '진단' }, { title: '설계' }, { title: '운영' }, { title: '환류' }] } : { type: 'steps', items: [{ title: '준비', checks: ['수요 조사'] }, { title: '운영', checks: ['현장 지원'] }, { title: '평가', checks: ['성과 분석'] }] }] });
    const sample = { json: async (prompt) => { window.__asks.push(prompt.slice(0, 40)); await new Promise(r => setTimeout(r, 30));
      if (prompt.includes('제안요청서(RFP) 원문만 근거로')) return spec;
      if (prompt.includes('1차 기획(plan)')) return JSON.parse(JSON.stringify(plan));
      if (prompt.includes('쪽 목록을 만들어라')) { const n = +prompt.match(/정확히 (\d+)개/)[1]; window.__plans = (window.__plans || 0) + 1; return { pages: Array.from({ length: n }, (_, i) => ({ heading: `계획한 쪽 ${window.__plans}-${i + 1}`, point: '주장', proof: '일정표', form: '표' })) } }
      if (prompt.includes('본문 아래가 비어 있다')) { const ks = [...prompt.matchAll(/번호 (\d+) \(/g)].map(m => m[1]); window.__fills = (window.__fills || 0) + 1; return { pages: Object.fromEntries(ks.map(k => { const p = page('채운 쪽', 0); p.blocks.push({ type: 'table', head: ['주', '하는 일'], rows: Array.from({ length: 8 }, (_, i) => [`${i + 1}주`, '점검']) }); return [k, p] })) } }
      if (prompt.includes('공공 제안서 집필가')) { const m = prompt.match(/정확히 (\d+)쪽/); const n = m ? +m[1] : 1; return { pages: Array.from({ length: n }, (_, i) => page(`쪽 제목 ${i + 1}`, i)) } }
      if (prompt.includes('반드시 고칠 문제')) return { score: 70, fixes: ['문제 반영'], pages: { '0': page('고친 쪽', 0) } };
      if (prompt.includes('처음 보는 평가위원 3명')) { const m = prompt.match(/\[(\d+\.\d+) /); return { reviewers: [{ who: '교사', summary: '흐름은 보이나 근거가 약함', issues: [{ sid: m ? m[1] : '1.1', where: '첫 쪽', problem: '용어 설명 없음', fix: '첫 등장 때 풀어 쓰기', sev: 'M' }] }], top: ['용어 풀기'] }; }
      if (prompt.includes('공공 제안서 검수 책임자')) return { score: 62, fixes: ['평가 기준 문장 반영', '[자사 자료] 채움'], pages: { '0': page('검수된 쪽', 1) } };
      if (prompt.includes('평가위원 3명')) return { items: (spec.eval || []).filter(e => !/가격/.test(e.item)).map(e => ({ item: e.item, points: e.points, scores: [e.points * .8, e.points * .7, e.points * .75], why: '근거 수치 보강', fix: '수치 추가' })), top_fixes: ['a', 'b', 'c'] };
      if (prompt.includes('제출 서류와 형식 규정')) return { docs: [{ name: '입찰참가신청서', form: '별지 제1호', copies: '1부', sign: true, note: '' }, { name: '제안서', form: '', copies: 'PDF', sign: false, note: '' }], format: ['A4'], deadline: '2026-12-08 10:00', how: '전자' };
      if (prompt.includes('발표(')) return { slides: [{ title: '요약', points: ['핵심'], script: '대본' }], qa: [{ q: '질문', a: '답', cat: '기타' }] };
      if (prompt.includes('차별 문장')) return { lines: [{ text: '학교별 사전 진단 후 주제 확정', target: '획일', section: '3.1' }] };
      if (prompt.includes('예산') || prompt.includes('비목')) return { rows: [{ cat: '인건비', item: '연구원', price: 3000000, q1: 2, u1: '명', q2: 6, u2: '월', to: '지분' }], ind: 10, basis: '기준' };
      return {} } };
    const dl = { save: async x => { window.__dl.push({ name: x.filename, size: (x.data || '').length || (x.data?.size || 0) }) } };
    window.claude = { use: async n => n === 'db' ? db : n === 'sample' ? sample : n === 'downloads' ? dl : n === 'user' ? { me: async () => ({ name: '시험' }) } : null };
  }, [spec, plan, lib]);
  await pg.addInitScript(() => { try { localStorage.setItem('ps:simple', '0') } catch (e) { } });
  await pg.goto('file://' + HTML + '#home'); await pg.waitForTimeout(1500);
  const C = (sel, o) => pg.click(sel, Object.assign({ timeout: 5000 }, o || {})).catch(e => fail.push('❌ 클릭 실패 ' + sel + ' @' + (new Error().stack.split('\n')[2] || '').trim().slice(-12)));
  const shot = async n => pg.screenshot({ path: `${OUT}/e2e_${n}.png`, fullPage: false });
  const step = async k => { const i = { rfp: 0, spec: 0, strategy: 1, plan: 1, write: 2, design: 2, qa: 2, submit: 3, execute: 3 }[k]; if (!(await pg.$(`.flow [data-flow="${k}"]`))) await C(`#nav [data-stage="${i}"]`); await C(`.flow [data-flow="${k}"]`); await pg.waitForTimeout(400) };
  const txt = async sel => (await pg.textContent(sel).catch(() => '')) || '';

  // 1 홈·레이더
  ok('홈: 레이더 목록 10건', (await pg.$$('.ritem')).length === 10, String((await pg.$$('.ritem')).length));
  await C('#rv [data-v="조건부"]'); await pg.waitForTimeout(200);
  ok('레이더 필터(조건부)', (await pg.$$eval('.ritem .rscore small', e => e.map(x => x.textContent))).every(t => t === '조건부'));
  await C('#rv [data-v="전체"]'); await C('#rNext'); await pg.waitForTimeout(200);
  ok('레이더 다음 쪽', (await txt('.rpage span')).includes('11–20'), await txt('.rpage span'));
  await pg.fill('#rq', '독서'); await pg.waitForTimeout(500);
  ok('레이더 검색(독서)', (await pg.$$('.ritem')).length >= 1 && (await pg.$$eval('.ritem .tt', e => e.every(x => x.textContent.includes('독서')))));
  await C('.ritem'); await pg.waitForTimeout(200);
  ok('레이더 상세 표시', (await txt('.rdetail')).includes('낙찰률'));
  await shot('1_home');
  await C('.rdetail [data-start]'); await pg.waitForTimeout(800);
  const pid = await pg.evaluate(() => S.pid);
  ok('공고 → 프로젝트 시작', !!pid && (await pg.evaluate(() => !!S.intel)), pid);

  // 2 RFP
  await C('summary:has-text("본문 붙여 넣기")'); await pg.fill('#paste', rfpText); await C('#pasteGo'); await pg.waitForTimeout(500);
  ok('RFP 저장', await pg.evaluate(() => (S.rfp?.text || '').length > 1000));
  // 여러 파일 올리기: 공고문 + 과업지시서 → 합치기, 더하기, 빼기 (2026-12-14)
  const mk = (n, t) => ({ name: n, mimeType: 'text/plain', buffer: Buffer.from(t.repeat(30)) });
  await pg.setInputFiles('#file', [mk('입찰공고문.txt', '공고 본문 입찰 참가자격 안내 '), mk('과업지시서.txt', '과업 내용 운영 인력 기준 안내 ')]); await pg.waitForTimeout(800);
  ok('여러 파일 한 번에 올리기', await pg.evaluate(() => S.rfp?.docs?.length === 2 && /【문서: 입찰공고문.txt \(공고문\)】/.test(S.rfp.text) && /과업지시서/.test(S.rfp.text)), await pg.evaluate(() => (S.rfp?.docs || []).map(d => d.kind).join(',')));
  await pg.setInputFiles('#file', [mk('제안요청서.txt', '제안요청 목적 평가 기준 안내 ')]); await pg.waitForTimeout(800);
  ok('이미 올린 문서에 더하기(공고→제안요청서→과업 순)', await pg.evaluate(() => S.rfp?.docs?.length === 3 && S.rfp.text.indexOf('(제안요청서)') < S.rfp.text.indexOf('(과업지시서)')));
  await C('[data-rfpdel="0"]'); await pg.waitForTimeout(500);
  ok('문서 하나 빼기', await pg.evaluate(() => S.rfp?.docs?.length === 2));
  await C('summary:has-text("본문 붙여 넣기")'); await pg.fill('#paste', rfpText); await C('#pasteGo'); await pg.waitForTimeout(500);
  await shot('2_rfp');
  // 3 분석
  await step('spec'); await C('#doSpec'); await pg.waitForTimeout(800);
  ok('RFP 분석(명세)', await pg.evaluate(() => (S.spec?.toc || []).length > 0), await pg.evaluate(() => `목차 ${(S.spec?.toc || []).length}`));
  // 4 전략
  await step('strategy'); await shot('3_strategy');
  ok('입찰 전략 판단표', (await txt('#app')).includes('판단'));
  // 5 기획
  await step('plan'); await pg.selectOption('#bidder', 'visang'); await pg.waitForTimeout(400);
  await C('#doPlan'); await pg.waitForTimeout(800);
  ok('1차 기획', await pg.evaluate(() => !!S.plan?.win_themes));
  await C('#approve'); await pg.waitForTimeout(400);
  ok('기획 승인', await pg.evaluate(() => S.plan?.approved === true));
  // 6 집필
  await step('write'); ok('그림 구조 전에는 골격 잠김', await pg.locator('#doScaffold').isDisabled());
  await step('plan'); await C('#figDraft'); await pg.waitForTimeout(500);
  ok('그림 구조: 절마다 추천', await pg.evaluate(() => S.plan.figs.rows.length === S.spec.toc.length && S.plan.figs.rows.every(r => r.form)));
  await pg.fill('#figScene', ''); await pg.press('#figScene', 'Tab'); await pg.waitForTimeout(400); ok('그림 구조: 새 장면 없으면 확정 못 함', await pg.locator('#figOk').isDisabled());
  await pg.fill('#figScene', '<b>섬 학교</b>에 찾아가는 하루'); await pg.press('#figScene', 'Tab'); await pg.waitForTimeout(400);
  await pg.selectOption('[data-ff="0"]', '사진'); await pg.waitForTimeout(400); await shot('6_figs'); await C('#figOk'); await pg.waitForTimeout(400);
  ok('그림 구조 확정', await pg.evaluate(() => figReady() && figPrompt(S.plan.figs.rows[0].at).includes('사진') && figPrompt(S.plan.figs.rows.find(r => r.form === '도식').at).includes('주 그림')));
  await step('write'); await C('#doScaffold'); await pg.waitForTimeout(1200);
  const nsec = await pg.evaluate(() => S.sections.length);
  ok('골격 만들기', nsec > 0, `절 ${nsec}개 · 쪽 ${await pg.evaluate(() => S.sections.reduce((a, s) => a + s.pages.length, 0))}`);
  const ids = await pg.evaluate(() => S.sections.slice(0, 3).map(s => s.id));
  for (const id of ids) { await C(`[data-draft="${id}"]`); await pg.waitForFunction(i => S.sections.find(s => s.id === i)?.status === '초안' && !S.busy, id, { timeout: 15000 }).catch(() => {}); }
  ok('AI 초안 3개 절', await pg.evaluate(ids => ids.every(i => S.sections.find(s => s.id === i)?.status === '초안'), ids));
  await C(`[data-ok="${ids[0]}"]`); await pg.waitForTimeout(300);
  ok('절 승인', await pg.evaluate(i => S.sections.find(s => s.id === i)?.status === '승인', ids[0]));
  await C(`[data-view="${ids[1]}"]`); await pg.waitForTimeout(500);
  ok('절 보기(미리보기)', ((await pg.innerHTML('#secView').catch(() => '')) || '').length > 200);
  const lk = await pg.$('#doLock'); if (lk) { await lk.click(); await pg.waitForTimeout(500); ok('수치 고정', (await txt('#lockNote')).length > 0, await txt('#lockNote')); }

  ok('쪽 목록을 먼저 잡고 빈 쪽을 다시 씀', await pg.evaluate(() => (window.__plans || 0) > 0 && (window.__fills || 0) > 0 && !S.sections.some(s => s.status === '초안' && s.pages.some(p => /세부 방안/.test(p.heading)))), await pg.evaluate(() => JSON.stringify([window.__plans, window.__fills])));
  // 6-1 외부 AI 카드 없음 · 예전에 가져온 초벌 절은 Claude 검수
  ok('외부 무료 AI 초벌 카드 없음', !(await pg.$('#seedCard')) && await pg.evaluate(() => !!document.querySelector('#draftAll')));
  const seedId = await pg.evaluate(() => { const s = S.sections.find(x => !x.status || x.status === '골격'); s.status = '초벌'; s.pages = s.pages.map(p => ({ ...p, blocks: [{ type: 'lead', text: '초벌 글' }] })); window.__st[`projects/${S.pid}/sections/${s.id}`] = { ...s }; paint(); return s.id });
  await C(`[data-check="${seedId}"]`); await pg.waitForFunction(() => !S.sections.some(s => s.status === '초벌') && !S.busy, null, { timeout: 15000 }).catch(() => {});
  ok('Claude 검수(고친 쪽만 반영)', await pg.evaluate(id => { const s = S.sections.find(x => x.id === id); return s.status === '초안' && s.review?.changed === 1 && s.pages[0].heading === '검수된 쪽' }, seedId));
  await shot('4_write');
  await step('strategy'); { const rv = await pg.$('#doReview'); const dis = rv && await rv.isDisabled(); if (rv && !dis) { await rv.click(); await pg.waitForTimeout(800); ok('평가위원 3인 채점', await pg.evaluate(() => !!S.review), await pg.evaluate(() => S.review ? S.review.pct + '%' : S.err)); } else ok('평가위원 채점 단추', false, rv ? '비활성' : '없음'); }
  // 7 디자인
  await step('design'); await pg.waitForTimeout(1500);
  ok('미리보기 그림', (await txt('#pvInfo')).includes('쪽'), await txt('#pvInfo'));
  ok('도식 렌더(SVG)', await pg.evaluate(() => { const h = document.querySelector('#pv')?.shadowRoot?.innerHTML || document.querySelector('#pv')?.innerHTML || ''; return /<svg/.test(h) }));
  for (const m of ['summary', 'slides', 'body']) { await C(`#modeSeg [data-m="${m}"]`); await pg.waitForTimeout(700); ok('미리보기 ' + m, (await txt('#pvInfo')).includes('쪽')) }
  await C('.thbox summary'); await C('[data-th="visang24"]'); await pg.waitForTimeout(800);
  ok('테마 바꾸기(visang24)', await pg.evaluate(() => S.p.theme === 'visang24'));
  await pg.$eval('[data-dc="primary"]', e => { e.value = '#aa3300'; e.dispatchEvent(new Event('change')) }); await pg.waitForTimeout(600);
  ok('문서 색 직접 고르기', await pg.evaluate(() => themeOf('visang24').vars.primary === '#aa3300'));
  await C('#exHtml'); await pg.waitForTimeout(500);
  if (await pg.$('[data-dl]')) { ok('미작성 상태 내려받기는 먼저 알림', (await pg.textContent('.modal')).includes('쓰지 않은 절')); await C('[data-dl]'); }
  await pg.waitForTimeout(800);
  const dl1 = await pg.evaluate(() => window.__dl.slice(-1)[0]);
  ok('HTML 내려받기', dl1 && dl1.size > 10000, dl1 && `${dl1.name} ${dl1.size}자`);
  const sp = await pg.$('#doSplit'); if (sp) { await sp.click(); await pg.waitForFunction(() => !S.busy, null, { timeout: 15000 }).catch(() => {}); ok('넘친 쪽 자동 나누기 실행', !(await pg.evaluate(() => S.err)), await pg.evaluate(() => S.err)); }

  // 7-1 사진 넣기·문체 점검
  const nslot = await pg.evaluate(() => photoSlots().length);
  if (nslot) {
    await pg.setInputFiles('[data-phup="0"]', OUT + '/own.jpg'); await pg.waitForTimeout(900);
    ok('우리 사진 올리기(줄여서 저장)', await pg.evaluate(() => { const x = photoSlots()[0].it; return /^data:image\/jpeg/.test(x.src) && x.src_kind === '자사' && x.src.length < 400000 }));
    await pg.setInputFiles('#phPack', OUT + '/pack.json'); await pg.waitForTimeout(500);
    ok('사진 묶음 가져오기(위험한 주소 버림)', await pg.evaluate(() => S.photoPack.photos.length === 1));
    const evi = await pg.evaluate(() => photoSlots().findIndex((x, i) => i > 0 && EVID.test((x.it.caption || '') + ' ' + (x.it.placeholder || '') + ' ' + x.title)));
    const k = evi > 0 ? evi : (nslot > 1 ? 1 : 0);
    await C(`[data-phpick="${k}"]`); await pg.waitForTimeout(300); await C('.phpick [data-i="0"]'); await pg.waitForTimeout(300);
    if (evi > 0) { ok('실적 칸에 웹 사진이면 경고', (await txt('.modal')).includes('허위 기재')); await C('.modal [data-y]'); await pg.waitForTimeout(800); }
    ok('참고 사진 + 출처 자동 표기', await pg.evaluate(k => { const x = photoSlots()[k].it; return x.src_kind === '참고' && x.credit === '사진: Kim / CC BY 4.0' }, k));

    // 우리 사진 보관함
    await pg.fill('#lbBiz', '세종 디지털 교원 연수'); await pg.fill('#lbYear', '2025'); await C('#lbOk');
    await pg.setInputFiles('#lbFiles', [OUT + '/own.jpg', OUT + '/own.jpg']); await pg.waitForFunction(() => (S.photolib || []).length === 2, null, { timeout: 8000 }).catch(() => {});
    ok('우리 사진 보관함 올리기(여러 장)', await pg.evaluate(() => (S.photolib || []).length === 2 && S.photolib[0].consent && S.photolib[0].biz.includes('세종')));
    await C('[data-phlib="0"]'); await pg.waitForTimeout(300); await C('.phpick [data-i="0"]'); await pg.waitForTimeout(800);
    ok('보관함에서 사진 칸 채우기', await pg.evaluate(() => { const x = photoSlots()[0].it; return x.src_kind === '자사' && !!x.lib_id }));
    ok('문서에 사진·출처 그림', await pg.evaluate(() => { const r = renderDoc(assemble(), 'body', S.p.theme || 'brand').html; return r.includes('class="credit"') && /<img src="data:image\/jpeg/.test(r) }));
  } else ok('사진 칸 존재', false, '골격에 images 블록 없음');
  ok('문체 점검 규칙', await pg.evaluate(() => { const t = '사업을 통해 혁신적 시너지를 극대화할 수 있음. 나아가 🚀'; return STYLE_RX.map(([k, r]) => (t.match(r) || []).length).join(',') === '1,3,1,1,1' }));
  await shot('5_design');
  // 8 점검
  await step('qa'); await C('#doQA'); await pg.waitForTimeout(1500);
  ok('점검 점수', await pg.evaluate(() => S.qa?.score != null), await pg.evaluate(() => `${S.qa?.score}점 높음 ${S.qa?.count?.H}`));

  // 8-1 점검 고도화: 레이아웃 반복·장치표·처음 읽는 위원·문제 절 고치기
  ok('레이아웃 반복 경고', await pg.evaluate(() => (S.qa?.issues || []).some(i => i.cat === '레이아웃')));
  ok('고득점 장치 대비표', (await pg.$$('#devCard tr')).length >= 10, await txt('#devCard h2'));
  await C('#doGf'); await pg.waitForFunction(() => !!S.goldfish && !S.busy, null, { timeout: 15000 }).catch(() => {});
  ok('처음 읽는 위원 3명 검토', await pg.evaluate(() => (S.goldfish?.reviewers || []).length === 1), await pg.evaluate(() => S.err));
  const before = await pg.evaluate(() => S.qa.score);
  await C('#doFix'); await pg.waitForFunction(() => (document.querySelector('#fixNote')?.textContent || '').includes('→') && !S.busy, null, { timeout: 180000 }).catch(() => {}); await pg.waitForTimeout(500);
  ok('문제 절 고치기(고칠 쪽만) + 다시 점검', await pg.evaluate(() => S.sections.filter(s => s.fixes?.n).length > 0 && S.sections.some(s => s.pages[0].heading === '고친 쪽')), `점검 ${before} → ${await pg.evaluate(() => S.qa.score)}`);
  await shot('6_qa');
  // 9 제출
  await step('submit'); const sd = await pg.$('#doSubmit') || await pg.$('#subAI'); if (sd) { await sd.click(); await pg.waitForTimeout(800) }
  ok('제출 서류 목록', await pg.evaluate(() => !!S.submit?.docs), sd ? '' : '단추 id 확인 필요');
  await shot('7_submit');
  // 10 수주 후 실행
  await step('execute'); await pg.waitForTimeout(500);
  ok('운영 준비물 미리보기', (await pg.$$('#app .kitpv, #app [data-kit], #app .kit')).length >= 1 || (await txt('#app')).includes('현수막'));
  const kd = await pg.$('#kitDl'); if (kd) { await kd.click(); await pg.waitForTimeout(400); ok('운영 준비물 내려받기', (await pg.evaluate(() => window.__dl.slice(-1)[0]?.name || '')).includes('운영준비물')) }
  const bc = await pg.$('#bCsv'); if (bc) { await bc.click(); await pg.waitForTimeout(300); ok('예산 배분표 CSV', (await pg.evaluate(() => window.__dl.slice(-1)[0]?.name || '')).includes('예산')) }
  await shot('8_execute');
  // 11 홈 복귀 경로
  await C('#crumb [data-home]'); await pg.waitForTimeout(500); ok('위 경로의 책장', await pg.evaluate(() => !S.pid));
  await C(`.wip [data-open="${pid}"]`); await pg.waitForTimeout(600); ok('책장 목록에서 다시 열기', await pg.evaluate(p => S.pid === p, pid));
  await C('#crumb [data-home]'); await pg.waitForTimeout(400); ok('경로의 책장', await pg.evaluate(() => !S.pid));
  await C('.bk[data-open]'); await pg.waitForTimeout(600); await C('#logos'); await pg.waitForTimeout(400); ok('로고 누르면 홈', await pg.evaluate(() => !S.pid));
  await C('.bk[data-open]'); await pg.waitForTimeout(600); await pg.goBack(); await pg.waitForTimeout(600); ok('브라우저 뒤로 가기 → 홈', await pg.evaluate(() => !S.pid));
  await C('.bk[data-open]'); await pg.waitForTimeout(600); await C('.pager [data-go]'); await pg.waitForTimeout(300); ok('아래 이전/다음 단추', await pg.evaluate(() => !!S.step));
  // 12 새 프로젝트 직접 만들기(Enter)
  await C('#btnHome'); await pg.waitForTimeout(400); await pg.fill('#npTitle', '시험 사업 직접 만들기'); await pg.press('#npTitle', 'Enter'); await pg.waitForTimeout(700);
  ok('직접 만들기(Enter)', await pg.evaluate(() => S.p?.title === '시험 사업 직접 만들기'));

  // 13 프로젝트 관리: 복제·이름·휴지통·되살리기·영구 삭제, 독서(기본) 보호
  await C('#btnHome'); await pg.waitForTimeout(400);
  const readId = pid; // 독서 공고로 만든 프로젝트 = 기본(보호)
  ok('독서 프로젝트: 삭제 단추 없음', !(await pg.$(`#mgrCard [data-del="${readId}"]`)) && (await txt('#mgrCard')).includes('삭제 불가'));
  await pg.evaluate(id => trashProject(id), readId); await pg.waitForTimeout(400);
  ok('독서 프로젝트: 함수로 지워도 막힘', (await txt('.modal')).includes('지울 수 없습니다') && await pg.evaluate(id => !window.__st['projects/' + id].deletedAt, readId));
  await C('.modal [data-x]');
  await C(`#mgrCard [data-copy="${readId}"]`); await pg.waitForTimeout(300); await pg.fill('#cpT', '복제 시험 사업'); await C('.modal [data-ok]'); await pg.waitForTimeout(1500);
  const cid = await pg.evaluate(() => S.pid);
  ok('복제(절 포함)', cid && cid !== readId && await pg.evaluate(() => S.sections.length > 0 && S.p.title === '복제 시험 사업' && !!S.spec), cid);
  ok('복제본은 삭제 단추 있음', !!(await pg.$('#topTools [data-del]')));
  await C('#topTools [data-del]'); await pg.waitForTimeout(500);
  ok('삭제 전 주의 안내', (await txt('.modal')).includes('주의') && (await txt('.modal')).includes('절'));
  await C('.modal [data-ok]'); await pg.waitForTimeout(600);
  ok('휴지통으로 옮김 → 홈', await pg.evaluate(id => !S.pid && !!window.__st['projects/' + id].deletedAt && !S.projects.find(p => p.id === id), cid));
  await C('#mgrCard summary'); await C(`[data-restore="${cid}"]`); await pg.waitForTimeout(500);
  ok('되살리기', await pg.evaluate(id => !!S.projects.find(p => p.id === id), cid));
  await C(`#mgrCard [data-del="${cid}"]`); await pg.waitForTimeout(400); await C('.modal [data-ok]'); await pg.waitForTimeout(500);
  await C('#mgrCard summary'); await C(`[data-purge="${cid}"]`); await pg.waitForTimeout(300);
  ok('영구 삭제: 입력 전 단추 잠김', await pg.$eval('.modal [data-ok]', e => e.disabled));
  await pg.fill('#pgConf', '삭제'); await C('.modal [data-ok]'); await pg.waitForTimeout(1200);
  ok('영구 삭제: 절·자료까지 지움', await pg.evaluate(id => !Object.keys(window.__st).some(k => k.startsWith('projects/' + id)), cid));
  ok('독서 프로젝트 그대로', await pg.evaluate(id => !!window.__st['projects/' + id] && Object.keys(window.__st).filter(k => k.startsWith('projects/' + id + '/sections/')).length > 0, readId));
  const other = await pg.evaluate(() => S.projects.find(p => p.title === '시험 사업 직접 만들기')?.id);
  await C(`#mgrCard [data-ren="${other}"]`); await pg.waitForTimeout(300); await pg.fill('#rnT', '이름 바꾼 사업'); await pg.press('#rnT', 'Enter'); await pg.waitForTimeout(500);
  ok('이름 바꾸기', await pg.evaluate(id => S.projects.find(p => p.id === id)?.title === '이름 바꾼 사업', other));
  await shot('9_manage');

  // 13-2 배움 노트: 결과 → 다음 기획·집필, 끄기·지우기, 무료 AI 초벌에는 안 감
  await pg.evaluate(async () => { await learnOutcome('- 선발 기준을 먼저 보임\n<img src=x onerror=1>', '강사 일정이 늦게 정해짐'); await learnSave({ id: 'note-t', kind: '규칙', text: '물량표를 앞쪽에 둔다' }) });
  ok('배움 노트: 결과 저장이 다음 기획·집필로', await pg.evaluate(() => { const p = PLAN_PROMPT({}, '', {}), l = learnPrompt(); return S.learned.length >= 4 && p.includes('선발 기준을 먼저 보임') && l.indexOf('물량표') < l.indexOf('강사 일정') }));
  await C('#topTools [data-tile="std"]'); await C('[data-stab="learn"]'); ok('배움 노트: 화면·이스케이프', await pg.locator('[data-lon]').count() >= 4 && await pg.locator('.secrow img').count() === 0);
  { const bad = []; for (const t of await pg.$$eval('[data-stab]', e => e.map(x => x.dataset.stab))) { await C(`[data-stab="${t}"]`); await pg.waitForTimeout(150); if (/\$\{|undefined|NaN|\[object/.test(await pg.evaluate(() => document.body.innerText))) bad.push(t) }
    ok('표준안 탭: 코드·빈 값이 글자로 새지 않음', !bad.length, bad.join(',')); await C('[data-stab="learn"]') }
  await C('[data-lon="note-t"]'); await pg.waitForTimeout(300); ok('배움 노트: 끄면 안 씀', await pg.evaluate(() => !learnPrompt().includes('물량표')));
  await C('[data-ldel="note-t"]'); await C('[data-ldel="note-t"]'); await pg.waitForTimeout(300); ok('배움 노트: 지우기', await pg.evaluate(() => !S.learned.some(x => x.id === 'note-t') && !window.__st['learned/note-t']));
  ok('배움 노트: 바꾼 그림에서 관계를 배움', await pg.evaluate(async () => { const a = await figMatch('강사 배정표', 3), b = await figMatch('강사 배정표', 3, 0, [], '', [{ w: ['배정표'], g: '공간과 배치', no: a[0] }, { w: ['배정표'], g: '공간과 배치', no: a[0] }]); return !b.includes(a[0]) && b.some(k => STDISO.list.find(m => m.id === k).g === '공간과 배치') }));

  // 14 ▶ 전체 진행: 새 프로젝트 + RFP 만 넣고 한 번에
  await C('#btnHome'); await pg.waitForTimeout(400); await pg.fill('#npTitle', '전체 진행 시험'); await pg.press('#npTitle', 'Enter'); await pg.waitForTimeout(800);
  await C('summary:has-text("본문 붙여 넣기")'); await pg.fill('#paste', rfpText); await C('#pasteGo'); await pg.waitForTimeout(500);
  await C('#btnAuto'); await pg.waitForTimeout(300);
  ok('전체 진행: 시작 전 안내(예상 횟수)', (await txt('.modal')).includes('예상 AI 작업'));
  await C('#aoApprove'); await C('.modal [data-ok]');
  await pg.waitForFunction(() => !AUTO.on && AUTO.steps.length, null, { timeout: 120000 }).catch(() => {});
  const res = await pg.evaluate(() => ({ steps: AUTO.steps.map(x => x.name + ':' + x.st).join(' '), spec: !!S.spec, ok: S.plan?.approved, n: S.sections.length, left: S.sections.filter(s => !s.status || s.status === '골격').length, qa: S.qa?.score, sub: !!S.submit?.docs, note: AUTO.note }));
  ok('전체 진행: 분석→기획 승인→골격→모든 절 초안→점검→제출 목록', res.spec && res.ok && res.n > 0 && res.left === 0 && res.qa != null && res.sub && !/:(err|wait)/.test(res.steps), JSON.stringify(res).slice(0, 260));
  await shot('10_auto');
  // 승인 대기에서 멈추는지
  await C('#btnHome'); await pg.waitForTimeout(400); await pg.fill('#npTitle', '승인 대기 시험'); await pg.press('#npTitle', 'Enter'); await pg.waitForTimeout(800);
  await C('summary:has-text("본문 붙여 넣기")'); await pg.fill('#paste', rfpText); await C('#pasteGo'); await pg.waitForTimeout(500);
  await C('#btnAuto'); await pg.waitForTimeout(300); await C('.modal [data-ok]');
  await pg.waitForFunction(() => !AUTO.on && AUTO.steps.length, null, { timeout: 60000 }).catch(() => {});
  ok('전체 진행: 자동 승인 끄면 기획 뒤 멈춤', await pg.evaluate(() => AUTO.steps.find(x => x.name === '기획 승인')?.st === 'wait' && S.sections.length === 0));
  ok('전체 진행: 승인 대기에서는 한 번에 이어 가는 버튼', (await pg.textContent('#autoAgain')).includes('승인하고') && (await pg.textContent('#autoPanel h3')).includes('내 확인 대기'));
  await C('#approve'); await pg.waitForTimeout(400); await C('#autoAgain');
  await pg.waitForFunction(() => !AUTO.on, null, { timeout: 60000 }).catch(() => {});
  ok('전체 진행: 그림 구조에서 멈춤', await pg.evaluate(() => AUTO.steps.find(x => x.name === '그림 구조')?.st === 'wait' && S.sections.length === 0));
  await C('#figOk'); await pg.waitForTimeout(400); await C('#autoAgain');
  await pg.waitForFunction(() => !AUTO.on, null, { timeout: 120000 }).catch(() => {});
  ok('전체 진행: 이어서 진행', await pg.evaluate(() => S.sections.length > 0 && AUTO.steps.every(x => x.st === 'ok' || x.st === 'skip')));
  // 단추만 두 번 눌러 끝까지 가는지(승인·그림 확정을 따로 하지 않음)
  await C('#autoClose'); await C('#btnHome'); await pg.waitForTimeout(400); await pg.fill('#npTitle', '단추만 누르는 시험'); await pg.press('#npTitle', 'Enter'); await pg.waitForTimeout(800);
  await C('summary:has-text("본문 붙여 넣기")'); await pg.fill('#paste', rfpText); await C('#pasteGo'); await pg.waitForTimeout(500);
  await C('#btnAuto'); await pg.waitForTimeout(300); await C('.modal #aoFix'); await C('.modal [data-ok]');
  for (let k = 0; k < 3; k++) { await pg.waitForFunction(() => !AUTO.on && AUTO.steps.length, null, { timeout: 120000 }).catch(() => {}); if (await pg.evaluate(() => AUTO.steps.every(x => x.st === 'ok' || x.st === 'skip'))) break; await C('#autoAgain'); await pg.waitForTimeout(600); }
  ok('전체 진행: 단추만 눌러 끝까지', await pg.evaluate(() => S.sections.length > 0 && AUTO.steps.every(x => x.st === 'ok' || x.st === 'skip')), await pg.evaluate(() => AUTO.steps.map(x => x.name + ':' + x.st).join(' ') + ' | ' + AUTO.note));
  ok('전체 진행: 끝나면 완료 표시, 다시 받기 단추 없음', await pg.evaluate(() => document.querySelector('#autoPanel h3').textContent.includes('완료') && document.querySelector('#autoAgain').hidden));
  ok('전체 진행: 안 켠 다듬기 단계는 안 함', await pg.evaluate(() => AUTO.steps.find(x => x.name === '문제 절 고치기').msg === '안 함(선택)'));
  // 승인한 절은 두 번 눌러야 다시 쓰고, 이전본으로 되돌릴 수 있다
  const und = await pg.evaluate(async () => {
    AUTO.steps = []; autoPanel(); await go('write'); const id = S.sections[0].id;
    await save(P('sections', id), { pages: S.sections[0].pages.map((p, i) => i ? p : { ...p, heading: '손으로 고친 제목' }), status: '승인' }, true); await new Promise(r => setTimeout(r, 500)); paint();
    document.querySelector(`[data-draft="${id}"]`).click(); await new Promise(r => setTimeout(r, 300));
    const first = S.sections[0].pages[0].heading;
    document.querySelector(`[data-draft="${id}"]`).click(); await new Promise(r => setTimeout(r, 800));
    for (let i = 0; i < 200 && (S.busy || JOBS); i++) await new Promise(r => setTimeout(r, 100));
    paint(); const u = document.querySelector(`[data-undo="${id}"]`); if (u) u.click(); await new Promise(r => setTimeout(r, 600));
    return { first, undo: !!u, after: S.sections[0].pages[0].heading, st: S.sections[0].status };
  });
  ok('덮어쓰기 확인·이전본 되돌리기', und.first === '손으로 고친 제목' && und.undo && und.after === '손으로 고친 제목' && und.st === '승인', JSON.stringify(und));
  // 작업 중에는 다른 화면으로 바로 옮기지 않는다
  const lv = await pg.evaluate(async () => { const pid = S.pid; S.busy = '시험'; goHome(); const r = { same: S.pid === pid, ask: !!document.querySelector('[data-leave]') }; document.querySelector('.modal-bg [data-x]')?.click(); S.busy = ''; return r; });
  ok('작업 중 이동은 먼저 묻기', lv.same && lv.ask, JSON.stringify(lv));
  // 한 번 멈춘 뒤에도 다음 작업은 돌고, 진행 창은 그 프로젝트에만 보인다
  const st2 = await pg.evaluate(async () => { AUTO.stop = true; let seen; await job(async () => { seen = AUTO.stop; }); AUTO.pid = 'other'; AUTO.steps = [{ name: 'x', st: 'ok' }]; autoPanel(); const hidden = !document.querySelector('#autoPanel'); AUTO.steps = []; return { seen, hidden }; });
  ok('멈춘 뒤 새 작업은 다시 돎·다른 프로젝트에 진행 창 없음', st2.seen === false && st2.hidden, JSON.stringify(st2));
  // 승인한 절은 쪽수 줄이기에서 빠진다
  const cp = await pg.evaluate(async () => { const s = S.sections[0], lim = S.spec.page_limit, n = s.pages.length; const real = C.sample.json; C.sample.json = async () => ({ pages: [{ heading: '줄임', blocks: [] }] });
    await save(P('sections', s.id), { status: '승인' }, true); await new Promise(r => setTimeout(r, 400)); S.spec.page_limit = S.sections.length + 3; await compressToLimit(); await new Promise(r => setTimeout(r, 500));
    const r = { same: S.sections[0].pages.length === n, err: S.err }; S.spec.page_limit = lim; S.err = ''; C.sample.json = real; return r; });
  ok('승인한 절은 줄이지 않음', cp.same, JSON.stringify(cp));
  // 수동 작업이 끝나면 전체 진행 단추가 다시 눌리고, 작업 중에는 전체 진행이 겹쳐 돌지 않는다
  const bt = await pg.evaluate(async () => { AUTO.steps = []; await draftSection(S.sections[1].id); await new Promise(r => setTimeout(r, 500)); const free = !document.querySelector('#btnAuto').disabled;
    S.busy = '시험'; await runAll({}); const blocked = !AUTO.on && !AUTO.steps.length; S.busy = ''; paint(); return { free, blocked }; });
  ok('작업 뒤 단추 복귀·겹쳐 실행 안 함', bt.free && bt.blocked, JSON.stringify(bt));
  // Claude 가 바쁘면 자동으로 다시 시도한다
  const rt = await pg.evaluate(async () => { const real = C.sample.json; let n = 0; C.sample.json = async (...a) => { if (n++ < 2) throw { code: 'rate_limited' }; return { ok: 1 }; }; AUTO.on = true; AUTO.stop = false; AUTO.backoff = [1, 1, 1];
    try { const r = await ask('시험', 'x'); return { n, ok: r.ok }; } catch (e) { return { n, err: e.code }; } finally { AUTO.on = false; delete AUTO.backoff; C.sample.json = real; paint(); } });
  ok('요청 과다는 자동 재시도', rt.ok === 1 && rt.n === 3, JSON.stringify(rt));
  // 다듬기 단계는 건너뛸 수 있고 결과물까지 간다
  await pg.evaluate(() => { AUTO.steps = []; autoPanel(); }); await C('#btnHome'); await pg.waitForTimeout(400); await pg.fill('#npTitle', '건너뛰기 시험'); await pg.press('#npTitle', 'Enter'); await pg.waitForTimeout(800);
  await C('summary:has-text("본문 붙여 넣기")'); await pg.fill('#paste', rfpText); await C('#pasteGo'); await pg.waitForTimeout(500);
  await C('#btnAuto'); await pg.waitForTimeout(300);
  ok('전체 진행: 위원 검토·고치기는 기본 켜짐', await pg.evaluate(() => document.querySelector('#aoFix').checked));
  await pg.evaluate(() => { window.__gf = runGoldfish; runGoldfish = async () => { await new Promise(r => setTimeout(r, 2500)); S.err = '시험 실패'; }; });
  await C('.modal [data-ok]');
  for (let k = 0; k < 3; k++) { await pg.waitForFunction(() => (!AUTO.on && AUTO.steps.length) || document.querySelector('#autoSkip'), null, { timeout: 120000 }).catch(() => {}); if (await pg.$('#autoSkip')) break; await C('#autoAgain'); await pg.waitForTimeout(600); }
  await C('#autoSkip').catch(() => {});
  await pg.waitForFunction(() => !AUTO.on, null, { timeout: 120000 }).catch(() => {});
  ok('전체 진행: 다듬기 단계를 건너뛰고 끝까지', await pg.evaluate(() => AUTO.steps.find(x => x.name === '처음 읽는 위원 검토')?.st === 'skip' && AUTO.steps.at(-1).st === 'ok'), await pg.evaluate(() => AUTO.steps.map(x => x.name + ':' + x.st).join(' ') + ' | ' + AUTO.note));
  await pg.evaluate(() => { runGoldfish = window.__gf; });
  // 끊긴 절(일부 쪽만 씀)은 남은 쪽만 이어 쓴다
  const resume = await pg.evaluate(async () => {
    const s = clone(S.sections.find(x => (x.pages || []).length >= 4) || S.sections[0]);
    const blank = () => ({ heading: '[작성] 세부 방안 9', blocks: [{ type: 'lead', text: '[작성]' }] });
    const keep = JSON.stringify(s.pages[0]); s.pages[s.pages.length - 1] = blank();
    await save(P('sections', s.id), { pages: s.pages, status: '초안' }, true); await new Promise(r => setTimeout(r, 400));
    const before = unwritten(S.sections.find(x => x.id === s.id)); await draftSection(s.id); await new Promise(r => setTimeout(r, 400));
    const now = S.sections.find(x => x.id === s.id);
    return { before, after: unwritten(now), same: JSON.stringify(now.pages[0]) === keep, err: S.err };
  });
  ok('끊긴 절은 남은 쪽만 이어 씀', resume.before && !resume.after && resume.same, JSON.stringify(resume));
  ok('페이지 오류 없음', errs.length === 0, errs.slice(0, 5).join(' | '));
  console.log(log.join('\n')); console.log(fail.join('\n')); console.log(`통과 ${log.length} / 실패 ${fail.length}`);
  await b.close();
})();
