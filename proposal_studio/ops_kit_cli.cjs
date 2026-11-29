// ops_kit.py 가 부르는 인쇄용 PDF·PNG 생성기: job.json {info, vars, logos, out}
const { chromium } = require("playwright");
const fs = require("fs"), path = require("path");
const K = require("./ops_kit.js");
(async () => {
  const job = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
  const items = K.build(job.info, job.vars, job.logos || []);
  const b = await chromium.launch();
  const pg = await b.newPage({ deviceScaleFactor: 1 });
  const res = [];
  const one = async (id, html, w, h, suffix) => {
    const doc = `<!doctype html><html lang="ko"><head><meta charset="utf-8"><link href="https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;700;900&display=swap" rel="stylesheet"><style>@page{size:${w}mm ${h}mm;margin:0}html,body{margin:0}</style></head><body>${html}</body></html>`;
    await pg.setContent(doc, { waitUntil: "load" });
    await pg.evaluate(() => document.fonts.ready);
    const f = path.join(job.out, `${id}${suffix || ""}.pdf`);
    await pg.pdf({ path: f, width: `${w}mm`, height: `${h}mm`, printBackground: true });
    // 미리보기 PNG(긴 변 1600px)
    const scale = 1600 / Math.max(w, h) / 3.78;
    await pg.setViewportSize({ width: Math.round(w * 3.78 * scale) + 2, height: Math.round(h * 3.78 * scale) + 2 });
    await pg.evaluate(s => { document.body.style.zoom = s; }, scale);
    const png = f.replace(/\.pdf$/, ".png");
    await pg.screenshot({ path: png, clip: { x: 0, y: 0, width: Math.round(w * 3.78 * scale), height: Math.round(h * 3.78 * scale) } });
    res.push({ id: id + (suffix || ""), pdf: f, png });
  };
  const S = Object.fromEntries(K.SPECS.map(s => [s.id, s]));
  for (const id of job.items || ["kv", "tag", "tt", "book", "banner", "xb"]) {
    if (id === "tag") { for (let i = 0; i < items.tag.length; i++) await one("tag", items.tag[i], 90, 125, `_${["student", "lecturer", "staff"][i]}`); }
    else if (id === "book") await one("book", items.book, items.book_w, 297);
    else await one(id, items[id], S[id].w, S[id].h);
  }
  await b.close();
  console.log(JSON.stringify(res));
})();
