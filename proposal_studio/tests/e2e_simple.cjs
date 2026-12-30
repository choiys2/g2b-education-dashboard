// 간단히 보기(넣기 → 확인 → 받기) 시험. node e2e_simple.cjs <빌드 html> <가상 자료 폴더> <캡처 폴더>
const { chromium } = require('playwright'); const fs = require('fs');
const [HTML, FX, OUT] = process.argv.slice(2), read = f => fs.readFileSync(FX + '/' + f, 'utf8');
const spec = JSON.parse(read('keris_final/spec.json')), plan = { ...JSON.parse(read('keris_final/plan.json')), scene: '가상 학교에 강사가 찾아가는 하루' }, lib = JSON.parse(read('library/비상교육.json')), rfpText = read('keris_final/rfp.txt'), short = JSON.parse(read('store.json'));
const log = [], fail = [], ok = (n, c, x) => (c ? log : fail).push((c ? '✅ ' : '❌ ') + n + (x ? ' — ' + x : ''));
(async () => {
  const b = await chromium.launch(), pg = await b.newPage({ viewport: { width: 1366, height: 900 } }), errs = []; let clicks = 0;
  pg.on('pageerror', e => errs.push(e.message));
  await pg.addInitScript(([spec, plan, lib, short]) => {
    const st = { 'library/visang': lib, ...short, 'projects/one': { id: 'one', title: '가상 독서 연수', updated: '2027-01-02' } }, subs = []; Object.assign(window, { __st: st, __dl: [], __asks: [], __tiers: [] });
    const kids = c => Object.keys(st).filter(k => k.startsWith(c + '/') && k.split('/').length === c.split('/').length + 1), mk = p => ({ exists: p in st, data: () => JSON.parse(JSON.stringify(st[p])), id: p.split('/').pop() });
    const fire = () => setTimeout(() => subs.forEach(s => s()), 5), sub = f => { subs.push(f); setTimeout(f, 5); return () => { const i = subs.indexOf(f); if (i >= 0) subs.splice(i, 1) } };
    const db = { collection: c => ({ onSnapshot: cb => sub(() => cb({ docs: kids(c).map(mk) })), get: async () => ({ docs: kids(c).map(mk) }) }), doc: p => ({ onSnapshot: cb => sub(() => cb(mk(p))), get: async () => mk(p), set: async d => { st[p] = JSON.parse(JSON.stringify(d)); fire() }, update: async d => { st[p] = { ...(st[p] || {}), ...JSON.parse(JSON.stringify(d)) }; fire() }, delete: async () => { delete st[p]; fire() } }) };
    let seq = 0; const W = '가나다라마바사아자차카타파하', uniq = n => Array.from({ length: 60 }, (_, i) => W[(n * 7 + i * (n % 5 + 3)) % 14] + W[(n + i * i) % 14] + (n * 13 + i)).join(' ');
    const page = hd => { const n = ++seq; return { heading: hd + ' ' + n, blocks: [{ type: 'lead', text: `학교 80곳의 ${uniq(n)} 진단과 권역 배치를 다룹니다.` }, { type: 'table', head: ['항목', '값'], rows: [['진단', `${n}회`], ['강사', `${n + 3}명`]] }] } };
    const sample = { json: async (q, o) => { window.__asks.push(q.slice(0, 60)); window.__tiers.push([q.slice(0, 40), o?.modelTier]); await new Promise(r => setTimeout(r, window.__slow || 15));
      if (window.__hang && window.__hang-- > 0) return new Promise(() => { });
      if (q.includes('원문만 근거로')) return spec;
      if (q.includes('1차 기획(plan)')) { window.__planQ = q; return JSON.parse(JSON.stringify(plan)) }
      if (q.includes('운영 기준을 한 번에')) return { rules: [{ k: '저조 기준', v: '60% 미만', src: '제안' }], terms: [['모둠', '조']] };
      if (q.includes('쪽 목록을 만들어라')) return { pages: Array.from({ length: +q.match(/정확히 (\d+)개/)[1] }, () => ({ heading: '계획한 쪽 ' + ++seq })) };
      if (q.includes('본문 아래가 비어 있다')) return { pages: {} };
      if (q.includes('공공 제안서 집필가')) { window.__secQ = q; return { pages: Array.from({ length: +(q.match(/정확히 (\d+)쪽/) || [0, 1])[1] }, () => page('쪽')) } }
      if (q.includes('쪽으로 줄여야')) return { pages: Array.from({ length: +q.match(/정확히 (\d+)쪽으로/)[1] }, () => page('줄인 쪽')) };
      if (q.includes('반드시 고칠 문제')) return { score: 70, fixes: ['고침'], pages: { 0: page('고친 쪽') } };
      if (q.includes('처음 보는 평가위원 3명')) return { reviewers: [{ who: '교사', summary: '', issues: [] }], top: [] };
      if (q.includes('제출 서류와 형식 규정')) return { docs: [{ name: '제안서', form: '', copies: '1부' }], format: [] };
      return {} } };
    window.claude = { use: async n => n === 'db' ? db : n === 'sample' ? sample : n === 'downloads' ? { save: async x => window.__dl.push(x.filename) } : null };
  }, [spec, plan, lib, short]);
  const C = async s => { clicks++; await pg.click(s, { timeout: 5000 }).catch(() => fail.push('❌ 클릭 실패 ' + s)) }, W = n => pg.waitForTimeout(n), idle = () => pg.waitForFunction(() => !AUTO.on && AUTO.steps.length && !S.busy, null, { timeout: 200000 }).catch(() => fail.push('❌ 끝나지 않음'));
  const fits = async n => ok('가로 넘침 없음: ' + n, await pg.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), await pg.evaluate(() => document.documentElement.scrollWidth + '/' + innerWidth));
  const shot = async n => { await pg.screenshot({ path: `${OUT}/sm_${n}.png`, fullPage: true }); await pg.setViewportSize({ width: 390, height: 844 }); await W(250); await fits(n + ' 모바일'); await pg.screenshot({ path: `${OUT}/sm_${n}_m.png`, fullPage: true }); await pg.setViewportSize({ width: 1366, height: 900 }); await W(200); await fits(n) };
  await pg.goto('file://' + HTML + '#p-one'); await W(1200);
  ok('처음 화면은 간단히 보기 · 3칸', (await pg.$$('.smnav button')).length === 3 && !(await pg.isVisible('#btnAuto')));
  ok('RFP 전에는 시작 잠김', await pg.isDisabled('#smStart')); ok('뒤 화면 잠김', await pg.isDisabled('.smnav [data-sm="1"]') && await pg.isDisabled('.smnav [data-sm="2"]'));
  await shot('1');
  clicks = 0; await pg.setInputFiles('#file', [{ name: '제안요청서.txt', mimeType: 'text/plain', buffer: Buffer.from(rfpText) }]); await W(700);
  ok('올린 파일 보임', (await pg.textContent('.smfiles')).includes('제안요청서.txt'));
  await pg.evaluate(() => { window.__slow = 500 }); await C('#smStart'); await W(300); ok('진행 상황 표시', !!(await pg.$('#smRun .smbar')) && !(await pg.$('#autoPanel'))); await pg.evaluate(() => { window.__slow = 15 }); await idle(); await W(400);
  ok('확인 화면에서 멈춤', await pg.evaluate(() => smStep() === 1 && !S.sections.length && !S.err), await pg.evaluate(() => S.err + ' ' + AUTO.note));
  ok('주장 3개 · 절마다 그림', (await pg.$$('[data-smw][data-k="title"]')).length === 3 && (await pg.$$('[data-smf]')).length === spec.toc.length);
  await shot('2');
  // 다시 그려도 고친 값이 남고, 쓰는 중에는 다시 그리지 않는다
  await pg.fill('[data-smw="0"][data-k="title"]', '학교마다 다른 <b>주제</b>'); await pg.evaluate(() => paint()); ok('쓰는 중 다시 그리기 미룸', await pg.evaluate(() => document.activeElement?.dataset?.smw === '0'));
  await pg.fill('[data-sme="limit"]', '30'); await pg.fill('[data-sme="date"]', '2027. 2. 20.'); await pg.selectOption('[data-smf="3.1"]', '서식'); await pg.evaluate(() => { document.activeElement.blur(); paint() }); await W(400);
  ok('고친 값 유지', await pg.inputValue('[data-smw="0"][data-k="title"]') === '학교마다 다른 <b>주제</b>' && await pg.inputValue('[data-smf="3.1"]') === '서식');
  await pg.evaluate(() => { window.__hang = 0; window.__tiers = [] }); await C('#smGo'); await W(200); ok('쓰는 중에는 받기 화면', await pg.evaluate(() => smStep() === 2)); await idle(); await W(600);
  const r = await pg.evaluate(() => ({ st: AUTO.steps.map(x => x.name + ':' + x.st).join(' '), t: S.plan.win_themes[0].title, lim: S.spec.page_limit, d: S.p.submitDate, f: S.plan.figs.rows.find(x => x.at === '3.1').form, n: contentPages(), left: S.sections.filter(unwritten).length, dl: __dl.length, tiers: [...new Set(__tiers.filter(x => !/제출 서류/.test(x[0]) && !/RFP에서 제출/.test(x[0])).map(x => x[1]))], low: AUTO.low, inP: __secQ.includes('학교마다 다른'), note: AUTO.note }));
  ok('승인 한 번으로 끝까지', !/:(err|wait|run)/.test(r.st) && !r.left, r.st + ' | ' + r.note);
  ok('고친 값이 기획·본문에 들어감', r.t.startsWith('학교마다') && r.lim === 30 && r.d === '2027. 2. 20.' && r.f === '서식' && r.inP, JSON.stringify(r).slice(0, 200));
  ok('쪽수 한도 안', r.n <= 30, r.n + '쪽'); ok('본문은 가장 높은 등급', r.tiers.join() === 'complex' && !r.low, r.tiers.join());
  ok('사람이 누른 횟수 2번(시작·승인)', clicks === 2, String(clicks)); ok('끝나도 파일을 멋대로 받지 않음', r.dl === 0);
  await C('[data-smdl="body"]'); await W(500); ok('본문 받기', await pg.evaluate(() => __dl.length === 1 && __dl[0].includes('본문')));
  ok('미리보기', /\d+쪽/.test(await pg.textContent('#pvInfo')));
  const pvN = () => pg.textContent('#pvN'), n0 = await pvN(); await C('#pvF'); await W(100); const n1 = await pvN(); ok('책장 넘기듯 한 쪽씩', /^표지/.test(n0) && /^2쪽/.test(n1) && await pg.evaluate(() => [...document.querySelector('#pv').shadowRoot.querySelectorAll('.pg')].filter(p => p.offsetHeight).length === 1), n0 + ' → ' + n1); await C('#pvP'); await shot('3');
  // 지난 화면 다시 보기: 바꿀 수 없게
  await C('.smnav [data-sm="1"]'); await W(300); ok('다 쓴 뒤 확인 화면은 보기만', await pg.isDisabled('[data-smw="0"][data-k="title"]') && !(await pg.$('#smGo')));
  // 자세히 보기 오가기
  await C('#btnSimple'); await W(400); ok('자세히 보기', !!(await pg.$('.flow')) && await pg.isVisible('#btnAuto')); await C('#btnSimple'); await W(400); ok('간단히 보기로 돌아옴', !!(await pg.$('#sm')));
  // 답이 멈추면 스스로 다시 한다
  const hg = await pg.evaluate(async () => { STALL = 400; window.__hang = 1; AUTO.on = true; AUTO.low = 0; try { const v = await ask('시험 초안', 'x'); return { ok: !!v, low: AUTO.low } } catch (e) { return { e: e.code } } finally { AUTO.on = false; STALL = 300000; paint() } });
  ok('답이 멈추면 끊고 다시 시도(낮은 등급은 셈)', hg.ok && hg.low === 1, JSON.stringify(hg));
  const st = await pg.evaluate(async () => { window.__hang = 1; const p = ask('시험', 'x').then(() => 'no', e => e.code); await new Promise(r => setTimeout(r, 100)); ctl.abort(); return p }); ok('멈추기는 바로 듣기', st === 'cancelled', st);
  // 중간에 멈췄다가 이어 가기 + 짧은 계획서(채울 값·고칠 것)
  await pg.evaluate(() => { AUTO.steps = []; paint(); openProject('sp') }); await W(800); ok('본문이 있는 프로젝트는 받기 화면', await pg.evaluate(() => smStep() === 2)); await pg.evaluate(() => { window.__slow = 400 }); await C('#smGoOn'); await W(600); await C('#smStop'); await idle(); await pg.evaluate(() => { window.__slow = 15 }); await W(300);
  ok('멈춘 뒤 이어서 진행 단추', !!(await pg.$('#smGoOn')), await pg.evaluate(() => AUTO.note)); await C('#smGoOn'); await idle(); await W(500);
  ok('이어서 끝까지', await pg.evaluate(() => contentPages() <= 5 && !!S.qa), await pg.evaluate(() => AUTO.steps.map(x => x.name + ':' + x.st).join(' ')));
  // 규칙 점검: 계산·합계·기준 금액·겹친 쪽·남은 문구·다른 사업 이름
  const q = await pg.evaluate(() => { const T = '이 쪽은 학교를 찾아가 수업을 함께 짜고 결과를 나누는 과정을 설명합니다 '.repeat(8), P = (h, ...b) => ({ heading: h, blocks: b });
    const doc = { chapters: [{ sections: [{ id: 'a', title: 'a', pages: [P('예산', { type: 'table', head: ['항목', '산출 근거', '금액(원)'], rows: [['강사료', '200,000원×10명', '2,000,000'], ['교재', '7,000원×800부', '12,000,000'], ['소계', '', '14,000,000'], ['일반관리비', '576,000,000원×6%', '34,560,000'], ['합계', '', '48,000,000']] }), P('글', { type: 'lead', text: '버스 300,000원 × 4대 = 1,500,000원. 식비 9,000원×20명=180,000원. 추가 강의장 예산 반영하기. 『나루시 과학 캠프 위탁 용역』' })] }, { id: 'b', title: 'b', pages: [P('초등', { type: 'lead', text: T }), P('중등', { type: 'lead', text: T + '끝' })] }] }] };
    return runQA(doc, { toc: [] }, []).issues.filter(i => /계산|남은|겹치는/.test(i.cat)).map(i => i.sev + i.cat + ':' + i.msg) });
  const hit = x => q.filter(m => m.includes(x)).length;
  ok('점검: 산출 근거와 금액', hit('산출 근거와 금액이 다름') === 1 && hit('5,600,000') === 1, q.join(' / ')); ok('점검: 표 합계', hit('합계가 맞지 않음') === 1); ok('점검: 맞는 소계는 그냥 둠', hit('소계가') === 0);
  ok('점검: 다시 곱하기', hit('300,000원 × 4대') === 1 && hit('9,000원') === 0); ok('점검: 기준 금액', hit('576,000,000') === 1); ok('점검: 메모·다른 사업·겹친 쪽', hit('작업 메모') === 1 && hit('나루시') === 1 && hit('거의 같은 쪽') === 1);
  // 실제 Claude 로 돌려 찾은 결함(2026-12-29): 옳은 계산을 틀렸다고 하지 않기 · 쪽수 한도 안에서 맞추기 · 식별정보 삭제본 · 도식 되풀이
  const fp = await pg.evaluate(() => { const rows = [['가', '20건', '18건', '90.0%', '3.5명'], ['나', '30건', '24건', '80.0%', '2.5명'], ['합계', '50건', '42건', '84.0%', '3.0명']];
    const doc = { chapters: [{ sections: [{ id: 'a', title: 'a', pages: [{ heading: '계산', blocks: [{ type: 'lead', text: '10조×30분=5.0시간, 60 ÷ 2,000 × 100 = 3.0%, 주 2회 × 4주 + 주 1회 × 6주 = 14회, 멘토 840명×주 1회×4주=3,360건' }, { type: 'table', head: ['산식', '금액'], rows: [['1,300,000,000 × 2/100', '26,000,000']] }, { type: 'table', head: ['채널', '접수', '응답', '응답률', '1만 회당 신청'], rows }] }] }] }] }; return runQA(doc, { toc: [] }, []).issues.filter(i => /계산/.test(i.cat) && !/기준 금액/.test(i.msg)).map(i => i.msg) });
  ok('점검: 옳은 계산은 그냥 둠', !fp.length, fp.join(' / '));
  const ft = await pg.evaluate(async () => { const row = i => ['항목 ' + i, '내용을 한 줄로 적은 칸입니다', i + '회'], big = n => ({ type: 'table', head: ['가', '나', '다'], rows: Array.from({ length: n }, (_, i) => row(i)) }), id = S.sections[0].id;
    const pages = [{ heading: '넘침', blocks: [{ type: 'lead', text: '설명' }, big(14), big(14), big(14), { type: 'headbar', text: '띠' }, big(8)] }, { heading: '보통', blocks: [{ type: 'lead', text: '설명' }, big(5)] }, { heading: '보통 (계속)', blocks: [big(4), { type: 'headbar', text: '남은 띠' }] }], a = JSON.parse(JSON.stringify(pages)), b = JSON.parse(JSON.stringify(pages));
    const fa = await fitPages(id, a, null, 0), fb = await fitPages(id, b, null, 5); return { a: a.length, b: b.length, fa, fb, tail: a.concat(b).some(p => p.blocks[p.blocks.length - 1].type === 'headbar') } });
  ok('넘친 쪽: 여유가 없으면 쪽을 늘리지 않음', ft.a === 2 && ft.fa.every(v => v <= .99), JSON.stringify(ft)); ok('넘친 쪽: 여유가 있으면 나눔 · 빈 띠 없음', ft.b === 3 && ft.fb.every(v => v <= .99) && !ft.tail);
  const bl = await pg.evaluate(() => { const f = S.spec.forbid; S.spec.forbid = [{ pattern: 'x', why: '블라인드 평가: 회사명 기재 불가' }]; const y = isBlind(), h1 = blindHtml('body').html.replace(/<style[\s\S]*?<\/style>/g, ''); S.spec.forbid = []; const n = isBlind(); S.spec.forbid = f; return { y, n, left: (h1.match(/비상교육|비바샘|visang/gi) || []).length, img: h1.includes('class="lgs"') } });
  ok('식별정보 삭제본: 회사명·로고 없음', bl.y && !bl.left && !bl.img, JSON.stringify(bl));
  ok('빈칸 밑줄은 그대로, 강조는 강조로', await pg.evaluate(() => md('__월 __일') === '__월 __일' && md('__꼭 확인__').includes('<strong>') && reqCode('관련 요구사항: PTM-004([확인] 명칭)') === 'PTM-004'));
  const po = await pg.evaluate(() => { const pages = [{ heading: '모집 계획', blocks: [{ type: 'lead', text: '모집 공고를 냅니다' }] }, { heading: '민원 처리 기한', blocks: [{ type: 'lead', text: '첫 답변은 1영업일 안에 합니다' }] }, { heading: '수당 지급', blocks: [{ type: 'lead', text: '매월 15일에 지급합니다' }] }], T = pages.map(p => texts([p.heading, p.blocks]).join('').replace(/[^가-힣A-Za-z0-9]/g, '')); return [pageOf(T, pages, { at: '민원 처리 기한', msg: '' }), pageOf(T, pages, { at: '매월 15일에 지급', msg: '' }), pageOf(T, pages, { msg: '번호 2 확인' }), pageOf(T, pages, { msg: '공고 모집 시기' })].join() });
  ok('지적된 쪽 찾기', po === '1,2,2,0', po);
  ok('운영 기준표가 지시문에 들어감', await pg.evaluate(() => { const o = S.plan.rules; S.plan.rules = [{ k: '저조 기준', v: '60% 미만', src: '제안' }]; const t = rulesText(); S.plan.rules = o; return t.includes('저조 기준: 60% 미만 (제안)') && t.includes('다시 정하지 말 것') }));
  const rc = await pg.evaluate(() => { const o = S.plan.rules; S.plan.rules = [{ k: '지급일<b>', v: '매월 15일', src: '제안' }, { k: '회차', v: '10회', src: 'RFP' }]; const x = rulesCard(), q = S.goldfish; S.plan.rules = o; S.goldfish = { reviewers: [{ issues: [{ sev: 'H' }] }] }; const g = gfOpen(); S.goldfish = { ...S.goldfish, applied: true }; const g2 = gfOpen(); S.goldfish = q; return { x, g, g2 } });
  ok('운영 기준표를 사람이 볼 수 있음', /제안 1개 · RFP 1개/.test(rc.x) && rc.x.includes('지급일&lt;b&gt;'), rc.x);
  ok('위원 높음 지적이 남으면 점수가 높아도 고침', rc.g === true && rc.g2 === false);
  const wt = await pg.evaluate(async () => { const o = C.sample, on = AUTO.on, bo = AUTO.backoff; let n = 0; C.sample = { json: async () => { if (++n < 6) throw { code: 'rate_limited' }; return { ok: 1 } } }; AUTO.on = true; AUTO.backoff = [0, 0, 0, 0, 0, 0]; let r; try { r = await ask('한도 시험', 'x') } catch (e) { r = e } C.sample = o; AUTO.on = on; AUTO.backoff = bo; return { r, n, m: waitMsg(600, 590) } });
  ok('사용 한도에 걸려도 기다렸다 이어 감', wt.r?.ok === 1 && wt.n === 6 && /10분 뒤/.test(wt.m), JSON.stringify(wt));
  const ot = await pg.evaluate(() => { const o = S.sections, mk = (h, x) => ({ heading: h, done: true, blocks: [{ type: 'note', items: [x] }] }); const t = JSON.stringify(oneTag({ heading: 'x', blocks: [{ type: 'lead', text: '8일(제안) 처리' }, { type: 'table', rows: [['5명 (제안)', '3건(제안)']] }] }));
    S.sections = [{ id: '9.1', pages: [mk('매칭 일정 안내', '매칭 하루 400명 × 5일 = 2,000명'), mk('매칭 일정 계산', '매칭 하루 667명 × 3일 = 2,001명')] }]; const f = factsFor('9.1', [1]); S.sections = o; return { t, f } });
  ok('(제안) 표시는 한 쪽에 한 번', (ot.t.match(/제안/g) || []).length === 1 && ot.t.includes('3건'), ot.t);
  ok('고칠 때 다른 쪽의 값을 함께 보냄', ot.f.includes('400명') && !ot.f.includes('667명'), ot.f);
  ok('이미 쓴 도식은 다시 고르지 않게', await pg.evaluate(() => figLeft('zz', [{ done: true, blocks: [{ type: 'pyramid' }] }, {}, {}]).includes('[pyramid]')));
  // 어두운 화면·글자 크기
  const small = await pg.evaluate(() => [...document.querySelectorAll('#sm *')].filter(e => e.children.length === 0 && e.textContent.trim() && !e.closest('#pv') && parseFloat(getComputedStyle(e).fontSize) < 12).length); ok('12px 미만 글자 없음', small === 0, String(small));
  // 책장(첫 화면): 책과 목록, 파일을 놓으면 제안서 한 권이 생김
  await pg.evaluate(() => { AUTO.on = false; goHome() }); await W(400); ok('첫 화면은 책장', (await pg.$$('.shelf .bk')).length > 0 && !(await pg.isVisible('.side'))); await shot('0');
  await pg.setInputFiles('#hmFile', [{ name: '새 사업 제안요청서.txt', mimeType: 'text/plain', buffer: Buffer.from(rfpText) }]); await W(900);
  ok('책장에 RFP를 올리면 새 제안서', await pg.evaluate(() => S.p?.title === '새 사업 제안요청서' && S.p.autoName === true && !!S.rfp?.text && smStep() === 0)); ok('바로 시작할 수 있음', await pg.isEnabled('#smStart'));
  await C('#smStart'); await idle(); await W(400); ok('RFP를 읽으면 사업명으로 바뀜', await pg.evaluate(() => S.p.title === S.spec.rfp.title && !S.p.autoName), await pg.evaluate(() => S.p.title));
  ok('페이지 오류 없음', !errs.length, errs.slice(0, 4).join(' | '));
  console.log(log.join('\n')); console.log(fail.join('\n')); console.log(`통과 ${log.length} / 실패 ${fail.length}`); await b.close(); process.exit(fail.length ? 1 : 0);
})();
