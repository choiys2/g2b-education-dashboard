// 고르기판 PDF 와 화면용 작은 그림. node samples.cjs <폴더>
const { chromium } = require('playwright'), D = require('path').resolve(process.argv[2]);
(async () => {
  const b = await chromium.launch(), p = await b.newPage({ viewport: { width: 1500, height: 940 } });
  await p.goto('file://' + D + '/samples.html', { waitUntil: 'networkidle' }); await p.evaluate(() => document.fonts.ready);
  await p.pdf({ path: D + '/samples.pdf', width: '1500px', height: '940px', printBackground: true });
  for (const e of await p.$$('.shot')) await e.screenshot({ path: D + '/' + await e.getAttribute('data-n') + '.jpg', type: 'jpeg', quality: 80 });
  await b.close();
})().catch(e => { console.error(e.message); process.exit(1) });
