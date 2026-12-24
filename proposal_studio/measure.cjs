// 제안서 스튜디오: 블록 높이 측정(pack.py 용). node measure.cjs <in.html> → JSON 한 줄
const { chromium } = require('playwright');
const path = require('path');
(async () => {
  const [inp] = process.argv.slice(2);
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1200, height: 1600 } });
  await page.goto('file://' + path.resolve(inp), { waitUntil: 'networkidle', timeout: 120000 }).catch(() => {});
  await page.waitForSelector('body[data-ready="1"]', { timeout: 60000 }).catch(() => {});
  const out = await page.evaluate(() => [...document.querySelectorAll('.pg[data-kind="content"]')].map(pg => {
    const b = pg.querySelector('.body'); const cs = getComputedStyle(b);
    const ph = b.querySelector(':scope > .ph');
    const blks = [...b.querySelectorAll(':scope > .blk')].map(w => {
      const r = { h: w.getBoundingClientRect().height };
      const t = w.querySelector(':scope > div > table.t, :scope > table.t');
      if (t) { r.rows = [...t.querySelectorAll('tr')].map(tr => tr.getBoundingClientRect().height); }
      const ul = w.querySelector(':scope > div > ul.bl');
      if (ul) { r.lis = [...ul.children].map(li => li.getBoundingClientRect().height); }
      return r;
    });
    const rowsN = [...b.querySelectorAll('table.t tr')].length;
    const last = [...b.children].reduce((mx, c) => Math.max(mx, c.getBoundingClientRect().bottom), 0) - b.getBoundingClientRect().top - parseFloat(cs.paddingTop);
    return { rowsN, usedPx: last, sid: pg.dataset.sid, cap: b.clientHeight - parseFloat(cs.paddingTop) - parseFloat(cs.paddingBottom), gap: parseFloat(cs.rowGap) || 0,
             ph: ph ? ph.getBoundingClientRect().height : 0, blks };
  }));
  await browser.close();
  console.log(JSON.stringify(out));
})().catch(e => { console.error(e && e.stack || e); process.exit(1); });
