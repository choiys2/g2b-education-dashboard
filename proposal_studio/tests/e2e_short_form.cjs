// 사용자 실제 사례 재현: 5매 한도 연구계획서, [확인] 자리, 절 미지정 필수 요구, eval 의 줄표 → 전체 진행이 끝나고, 반복하지 않고, 파일이 나오는지
const { chromium } = require('playwright'); const fs = require('fs');
const [HTML, DIR] = process.argv.slice(2);
const store = JSON.parse(fs.readFileSync(DIR + "/store.json"));
const log = [], fail = []; const ok = (n, c, x) => (c ? log : fail).push((c ? '✅ ' : '❌ ') + n + (x ? ' — ' + x : ''));
(async () => {
  const b = await chromium.launch(); const pg = await b.newPage({ viewport: { width: 1366, height: 900 } });
  const errs = []; pg.on('pageerror', e => errs.push(e.message));
  await pg.addInitScript(st => {
    const subs = []; window.__st = st; window.__dl = []; window.__asks = [];
    const kids = c => Object.keys(st).filter(k => k.startsWith(c + '/') && k.split('/').length === c.split('/').length + 1);
    const mk = p => ({ exists: p in st, data: () => JSON.parse(JSON.stringify(st[p])), id: p.split('/').pop() });
    const fire = () => setTimeout(() => subs.forEach(s => s()), 5);
    const db = { collection: c => ({ onSnapshot(cb) { const f = () => cb({ docs: kids(c).map(mk) }); subs.push(f); setTimeout(f, 5); return () => { const i = subs.indexOf(f); if (i >= 0) subs.splice(i, 1) } }, get: async () => ({ docs: kids(c).map(mk) }) }),
      doc: p => ({ onSnapshot(cb) { const f = () => cb(mk(p)); subs.push(f); setTimeout(f, 5); return () => { const i = subs.indexOf(f); if (i >= 0) subs.splice(i, 1) } }, get: async () => mk(p),
        set: async d => { st[p] = JSON.parse(JSON.stringify(d)); fire() }, update: async d => { st[p] = Object.assign({}, st[p] || {}, JSON.parse(JSON.stringify(d))); fire() }, delete: async () => { delete st[p]; fire() } }) };
    let fails = 0;
    const page = (h) => ({ heading: h, blocks: [{ type: 'lead', text: h + ' 운영' }, { type: 'table', head: ['a', 'b'], rows: [['1', '2']] }] });
    const sample = { json: async (prompt) => { window.__asks.push(prompt.slice(0, 30)); await new Promise(r => setTimeout(r, 20));
      if (prompt.includes('정확히') && prompt.includes('쪽으로 줄여야')) { const n = +prompt.match(/정확히 (\d+)쪽으로/)[1]; return { pages: Array.from({ length: n }, (_, i) => page('줄인 쪽 ' + (i + 1))) } }
      if (prompt.includes('반드시 고칠 문제')) { if (fails++ === 0) throw { code: 'invalid_json' }; return { score: 60, fixes: ['고침'], pages: { '0': page('고친 쪽') } } }
      if (prompt.includes('처음 보는 평가위원 3명')) return { reviewers: [{ who: '공무원', summary: '근거 약함', issues: [{ sid: '1.2', where: '첫 쪽', problem: '용어', fix: '풀기', sev: 'M' }] }], top: ['용어'] };
      if (prompt.includes('제출 서류와 형식 규정')) return { docs: [{ name: '연구계획서', form: '서식1', copies: '1부', sign: false, note: '' }], format: ['A4'], deadline: '', how: '' };
      return {} } };
    window.claude = { use: async n => n === 'db' ? db : n === 'sample' ? sample : n === 'downloads' ? { save: async x => { window.__dl.push(x.filename) } } : null };
  }, store);
  await pg.addInitScript(() => { try { localStorage.setItem('ps:simple', '0') } catch (e) { } });
  await pg.goto('file://' + HTML + '#p-sp'); await pg.waitForTimeout(1500);
  // 점검 먼저: 쪽수·문체 오탐 확인
  await pg.click('#nav [data-stage="2"]'); await pg.click('.flow [data-flow="qa"]'); await pg.waitForTimeout(400); await pg.click('#doQA'); await pg.waitForTimeout(1500);
  const q0 = await pg.evaluate(() => ({ s: S.qa.score, c: S.qa.issues.map(i => i.sev + ':' + i.cat + '@' + i.where) }));
  ok('문체 오탐(평가항목 꼬리표의 줄표) 없음', !q0.c.some(x => x.includes('문체')), q0.c.join(' '));
  ok('쪽수: 본문 9쪽 > 5쪽(표지 제외 기준)', await pg.evaluate(() => S.qa.issues.some(i => i.cat === '규격' && i.msg.includes('본문 9쪽'))));
  ok('절 미지정 요구사항이 가장 가까운 절에 붙음', await pg.evaluate(() => S.qa.issues.filter(i => i.cat === '요구사항').every(i => i.where)));
  ok('사람이 채울 값 칸 표시', (await pg.$$('#cfCard [data-cf]')).length >= 2, await pg.textContent('#cfCard h2').catch(() => ''));
  // 전체 진행 1회차
  await pg.click('#btnAuto'); await pg.waitForTimeout(300); await pg.click('.modal [data-ok]');
  await pg.waitForFunction(() => !AUTO.on && AUTO.steps.length, null, { timeout: 180000 }).catch(() => {});
  const r1 = await pg.evaluate(() => ({ steps: AUTO.steps.map(x => x.name + ':' + x.st + (x.msg ? '(' + x.msg + ')' : '')).join(' | '), pages: contentPages(), asks: window.__asks.length, dl: window.__dl.slice(), note: AUTO.note }));
  ok('1회차: 끝까지 진행', !/:(err|wait|run)/.test(r1.steps), r1.steps);
  ok('쪽수 맞추기 → 5쪽 이하', r1.pages <= 5, r1.pages + '쪽');
  ok('결과 파일(본문·요약서) 내려받기', r1.dl.some(f => f.includes('본문')) && r1.dl.some(f => f.includes('요약서')), r1.dl.join(', '));
  ok('형식 오류 1회는 자동 재시도로 넘어감', !/오류/.test(r1.steps));
  ok('끝 안내에 사람이 할 일', r1.note.includes('사람이 할 일'), r1.note.slice(0, 200));
  // 전체 진행 2회차: 같은 일을 반복하지 않아야
  const before = r1.asks;
  await pg.click('#btnAuto'); await pg.waitForTimeout(300); await pg.click('.modal [data-ok]');
  await pg.waitForFunction(() => !AUTO.on && AUTO.steps.length, null, { timeout: 120000 }).catch(() => {});
  const r2 = await pg.evaluate(() => ({ asks: window.__asks.length, steps: AUTO.steps.map(x => x.name + ':' + x.st).join(' | ') }));
  ok('2회차: AI 재호출 없음(검토·고치기 반복 안 함)', r2.asks === before, `${before} → ${r2.asks}`);
  // 사람이 채울 값 넣기
  await pg.click('#nav [data-stage="2"]'); await pg.click('.flow [data-flow="qa"]'); await pg.waitForTimeout(400);
  const nIn = (await pg.$$('#cfCard [data-cf]')).length;
  if (nIn) { for (const i of await pg.$$('#cfCard [data-cf]')) await i.fill('확정값'); await pg.click('#cfGo'); await pg.waitForTimeout(800); await pg.click('#doQA'); await pg.waitForTimeout(1500); }
  ok('[확인] 값 채운 뒤 빈칸 높음 사라짐', await pg.evaluate(() => !S.qa.issues.some(i => i.cat === '빈칸' && i.msg.includes('[확인]'))), await pg.evaluate(() => S.qa.score + '점'));
  ok('페이지 오류 없음', errs.length === 0, errs.join(' | '));
  console.log(log.join('\n')); console.log(fail.join('\n')); console.log(`통과 ${log.length} / 실패 ${fail.length}`); await b.close();
})();
