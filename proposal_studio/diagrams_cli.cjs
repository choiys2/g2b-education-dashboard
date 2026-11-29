// render.py 가 부르는 도식 변환기: stdin = {icons, blocks:[...]} → stdout = [html,...]
const D = require("./diagrams.js");
let s = ""; process.stdin.on("data", d => s += d).on("end", () => {
  const j = JSON.parse(s); D.setIcons(j.icons || {});
  process.stdout.write(JSON.stringify((j.blocks || []).map(b => b.__icon ? D.iconHtml(b.__icon, b.size) : D.render(b))));
});
