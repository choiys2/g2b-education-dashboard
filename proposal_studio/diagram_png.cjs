// 도식 HTML 조각 → 2배 해상도 PNG (한글 파일에 그림으로 넣기 위함). 입력: job.json {css, vars, items:[html], out}
const { chromium } = require("playwright");
const fs = require("fs");
const path = require("path");
(async () => {
  const job = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
  const b = await chromium.launch();
  const pg = await b.newPage({ viewport: { width: 760, height: 1000 }, deviceScaleFactor: 2 });
  const out = [];
  for (let i = 0; i < job.items.length; i++) {
    const html = `<!doctype html><html lang="ko"><head><meta charset="utf-8"><style>${job.css} body{margin:0;background:#fff}.wrap{width:170mm;padding:2mm}</style></head><body><div class="root" style="${job.vars}"><div class="wrap" id="w">${job.items[i]}</div></div></body></html>`;
    await pg.setContent(html, { waitUntil: "load" });
    await pg.evaluate(() => document.fonts.ready);
    const f = path.join(job.out, `dg${String(i + 1).padStart(3, "0")}.png`);
    try { await (await pg.$("#w")).screenshot({ path: f, omitBackground: false }); out.push(f); } catch (e) { out.push(null); }
  }
  await b.close();
  console.log(JSON.stringify(out));
})();
