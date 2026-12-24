// 표준안 ver2 화면 시험(가상 자료): 고르기·고치기·오류 안내·절에 넣기·빼기·저장. node e2e_std.cjs <빌드 html> <캡처 폴더>
const { chromium } = require('playwright'); const [HTML, OUT] = process.argv.slice(2); const log = []; let bad = 0;
const ok = (n, c, x) => { if (!c) bad++; log.push((c ? '✅ ' : '❌ ') + n + (x ? ' — ' + x : '')) };
(async () => {
  const b = await chromium.launch(), pg = await b.newPage({ viewport: { width: 1366, height: 900 } }), errs = [];
  pg.on('pageerror', e => errs.push(e.message+' '+(e.stack||'').split('\n').slice(1,4).join(' ')));
  await pg.addInitScript(() => {
    const st = { 'projects/a': { id: 'a', title: '가상 연수 사업', theme: 'visang24', updated: '2027-01-01', chapters: [{ no: '1', title: '사업 이해', secs: ['1.1'], sections: ['1.1'] }] }, 'projects/a/sections/1.1': { id: '1.1', title: '추진 배경', status: '승인', pages: [{ heading: '첫 쪽', blocks: [{ type: 'lead', text: '첫 문장' }] }, { heading: '둘째 쪽', blocks: [] }] } }, subs = []; window.__st = st; window.__dl = [];
    const kids = c => Object.keys(st).filter(k => k.startsWith(c + '/') && k.split('/').length === c.split('/').length + 1), mk = p => ({ exists: p in st, data: () => JSON.parse(JSON.stringify(st[p])), id: p.split('/').pop() }), fire = () => setTimeout(() => subs.forEach(s => s()), 5);
    const sub = f => { subs.push(f); setTimeout(f, 5); return () => subs.splice(subs.indexOf(f), 1) }; window.__fire = fire;
    const db = { collection: c => ({ onSnapshot: cb => sub(() => cb({ docs: kids(c).map(mk) })), get: async () => ({ docs: kids(c).map(mk) }) }), doc: p => ({ onSnapshot: cb => sub(() => cb(mk(p))), get: async () => mk(p), set: async d => { st[p] = JSON.parse(JSON.stringify(d)); fire() }, update: async d => { Object.assign(st[p], JSON.parse(JSON.stringify(d))); fire() }, delete: async () => { delete st[p] } }) };
    window.claude = { use: async n => n === 'db' ? db : n === 'downloads' ? { save: async x => window.__dl.push([x.filename, x.data.length || x.data.size]) } : n === 'user' ? { me: async () => ({ name: '시험' }) } : null };
  });
  await pg.goto('file://' + HTML + '#home', { waitUntil: 'domcontentloaded' }); await pg.waitForTimeout(900);
  await pg.click('[data-tile="std"]'); await pg.waitForTimeout(200); ok('홈 타일로 열기', await pg.locator('.stdpick button').count() === 20);
  await pg.screenshot({ path: OUT + '/std_fig.png', fullPage: true });
  for (const id of await pg.$$eval('.stdpick button', a => a.map(x => x.dataset.fig))) { await pg.click(`[data-fig="${id}"]`); if (!await pg.locator('#stdOut svg').count() || !await pg.locator('#stdErr').isHidden()) ok('도식 ' + id, false) }
  ok('20종 모두 그려짐', true);
  await pg.click('[data-stab="look"]'); ok('테마 22·표지 15', await pg.locator('[data-lt]').count() === 22 && await pg.locator('[data-lc]').count() === 15);
  await pg.click('[data-lt="bk_teal"]'); await pg.click('[data-lc="folio"]'); await pg.selectOption('#lookSc', 'books'); await pg.waitForTimeout(100); ok('고른 값 표시', (await pg.innerText('#lookTx')) === '"theme": "bk_teal", "cover": "folio", "scene": "books"');
  await pg.screenshot({ path: OUT + '/std_look.png', fullPage: true }); await pg.click('[data-lc="rings"]'); ok('그림 창 없는 표지는 장면 숨김', !await pg.locator('#lookSc').count()); await pg.click('[data-stab="fig"]');
  await pg.click('[data-fig="bars"]'); await pg.fill('#stdTx', '가 | x\n나 | 3'); ok('잘못된 값 안내', /숫자/.test(await pg.innerText('#stdErr')));
  await pg.fill('#stdTx', '가나 | 7 | 7회\n<img src=x onerror=window.__x=1> | 3'); await pg.waitForTimeout(100); ok('고치면 바로 바뀜', /7회/.test(await pg.innerHTML('#stdOut'))); ok('글자는 글자로만', !(await pg.locator('#stdOut img').count()) && !await pg.evaluate(() => window.__x));
  await pg.fill('#stdTx', '가나 | 7 | 7회\n다라 | 3 | 3회'); await pg.click('#stdSvg'); await pg.click('#stdPng'); await pg.waitForFunction(() => window.__dl.length > 1 || /못/.test(document.querySelector('#stdNote').textContent), null, { timeout: 8000 }).catch(() => {}); const dl = await pg.evaluate(() => window.__dl); ok('SVG·PNG 저장', dl.length === 2 && dl.every(x => x[1] > 500), JSON.stringify(dl) + await pg.innerText('#stdNote'));
  await pg.selectOption('#stdProj', 'a'); await pg.waitForTimeout(500); ok('프로젝트를 골라도 화면·내용 유지', await pg.inputValue('#stdTx') === '가나 | 7 | 7회\n다라 | 3 | 3회');
  await pg.focus('#stdTx'); await pg.keyboard.press('End'); await pg.evaluate(() => window.__fire()); await pg.waitForTimeout(100); ok('자료가 갱신돼도 입력 유지', await pg.evaluate(() => document.activeElement.id) === 'stdTx');
  await pg.click('[data-stab="look"]'); await pg.click('[data-lt="bk_lime"]'); await pg.waitForTimeout(150); ok('프로젝트에 테마 저장', (await pg.evaluate(() => window.__st['projects/a'].std?.theme)) === 'bk_lime' && (await pg.evaluate(() => window.__st['projects/a'].theme)) === 'visang24'); await pg.click('[data-stab="fig"]'); await pg.waitForTimeout(100);
  await pg.selectOption('#stdPg', '1'); await pg.click('#stdAdd'); await pg.waitForTimeout(300);
  let s = await pg.evaluate(() => window.__st['projects/a/sections/1.1']); ok('둘째 쪽에 들어감', s.pages[1].blocks[0]?.fig === 'bars' && s.pages[0].blocks.length === 1); ok('승인 절은 초안으로', s.status === '초안');
  await pg.click('[data-stab="page"]'); ok('쪽 견본 9장', await pg.locator('.stdpages img').count() === 9); await pg.screenshot({ path: OUT + '/std_page.png', fullPage: true });
  await pg.click('[data-stab="kick"]'); ok('무기 8·유형 5', await pg.locator('[data-ka]').count() === 8 && await pg.locator('[data-kt]').count() === 5); await pg.click('[data-kt="mentor"]'); await pg.waitForTimeout(120);
  ok('유형에 맞춰 4개 고름·저장', (await pg.evaluate(() => window.__st['projects/a'].kick.picks.map(p => p.id).join())) === 'book,train,mind,branch'); await pg.fill('#kf_0_qty', ''); await pg.dispatchEvent('#kf_0_qty', 'change'); await pg.waitForTimeout(100); ok('빈칸 알림', /물량 칸이 비었습니다/.test(await pg.innerText('#kickIs')));
  await pg.fill('#kf_0_qty', '카드 <b>30</b>장'); await pg.dispatchEvent('#kf_0_qty', 'change'); await pg.waitForTimeout(100); ok('고친 값 저장·글자로만', (await pg.evaluate(() => window.__st['projects/a'].kick.picks[0].qty)) === '카드 <b>30</b>장' && !await pg.locator('#kickTx b').count()); ok('테마 저장값 유지', (await pg.evaluate(() => window.__st['projects/a'].std?.theme)) === 'bk_lime');
  ok('기획·집필에 함께 전달', await pg.evaluate(() => /카드 <b>30/.test(kickPrompt()) && /추가 제안/.test(PLAN_PROMPT({}, '', {})))); await pg.screenshot({ path: OUT + '/std_kick.png', fullPage: true });
  await pg.click('#kickFig'); await pg.waitForTimeout(120); ok('무기 → 단면 건물', /교과서 편집/.test(await pg.innerHTML('#stdOut')) && await pg.locator('#stdErr').isHidden()); await pg.screenshot({ path: OUT + '/std_kfig.png' }); await pg.click('[data-stab="kick"]'); await pg.click('[data-ka="book"]'); await pg.waitForTimeout(100); ok('빼기', (await pg.evaluate(() => window.__st['projects/a'].kick.picks.length)) === 3);
  await pg.click('[data-stab="write"]'); ok('글쓰기 7·순서 9', await pg.locator('.stdw>div').count() === 7 && await pg.locator('.stdol li').count() === 9); await pg.screenshot({ path: OUT + '/std_write.png', fullPage: true });
  await pg.click('[data-stdback]'); await pg.click('#nav [data-step="write"]'); await pg.waitForTimeout(200); await pg.click('[data-view="1.1"]'); await pg.waitForTimeout(400); ok('집필 화면 문서에 도식 표시', await pg.evaluate(() => /다라/.test(document.querySelector('#secPv')?.shadowRoot?.innerHTML || '')));
  await pg.locator('#secPv').screenshot({ path: OUT + '/std_doc.png' });
  await pg.click('#btnStd'); await pg.click('[data-stab="fig"]'); await pg.click('#stdUndo'); await pg.waitForTimeout(300); s = await pg.evaluate(() => window.__st['projects/a/sections/1.1']); ok('빼면 원래대로', s.pages[1].blocks.length === 0 && s.status === '승인');
  await pg.click('#nav [data-step="rfp"]'); await pg.waitForTimeout(150); ok('단계 메뉴로 돌아감', !await pg.locator('.stdv').count());
  for (const w of [390, 760]) { await pg.setViewportSize({ width: w, height: 844 }); await pg.evaluate(() => { document.querySelector('#btnStd').click() }); await pg.waitForTimeout(200); const o = await pg.evaluate(() => document.documentElement.scrollWidth - innerWidth); ok(`폭 ${w} 가로 넘침 없음`, o <= 1, o + 'px'); await pg.screenshot({ path: `${OUT}/std_${w}.png` }) }
  ok('화면 오류 없음', !errs.length, errs.join(' / ')); console.log(log.join('\n')); await b.close(); process.exit(bad ? 1 : 0);
})().catch(e => { console.log(log.join('\n')); console.error(e.message.slice(0, 600)); process.exit(1) });
