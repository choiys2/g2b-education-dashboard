// 제안서 스튜디오: HTML → PDF (+선택: 앞쪽 N장 미리보기 PNG). 결과 요약 JSON 한 줄을 stdout 으로.
// node pdf.cjs <in.html> <out.pdf> [shotsDir N]
const { chromium } = require('playwright');
const path = require('path');
const fs = require('fs');
(async () => {
  const [inp, out, shotsDir, nShots] = process.argv.slice(2);
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1200, height: 1600 } });
  await page.goto('file://' + path.resolve(inp), { waitUntil: 'networkidle', timeout: 120000 }).catch(() => {});
  await page.waitForSelector('body[data-ready="1"]', { timeout: 60000 }).catch(() => {});
  const info = await page.evaluate(() => {
    const pgs = [...document.querySelectorAll('.pg')];
    return {
      pages: pgs.length,
      overflow: pgs.map((p, i) => ({ i: i + 1, px: +(p.dataset.overflow || 0), sid: p.dataset.sid || '' })).filter(x => x.px > 0),
      // 아래 빈 공간(%): 본문 마지막 요소 아래가 얼마나 비었는지(사람 제작 기준본은 거의 0, 2026-12-13)
      empty: pgs.map((p, i) => {
        const b = p.querySelector('.body'); if (!b || p.dataset.kind !== 'content') return null;
        const R = b.getBoundingClientRect(); let mx = R.top;
        b.querySelectorAll('*').forEach(e => { const q = e.getBoundingClientRect(); if (q.height > 0 && q.width > 0) mx = Math.max(mx, q.bottom); });
        return { i: i + 1, pct: Math.max(0, Math.round((R.bottom - mx) / R.height * 100)), sid: p.dataset.sid || '' };
      }).filter(x => x && x.pct >= 25),
      fonts: [...document.fonts].filter(f => f.status === 'loaded').map(f => f.family).filter((v, i, a) => a.indexOf(v) === i),
    };
  });
  await page.emulateMedia({ media: 'print' });
  await page.pdf({ path: out, preferCSSPageSize: true, printBackground: true });
  if (shotsDir && +nShots > 0) {
    fs.mkdirSync(shotsDir, { recursive: true });
    await page.emulateMedia({ media: 'screen' });
    const els = await page.$$('.pg');
    for (let i = 0; i < Math.min(+nShots, els.length); i++) {
      await els[i].screenshot({ path: path.join(shotsDir, `p${String(i + 1).padStart(3, '0')}.png`) });
    }
  }
  await browser.close();
  console.log(JSON.stringify(info));
})().catch(e => { console.error(e && e.stack || e); process.exit(1); });
