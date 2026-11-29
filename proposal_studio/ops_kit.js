/* 집합 연수 운영 준비물 6종 생성기 — 웹 앱 미리보기와 인쇄용 PDF(ops_kit.py → node)가 같은 코드를 쓴다.
   실제 규격(mm): 키비주얼 16:9(338.7×190.5) · 명찰 90×125 · 시간표 A4 · 교재 표지 펼침(210+세네카+210 × 297) · 현수막 1800×600 · X배너 800×1600
   글자는 모두 esc() 로 이스케이프. 색은 테마 변수(primary·secondary·accent·primary-dark). */
(function (root) {
  "use strict";
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }
  function br(s) { return esc(s).replace(/\n/g, "<br>"); }
  var SPECS = [
    { id: "kv", name: "키비주얼", w: 338.7, h: 190.5, note: "16:9 — 발표 화면·SNS·안내문 공통 이미지" },
    { id: "tag", name: "명찰", w: 90, h: 125, note: "90×125mm 목걸이 명찰(연수생·강사·운영진 3종)" },
    { id: "tt", name: "시간표", w: 210, h: 297, note: "A4 세로 — 차시·시간·내용·강사" },
    { id: "book", name: "교재 표지", w: 0, h: 297, note: "펼침면: 뒤표지 + 세네카(책등) + 앞표지" },
    { id: "banner", name: "현수막", w: 1800, h: 600, note: "1800×600mm 가로" },
    { id: "xb", name: "X배너", w: 800, h: 1600, note: "800×1600mm 세로" }
  ];
  function deco(v, w, h, k) {
    var c = [v.secondary, v.accent, v["primary-dark"]];
    var s = "";
    for (var i = 0; i < 5; i++) {
      var r = (0.12 + 0.06 * i) * Math.min(w, h), x = w * (0.62 + 0.09 * ((i * 37 + k) % 5)), y = h * (0.15 + 0.17 * ((i * 53 + k) % 5));
      s += '<circle cx="' + x.toFixed(1) + '" cy="' + y.toFixed(1) + '" r="' + r.toFixed(1) + '" fill="' + c[i % 3] + '" opacity="' + (0.18 + 0.06 * i).toFixed(2) + '"/>';
    }
    return '<svg viewBox="0 0 ' + w + " " + h + '" preserveAspectRatio="none" style="position:absolute;inset:0;width:100%;height:100%">' + s + "</svg>";
  }
  function logos(L, hmm) { return (L || []).map(function (l) { return '<img src="' + esc(l) + '" alt="" style="height:' + hmm + 'mm;width:auto;display:block">'; }).join(""); }
  function fit(t, width, max) { var L = 0; String(t).split("\n").forEach(function (l) { L = Math.max(L, l.length); }); return Math.min(max, width / Math.max(1, L * 1.02)).toFixed(1); }
  function frame(w, h, v, inner, bg) {
    return '<style>.kit,.kit *{box-sizing:border-box;word-break:keep-all;overflow-wrap:anywhere}</style><div class="kit" style="width:' + w + "mm;height:" + h + "mm;position:relative;overflow:hidden;background:" + (bg || "linear-gradient(135deg," + v["primary-dark"] + "," + v.primary + ")") + ';color:#fff;font-family:\'Noto Sans KR\',sans-serif">' + inner + "</div>";
  }
  function build(info, v, L) {
    info = info || {};
    var title = info.title || "연수명", sub = info.subtitle || "", when = info.when || "", where = info.where || "", host = info.host || "", org = info.org || "";
    var out = {};
    // 1) 키비주얼
    out.kv = frame(338.7, 190.5, v, deco(v, 338.7, 190.5, 1) +
      '<div style="position:absolute;left:18mm;top:22mm;right:120mm"><div style="font-size:9mm;font-weight:700;opacity:.85">' + esc(host) + '</div><div style="font-size:' + fit(title, 200, 19) + 'mm;font-weight:900;line-height:1.18;margin-top:6mm;letter-spacing:-.5mm">' + br(title) + '</div>' + (sub ? '<div style="display:inline-block;margin-top:8mm;background:' + v.accent + ';color:' + v["primary-dark"] + ';font-weight:800;font-size:7.5mm;padding:2mm 7mm;border-radius:20mm">' + esc(sub) + "</div>" : "") +
      '<div style="margin-top:10mm;font-size:7mm;opacity:.9">' + esc([when, where].filter(Boolean).join("  |  ")) + '</div></div><div style="position:absolute;left:0;right:0;bottom:0;height:22mm;background:#fff;display:flex;align-items:center;gap:8mm;padding:0 18mm">' + logos(L, 11) + '<span style="margin-left:auto;color:' + v["primary-dark"] + ';font-weight:800;font-size:6mm">' + esc(org) + "</span></div>");
    // 2) 명찰 3종
    var roles = [["연수생", v.primary], ["강사", v.accent], ["운영진", v["primary-dark"]]];
    out.tag = roles.map(function (r, i) {
      return frame(90, 125, v, '<div style="position:absolute;inset:0;background:#fff"></div><div style="position:absolute;left:0;right:0;top:0;height:38mm;background:linear-gradient(135deg,' + v["primary-dark"] + "," + v.primary + ');padding:9mm 7mm 0">' + deco(v, 90, 38, i + 2) +
        '<div style="position:relative;font-size:3.6mm;font-weight:700;opacity:.9">' + esc(host) + '</div><div style="position:relative;font-size:' + fit(title, 76, 5.4) + 'mm;font-weight:900;line-height:1.25;margin-top:2mm">' + br(title) + '</div></div>' +
        '<div style="position:absolute;left:7mm;right:7mm;top:52mm;color:#222;text-align:center"><div style="font-size:4mm;color:#666">소속</div><div style="border-bottom:.4mm solid #ccc;height:9mm"></div><div style="font-size:4mm;color:#666;margin-top:6mm">성명</div><div style="border-bottom:.4mm solid #ccc;height:14mm"></div></div>' +
        '<div style="position:absolute;left:0;right:0;bottom:0;height:16mm;background:' + r[1] + ';display:flex;align-items:center;justify-content:center;font-size:7mm;font-weight:900;letter-spacing:2mm">' + r[0] + "</div>");
    });
    // 3) 시간표(A4)
    var rows = info.schedule && info.schedule.length ? info.schedule : [["09:30~10:00", "등록 및 개회", "운영진"], ["10:00~11:50", "1차시 — (주제)", "(강사)"], ["11:50~13:00", "점심", ""], ["13:00~14:50", "2차시 — (주제)", "(강사)"], ["15:00~16:50", "3차시 — 실습·나눔", "(강사)"], ["16:50~17:00", "만족도 조사 및 폐회", "운영진"]];
    out.tt = frame(210, 297, v, '<div style="position:absolute;inset:0;background:#fff"></div><div style="position:absolute;left:0;right:0;top:0;height:62mm;background:linear-gradient(135deg,' + v["primary-dark"] + "," + v.primary + ');padding:16mm 16mm 0">' + deco(v, 210, 62, 4) +
      '<div style="position:relative;font-size:4.4mm;font-weight:700;opacity:.9">' + esc(host) + '</div><div style="position:relative;font-size:' + fit(title, 178, 9) + 'mm;font-weight:900;line-height:1.25;margin-top:3mm">' + br(title) + '</div><div style="position:relative;margin-top:4mm;font-size:4.2mm">' + esc([when, where].filter(Boolean).join("  |  ")) + "</div></div>" +
      '<div style="position:absolute;left:16mm;right:16mm;top:74mm;color:#222"><div style="font-size:6mm;font-weight:900;color:' + v["primary-dark"] + ';margin-bottom:4mm">연수 일정</div><table style="width:100%;border-collapse:collapse;font-size:4mm"><tr>' +
      ["시간", "내용", "강사·비고"].map(function (x) { return '<th style="background:' + v["primary-dark"] + ';color:#fff;padding:3mm;text-align:left">' + x + "</th>"; }).join("") + "</tr>" +
      rows.map(function (r, i) { return "<tr>" + r.map(function (c, j) { return '<td style="padding:3.4mm 3mm;border-bottom:.3mm solid #ddd;' + (i % 2 ? "background:#f6f8fb;" : "") + (j === 0 ? "white-space:nowrap;font-weight:700;color:" + v.primary : "") + '">' + esc(c) + "</td>"; }).join("") + "</tr>"; }).join("") +
      '</table></div><div style="position:absolute;left:16mm;right:16mm;bottom:12mm;display:flex;align-items:center;gap:6mm;color:#555;font-size:3.6mm">' + logos(L, 8) + '<span style="margin-left:auto">' + esc(org) + "</span></div>");
    // 4) 교재 표지(펼침)
    var sp = +info.spine || 10, W = 210 * 2 + sp;
    out.book = frame(W, 297, v, deco(v, W, 297, 5) +
      '<div style="position:absolute;left:0;top:0;width:210mm;height:297mm;padding:30mm 20mm;opacity:.95"><div style="font-size:5mm;font-weight:700">' + esc(org) + '</div><div style="position:absolute;left:20mm;bottom:24mm;display:flex;gap:6mm;background:#fff;padding:3mm 6mm;border-radius:2mm">' + logos(L, 9) + "</div></div>" +
      '<div style="position:absolute;left:210mm;top:0;width:' + sp + 'mm;height:297mm;background:' + v["primary-dark"] + ';display:flex;align-items:center;justify-content:center"><div style="writing-mode:vertical-rl;font-size:' + Math.min(5, sp * 0.45) + 'mm;font-weight:800;white-space:nowrap">' + esc(String(title).replace(/\n/g, " ")) + "</div></div>" +
      '<div style="position:absolute;left:' + (210 + sp) + 'mm;top:0;width:210mm;height:297mm;padding:42mm 20mm"><div style="font-size:5.2mm;font-weight:700;opacity:.9">' + esc(host) + '</div><div style="font-size:' + fit(title, 170, 13) + 'mm;font-weight:900;line-height:1.2;margin-top:6mm">' + br(title) + "</div>" + (sub ? '<div style="margin-top:6mm;font-size:6mm;font-weight:700;color:' + v.accent + '">' + esc(sub) + "</div>" : "") +
      '<div style="position:absolute;left:20mm;bottom:30mm;font-size:5mm">연수 교재 · ' + esc(when) + "</div></div>");
    out.book_w = W;
    // 5) 현수막 1800×600
    out.banner = frame(1800, 600, v, deco(v, 1800, 600, 6) +
      '<div style="position:absolute;left:90mm;top:70mm;right:90mm"><div style="font-size:48mm;font-weight:700;opacity:.9">' + esc(host) + '</div><div style="font-size:' + fit(title, 1560, 120) + 'mm;font-weight:900;line-height:1.12;margin-top:14mm;letter-spacing:-2mm">' + br(title) + '</div><div style="font-size:44mm;margin-top:20mm;opacity:.95">' + esc([when, where].filter(Boolean).join("   |   ")) + "</div></div>" +
      '<div style="position:absolute;right:90mm;bottom:40mm;display:flex;gap:40mm;background:#fff;padding:16mm 34mm;border-radius:10mm">' + logos(L, 52) + "</div>");
    // 6) X배너 800×1600
    out.xb = frame(800, 1600, v, deco(v, 800, 1600, 7) +
      '<div style="position:absolute;left:70mm;right:70mm;top:160mm"><div style="font-size:42mm;font-weight:700;opacity:.9">' + esc(host) + '</div><div style="font-size:' + fit(title, 660, 92) + 'mm;font-weight:900;line-height:1.18;margin-top:24mm;letter-spacing:-2mm">' + br(title) + "</div>" + (sub ? '<div style="display:inline-block;margin-top:40mm;background:' + v.accent + ';color:' + v["primary-dark"] + ';font-weight:800;font-size:40mm;padding:10mm 34mm;border-radius:60mm">' + esc(sub) + "</div>" : "") +
      '<div style="margin-top:60mm;font-size:38mm;line-height:1.5">' + esc(when) + "<br>" + esc(where) + "</div></div>" +
      '<div style="position:absolute;left:0;right:0;bottom:0;height:190mm;background:#fff;display:flex;align-items:center;justify-content:center;gap:50mm">' + logos(L, 70) + "</div>");
    return out;
  }
  var API = { SPECS: SPECS, build: build, esc: esc };
  if (typeof module !== "undefined" && module.exports) module.exports = API; else root.OPSKIT = API;
})(this);
