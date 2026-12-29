/* 비상 표준안 ver2 도식 부품 — figs.py 와 같은 그림을 글 몇 줄로 그린다. 스튜디오 화면·문서 렌더러 공용.
   글 형식: 한 줄에 하나, 칸은 | 로 나눈다. # 으로 시작하는 줄은 범례·이름 등 덧붙임. */
(function (root) {
  "use strict";
  var NAVY = "#17305a", BLUE = "#0a83c2", MID = "#3b7cb8", SKY = "#8cb8dc", TEAL = "#12665c", RED = "#c00000", GRAY = "#5a6472", ORG = "#d8862a";
  function e(s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }
  function f(x) { return Math.round(x * 10) / 10; }
  function T(x, y, t, s, b, c, a) { return '<text x="' + f(x) + '" y="' + f(y) + '" text-anchor="' + (a || "middle") + '" font-size="' + (s || 12.5) + '"' + (b ? ' font-weight="700"' : "") + ' fill="' + (c || "#222") + '">' + e(t) + "</text>"; }
  /* 글자가 칸보다 길면 줄이고, 그래도 길면 두 줄로 나눈다 */
  function wid(t, s) { var n = 0; String(t == null ? "" : t).split("").forEach(function (c) { n += /[\u1100-\uffff]/.test(c) ? .93 : /[A-Z0-9%]/.test(c) ? .62 : .42; }); return n * s; }
  function sz(t, s, w, lo) { var k = wid(t, s); return k <= w ? s : Math.max(lo || 9, Math.floor(s * w / k * 10) / 10); }
  function TF(x, y, t, s, b, c, a, w, lo) { return T(x, y, t, sz(t, s, w, lo), b, c, a); }
  function wrap(t, s, w) { t = String(t == null ? "" : t); if (!t || wid(t, s) <= w) return t ? [t] : []; var best = 0, i; for (i = 1; i < t.length; i++) if (t[i] === " " && wid(t.slice(0, i), s) <= w) best = i; if (!best) for (i = 1; i < t.length; i++) if (wid(t.slice(0, i), s) <= w) best = i; return [t.slice(0, best).trim()].concat(wrap(t.slice(best).trim(), s, w)); }
  function box(x, y, w, h, fill, st, rx) { return '<rect x="' + f(x) + '" y="' + f(y) + '" width="' + f(Math.max(0, w)) + '" height="' + f(h) + '"' + (rx ? ' rx="' + rx + '"' : "") + ' fill="' + fill + '"' + (st ? ' stroke="' + st + '"' : "") + "/>"; }
  function P(d, fill, st, w, ex) { return '<path d="' + d + '" fill="' + (fill || "none") + '"' + (st ? ' stroke="' + st + '" stroke-width="' + (w || 1) + '"' : "") + (ex || "") + "/>"; }
  function C(x, y, r, fill, st, w) { return '<circle cx="' + f(x) + '" cy="' + f(y) + '" r="' + r + '" fill="' + fill + '"' + (st ? ' stroke="' + st + '" stroke-width="' + w + '"' : "") + "/>"; }
  function svg(h, b, bg, y0) { return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 ' + (y0 || 0) + " 716 " + Math.round(h) + '" role="img" style="width:100%;height:auto;display:block;font-family:\'Nanum Gothic\',\'Noto Sans KR\',\'Malgun Gothic\',sans-serif' + (bg ? ";background:" + bg : "") + '">' + b + "</svg>"; }
  function num(s, name) { var v = parseFloat(String(s == null ? "" : s).replace(/,/g, "")); if (!isFinite(v)) throw new Error("'" + (s || "빈칸") + "' 자리에 숫자가 필요합니다" + (name ? "(" + name + ")" : "")); return v; }
  function day(s) { var m = String(s || "").match(/(\d{4})\D+(\d{1,2})\D+(\d{1,2})/); if (!m) throw new Error("날짜는 2027-03-02 처럼 적어 주세요: " + (s || "빈칸")); return Date.UTC(+m[1], +m[2] - 1, +m[3]) / 864e5; }
  function need(r, a, b) { if (r.length < a || r.length > b) throw new Error(a === b ? a + "줄이 필요합니다(지금 " + r.length + "줄)" : a + "~" + b + "줄로 적어 주세요(지금 " + r.length + "줄)"); }
  function parse(text) {
    var o = { r: [], h: [] };
    String(text || "").split(/\r?\n/).forEach(function (l) { l = l.trim(); if (!l) return; if (l[0] === "#") o.h.push(l.slice(1).split("|").map(function (x) { return x.trim(); })); else o.r.push(l.split("|").map(function (x) { return x.trim(); })); });
    o.leg = o.h[0] || []; return o;
  }
  var D = {};
  D.funnel = function (q) {
    var r = q.r; need(r, 3, 5); var n = r.length, W = function (i) { return 430 - 280 / n * i; }, A = ["#bcd4ec", "#7fb3d6", MID, "#1c3f74", NAVY], K = A.slice(5 - n), o = "";
    r.forEach(function (x, i) { var y = i * 53, a = W(i), b = W(i + 1); o += P("M" + f(226 - a / 2) + " " + (y + 2) + "H" + f(226 + a / 2) + "L" + f(226 + b / 2) + " " + (y + 50) + "H" + f(226 - b / 2) + "z", K[i]) + TF(226, y + 32, x[0], 13.5, 1, i + 5 - n < 2 ? "#1c2f4a" : "#fff", 0, (a + b) / 2 - 14) + P("M" + f(226 + (a + b) / 4 + 6) + " " + (y + 27) + "H470", 0, "#aaa", 1, ' stroke-dasharray="3 3"') + TF(478, y + 24, x[1], 17, 1, "#1c3f74", "start", 234) + (wid(x[2], 10) > 234 ? wrap(x[2], 10, 234).slice(0, 2).map(function (t, j) { return T(478, y + 38 + j * 12, t, 10, 0, "#555", "start"); }).join("") : TF(478, y + 42, x[2], 12, 0, "#555", "start", 234, 10)); });
    return svg(n * 53 + 2, o);
  };
  D.donut = function (q) {
    var r = q.r; need(r, 2, 5); var v = r.map(function (x) { return num(x[1], x[0]); }), s = v.reduce(function (a, b) { return a + b; }, 0), K = [NAVY, MID, SKY, "#c7d3de", "#e3e9ef"], L = 2 * Math.PI * 68, o = "", t = "", u = 0;
    if (!(s > 0)) throw new Error("값의 합이 0보다 커야 합니다");
    v.forEach(function (x, i) { var k = x / s; o += '<circle r="68" stroke="' + K[i] + '" stroke-dasharray="' + f(Math.max(0, L * k - .5)) + " " + f(L * (1 - k) + .5) + '" stroke-dashoffset="' + f(-L * u) + '"/>'; var g = 2 * Math.PI * (u + k / 2) - Math.PI / 2; if (k > .04) t += T(145 + 68 * Math.cos(g), 105 + 68 * Math.sin(g), r[i][1], 15, 1, i < 2 ? "#fff" : "#222"); u += k; });
    var y0 = 105 - (r.length - 1) * 17, lx = Math.max(420, 337 + Math.max.apply(0, r.map(function (x) { return wid(x[0], 13.5); })));
    r.forEach(function (x, i) { var y = y0 + i * 34; t += box(300, y - 9, 15, 15, K[i]) + T(325, y + 4, x[0], 13.5, 1, "#222", "start") + TF(lx, y + 4, x[2], 12.5, 0, "#555", "start", 712 - lx); });
    return svg(205, '<g transform="translate(145 105) rotate(-90)" fill="none" stroke-width="42">' + o + "</g>" + t + T(145, 110, q.leg[0], 14, 1, "#1c3f74"));
  };
  D.dumbbell = function (q) {
    var r = q.r; need(r, 2, 7); var a = r.map(function (x) { return [num(x[1], x[0]), num(x[2], x[0])]; }), all = [].concat.apply([], a), mn = Math.min.apply(0, all), mx = Math.max.apply(0, all), sp = (mx - mn) || Math.abs(mx) || 1, p = Math.pow(10, Math.floor(Math.log10(sp * 1.6 / 3))), st = [1, 2, 5, 10].map(function (k) { return k * p; }).filter(function (k) { return sp * 1.6 / k <= 5; })[0], lo = Math.floor((mn - sp * .15) / st + 1e-9) * st, hi = Math.ceil((mx + sp * .15) / st - 1e-9) * st, dc = Math.max.apply(0, r.map(function (x) { return Math.max((x[1].split(".")[1] || "").length, (x[2].split(".")[1] || "").length); }).concat([Math.max(0, -Math.floor(Math.log10(st) + 1e-9))]));
    if (mn >= 0 && lo < 0) lo = 0;
    var X = function (v) { return 180 + (v - lo) / (hi - lo) * 470; }, H = r.length * 36 + 52, o = "", F = function (v) { return v.toFixed(Math.min(dc, 6)); };
    for (var v = lo; v <= hi + st / 1e6; v += st) o += P("M" + f(X(v)) + " 26V" + (H - 24), 0, "#d9dee3") + T(X(v), H - 8, F(v), 10.5, 0, "#777");
    r.forEach(function (x, i) { var y = 46 + i * 36, A = a[i][0], B = a[i][1], up = A <= B; o += T(160, y + 4, x[0], 13, 1, "#222", "end") + P("M" + f(X(A)) + " " + y + "H" + f(X(B)), 0, SKY, 6) + C(X(A), y, 8, "#9aa1a8") + C(X(B), y, 8, BLUE) + T(X(A) + (up ? -14 : 14), y + 4, F(A), 11.5, 0, "#777", up ? "end" : "start") + T(X(B) + (up ? 14 : -14), y + 4, F(B), 11.5, 1, BLUE, up ? "start" : "end"); });
    return svg(H, o + C(530, 10, 6, "#9aa1a8") + T(541, 14, q.leg[0] || "이전", 11.5, 0, "#222", "start") + C(620, 10, 6, BLUE) + T(631, 14, q.leg[1] || "이후", 11.5, 0, "#222", "start"));
  };
  D.stairs = function (q) {
    var r = q.r; need(r, 3, 5); var n = r.length, w = 688 / n, K = n < 5 ? ["#cfe0ef", SKY, MID, NAVY] : ["#cfe0ef", SKY, "#5d9bd5", MID, NAVY], h = n * 42 + 44, o = "";
    r.forEach(function (x, i) { var t = h - 44 - i * 42, m = 14 + i * w + w / 2 - 3; o += P("M" + f(14 + i * w) + " " + t + "h" + f(w - 6) + "v" + (h - t) + "h-" + f(w - 6) + "z", K[i]) + TF(m, t + 24, x[0], 15.5, 1, i < 2 ? "#1c2f4a" : "#fff", 0, w - 14) + TF(m, t - 10, x[1], 12, 0, "#333", 0, w - 8) + TF(m, t - 27, x[2], 13.5, 1, RED, 0, w - 8); });
    return svg(h, o);
  };
  D.serpent = function (q) {
    var r = q.r; need(r, 5, 12); var n = r.length, R = Math.ceil(n / 4), K = [BLUE, "#1c3f74", TEAL], X = [34, 206, 378, 550], d = "M34 42", o = "", i;
    for (i = 0; i < R; i++) { var y = 42 + i * 70, k = Math.min(4, n - i * 4), rt = i % 2 === 0; d += "H" + (i === R - 1 ? (rt ? X[k - 1] + 118 : X[4 - k] + 20) : rt ? 670 : 40); if (i < R - 1) d += "Q" + (rt ? 700 : 10) + " " + y + " " + (rt ? 700 : 10) + " " + (y + 35) + "T" + (rt ? 670 : 40) + " " + (y + 70); }
    o += P(d, 0, "#b7c6d4", 16);
    r.forEach(function (x, i) { var rr = Math.floor(i / 4), c = rr % 2 ? 3 - i % 4 : i % 4, a = X[c], y = 42 + rr * 70, g = K[Math.min(2, Math.max(0, (parseInt(x[2], 10) || 1) - 1))]; o += C(a, y, 17, g) + T(a, y + 5, i + 1, 14, 1, "#fff") + box(a + 20, y - 20, 106, 40, "#fff", g, 5) + (wid(x[0], 10.5) > 100 ? wrap(x[0], 9.6, 101).slice(0, 2).map(function (t, j, l) { return T(a + 73, y - (l.length > 1 ? 9 : 4) + j * 11.5, t, 9.6, 1); }).join("") + TF(a + 73, y + 15, x[1], 9.6, 0, "#666", 0, 100, 8.5) : TF(a + 73, y - 3, x[0], 12.5, 1, 0, 0, 100) + TF(a + 73, y + 13, x[1], 10.8, 0, "#666", 0, 100, 8.5)); });
    var H = 42 + (R - 1) * 70 + 34; q.leg.slice(0, 3).forEach(function (t, i) { o += box(430 + i * 92, H, 11, 11, K[i]) + T(446 + i * 92, H + 10, t, 12, 0, "#222", "start"); });
    return svg(H + (q.leg.length ? 20 : 0), o, "#f6f8fa");
  };
  D.swim = function (q) {
    var L = q.leg; if (L.length < 2 || L.length > 5) throw new Error("첫 줄에 # 담당1 | 담당2 처럼 담당을 2~5개 적어 주세요"); need(q.r, 2, 12);
    var K = [GRAY, BLUE, "#8a5a2b", TEAL, NAVY], X = [104, 228, 352, 476, 600], w = 108, o = "", used = {};
    L.forEach(function (t, i) { o += box(0, 2 + i * 64, 94, 62, K[i]) + T(47, 38 + i * 64, t, 12.5, 1, "#fff") + box(94, 2 + i * 64, 621, 62, i % 2 ? "#f6f8fa" : "#fff", "#d3dae1"); });
    var N = q.r.map(function (x) { var l = L.indexOf(x[0]), c = parseInt(x[1], 10) - 1; if (l < 0) throw new Error("'" + x[0] + "'은 첫 줄의 담당에 없습니다"); if (!(c >= 0 && c < 5)) throw new Error("칸 번호는 1~5입니다: " + x.join(" | ")); if (used[l + "-" + c]) throw new Error("같은 자리에 두 개가 있습니다: " + x[0] + " " + (c + 1) + "칸"); used[l + "-" + c] = 1; return { r: l, c: c, x: X[c], y: 14 + l * 64, t: x[2], hi: /강조/.test(x[3] || "") }; });
    N.slice(1).forEach(function (b, i) { var a = N[i], d, h, up = b.r < a.r, bk = b.c < a.c; if (bk) throw new Error("다음 단계는 앞 단계보다 왼쪽에 둘 수 없습니다: " + b.t);
      if (a.r === b.r) { d = "M" + (a.x + w) + " " + (a.y + 19) + "H" + (b.x - 6); h = "M" + (b.x - 7) + " " + (a.y + 15) + "v8l7-4z"; }
      else { var m = b.x + w / 2, ye = up ? b.y + 45 : b.y - 7; d = a.c === b.c ? "M" + m + " " + (up ? a.y : a.y + 38) + "V" + ye : "M" + (a.x + w) + " " + (a.y + 19) + "H" + m + "V" + ye; h = "M" + (m - 4) + " " + ye + "h8l-4 " + (up ? -7 : 7) + "z"; }
      o += P(d, 0, "#66727f", 1.5) + P(h, "#66727f"); });
    N.forEach(function (a) { o += '<rect x="' + a.x + '" y="' + a.y + '" width="' + w + '" height="38" rx="3" fill="' + (a.hi ? K[a.r] : "#fff") + '" stroke="' + K[a.r] + '" stroke-width="1.5"/>' + TF(a.x + w / 2, a.y + 24, a.t, 12.3, 1, a.hi ? "#fff" : "#222", 0, w - 8, 8.5); });
    return svg(L.length * 64 + 4, o);
  };
  D.gantt = function (q) {
    var tk = [], sh = [], due = null; q.r.forEach(function (x) { if (/^겹침/.test(x[0])) sh.push([day(x[1]), day(x[2]), x[3] || ""]); else if (/^완료일/.test(x[0])) due = [day(x[1]), x[2] || "완료"]; else tk.push([x[0], day(x[1]), x[2] ? day(x[2]) : null, x[3] || ""]); });
    need(tk, 2, 14); tk.forEach(function (t) { if (t[2] != null && t[2] < t[1]) throw new Error("끝나는 날이 시작보다 빠릅니다: " + t[0]); });
    var all = []; tk.forEach(function (t) { all.push(t[1], t[2] == null ? t[1] : t[2]); }); if (due) all.push(due[0]);
    var s = Math.min.apply(0, all), z = Math.max.apply(0, all), d0 = new Date(s * 864e5), d1 = new Date(z * 864e5); s = Date.UTC(d0.getUTCFullYear(), d0.getUTCMonth(), 1) / 864e5; z = Date.UTC(d1.getUTCFullYear(), d1.getUTCMonth() + 1, 1) / 864e5;
    var X = function (d) { return 182 + (d - s) / (z - s) * 526; }, H = 36 + tk.length * 30.5, o = box(0, 0, 716, 34, "#11213d"), K = [NAVY, BLUE, TEAL, MID];
    for (var m = new Date(s * 864e5); m / 864e5 < z;) { var nx = new Date(Date.UTC(m.getUTCFullYear(), m.getUTCMonth() + 1, 1)), a = X(m / 864e5), b = X(nx / 864e5); o += (b - a > 24 ? T((a + b) / 2, 22, m.getUTCMonth() + 1 + "월", 12, 1, "#fff") : "") + P("M" + f(a) + " 0V" + f(H), 0, "#c3ccd5"); m = nx; }
    sh.forEach(function (x) { o += box(X(x[0]), 34, X(x[1]) - X(x[0]), H - 34, "#f7e3e1") + T((X(x[0]) + X(x[1])) / 2, H + 13, x[2], 11, 0, "#c0504d"); });
    tk.forEach(function (t, i) { var y = 50 + i * 30.5, x, dm = function (x, c) { return P("M" + f(x) + " " + (y - 9) + "l9 9-9 9-9-9z", c); }; o += box(0, y - 15, 176, 29, "#ececec") + TF(8, y + 4, t[0], 12.3, 1, "#222", "start", 164) + P("M0 " + (y + 15.5) + "H716", 0, "#d9dee3"); if (t[2] == null) { x = X(t[1]); o += dm(x, ORG); } else { x = X(t[2]); o += box(X(t[1]), y - 7, Math.max(6, x - X(t[1])), 14, K[i % 4], 0, 7); if (t[3]) o += dm(x, RED); } if (t[3]) { var L = x + 14 + t[3].length * 9 > 712; o += T(L ? X(t[1]) - 12 : x + 14, y + 4, t[3], 11.3, 0, RED, L ? "end" : "start"); } });
    if (due) o += P("M" + f(X(due[0])) + " 34V" + f(H), 0, RED, 1.5, ' stroke-dasharray="4 3"') + T(712, H + 13, due[1], 11, 0, RED, "end");
    return svg(H + 18, o);
  };
  D.timeline = function (q) {
    var r = q.r; need(r, 3, 6); var n = r.length, st = 600 / (n - 1), w = Math.min(150, st * 1.8), L = r.map(function (x) { return wrap(x[2], 11, w - 12).concat(wrap(x[3], 11, w - 12)); });
    var tall = function (k) { return Math.max.apply(0, [62].concat(L.filter(function (_, i) { return i % 2 === k; }).map(function (l) { return 28 + l.length * 15; }))); }, U = tall(0), B = tall(1), M = U + 42, o = P("M24 " + M + "H692", 0, "#9fb2c4", 6);
    r.forEach(function (x, i) { var X = 58 + i * st, u = i % 2 === 0, c = u ? NAVY : MID, h = 28 + Math.max(2, L[i].length) * 15 + 4, y = u ? 8 + U - h : M + 34, l = Math.max(2, Math.min(714 - w, X - w / 2)), m = l + w / 2; o += P("M" + f(X) + " " + (u ? M - 10 : M + 10) + "V" + (u ? y + h : y), 0, c) + C(X, M, 10, "#fff", c, 5) + box(l, y, w, h, "#fff", c) + TF(m, y + 20, x[0], 13, 1, c, 0, w - 10) + L[i].map(function (t, j) { return T(m, y + 37 + j * 15, t, 11); }).join("") + T(X, u ? M + 24 : M - 18, x[1], 11.5, 1, RED); });
    return svg(M + 34 + B + 8, o);
  };
  D.loop4 = function (q) {
    var r = q.r; need(r, 4, 4); var S = [[124, 50], [592, 50], [592, 142], [124, 142]], K = [BLUE, MID, "#1c3f74", TEAL];
    var o = P("M212 50H488M592 84V93M504 142H228M124 108V99", 0, "#9fb2c4", 13) + P("M482 36l21 14-21 14zM578 91h28l-14 16zM234 128l-21 14 21 14zM110 101h28l-14-16z", "#9fb2c4");
    r.forEach(function (x, i) { var a = S[i][0], b = S[i][1]; o += box(a - 88, b - 34, 176, 68, K[i], 0, 8) + TF(a, b - 6, x[0], 14.5, 1, "#fff", 0, 164) + TF(a, b + 15, x[1], 11.5, 0, "#fff", 0, 166); });
    return svg(182, o + T(358, 38, r[0][2], 12, 1) + TF(612, 101, r[1][2], 11, 1, 0, "start", 102) + T(358, 130, r[2][2], 12, 1) + TF(104, 101, r[3][2], 11, 1, 0, "end", 102));
  };
  D.riskmap = function (q) {
    var r = q.r; need(r, 2, 8); var st = Math.min(33, 196 / r.length), rd = Math.min(12, st / 2 - .5), F = ["#e8f1e6", "#e8f1e6", "#fdf3d3", "#fbe2c8", "#f3c4bd", "#eaa79d"], o = "", i, j, seen = {}, cnt = {};
    for (i = 0; i < 4; i++) for (j = 0; j < 4; j++) o += box(56 + i * 78, 154 - j * 48, 76, 46, F[Math.min(5, i + j)]);
    o += T(212, 220, "일어날 가능성 →", 12, 1) + '<g transform="rotate(-90 22 108)">' + T(22, 108, "일정에 주는 영향 →", 12, 1) + "</g>";
    var V = r.map(function (x) { var p = Math.round(num(x[1], x[0])), v = Math.round(num(x[2], x[0])); if (p < 1 || p > 4 || v < 1 || v > 4) throw new Error("가능성과 영향은 1~4로 적어 주세요: " + x[0]); cnt[p + "," + v] = (cnt[p + "," + v] || 0) + 1; return [p, v]; });
    V.forEach(function (v, i) { var k = v.join(","), s = seen[k] || 0, m = cnt[k]; seen[k] = s + 1; var c = v[0] + v[1] >= 6 ? "#c0504d" : v[0] + v[1] >= 4 ? ORG : "#5f8f55", x = 56 + (v[0] - 1) * 78 + 38 + (s - (m - 1) / 2) * (m > 2 ? 23 : 30), y = 177 - (v[1] - 1) * 48; o += C(x, y, 14, c, "#fff", 2) + T(x, y + 5, i + 1, 13.5, 1, "#fff") + C(406, 24 + i * st, rd, c) + T(406, Math.round(28.5 + i * st), i + 1, 12.5, 1, "#fff") + T(428, Math.round(28.5 + i * st), r[i][0], 13, 0, "#222", "start"); });
    return svg(226, o);
  };
  D.ratio = function (q) {
    var r = q.r; need(r, 2, 7); var u = q.leg[0] == null ? "분" : q.leg[0], v = r.map(function (x) { return num(x[1], x[0]); }), s = v.reduce(function (a, b) { return a + b; }, 0), K = ["#5d9bd5", MID, "#1c3f74", TEAL, GRAY, BLUE, NAVY], x = 3, o = ""; if (!(s > 0) || Math.min.apply(0, v) < 0) throw new Error("값은 0보다 커야 합니다");
    v.forEach(function (a, i) { var w = a / s * 710; o += box(x, 8, w - 3, 40, K[i]) + TF(x + w / 2 - 1, 33, r[i][0], 13, 1, "#fff", 0, w - 8, 8.5) + T(x + w / 2 - 1, 66, a.toLocaleString("en-US") + u, 12); x += w; }); return svg(74, o);
  };
  function hm(s) { var m = String(s || "").match(/^\s*(\d{1,2})(?::(\d{2}))?\s*$/); if (!m || +m[1] > 24) throw new Error("시각은 9 또는 13:30 처럼 적어 주세요: " + (s || "빈칸")); return +m[1] + (+m[2] || 0) / 60; }
  var PAL = [NAVY, BLUE, MID, TEAL, GRAY, "#dfe5ea"];
  function col(s, i) { var k = ["진한색", "하늘색", "파랑", "청록", "회색", "연한색"].indexOf(String(s || "").trim()); return PAL[k < 0 ? i % 4 : k]; }
  D.timetable = function (q) {
    var ts = null, r = [], days = q.leg.filter(Boolean).slice(0, 6); q.r.forEach(function (x) { if (/^시각/.test(x[0])) ts = x.slice(1).filter(Boolean); else r.push(x); });
    if (!ts || ts.length < 2 || ts.length > 14) throw new Error("'시각 | 09 | 10 | …' 줄이 필요합니다(2~14칸)");
    if (!days.length) throw new Error("'# 1일차 | 2일차' 줄이 필요합니다");
    need(r, 1, 40);
    var h = 32, n = days.length, w = 630 / n, o = box(0, 0, 716, 30, NAVY) + T(43, 20, "시간", 12, 1, "#fff");
    days.forEach(function (d, i) { o += T(86 + w * (i + .5), 20, d, 13, 1, "#fff"); });
    ts.forEach(function (t, i) { o += box(0, 30 + i * h, 84, h - 1, "#ececec") + T(42, 30 + i * h + h / 2 + 4, t, 11.2) + P("M86 " + (30 + i * h + h) + "H716", 0, "#e1e6ea"); });
    r.forEach(function (x) {
      var d = num(x[0], "날") - 1, a = num(x[1], "시작 칸") - 1, k = num(x[2], "칸 수");
      if (d < 0 || d >= n || a < 0 || k < 1 || a + k > ts.length) throw new Error("시간표 밖입니다: " + x.join(" | "));
      var c = col(x[5], d), y = 30 + a * h, two = x[4] && k > 1, ink = c === "#dfe5ea" ? "#24384f" : "#fff";
      o += box(86 + w * d + 1.5, y + 1, w - 3, k * h - 2, c) + T(86 + w * (d + .5), y + k * h / 2 + (two ? -3 : 4), x[3], 12.4, 1, ink) + (two ? T(86 + w * (d + .5), y + k * h / 2 + 13, x[4], 11, 0, ink) : "");
    });
    return svg(32 + ts.length * h, o);
  };
  D.calendar = function (q) {
    var hd = {}, r = [];
    q.r.forEach(function (x) { if (/^쉬는 ?날/.test(x[0])) hd[day(x[1])] = x[2] || ""; else r.push([x[0], day(x[1]), x[2] ? day(x[2]) : day(x[1]), x[3], x[4]]); });
    need(r, 1, 14);
    r.forEach(function (x) { if (x[2] < x[1]) throw new Error("끝나는 날이 시작보다 빠릅니다: " + x[0]); });
    var s = Math.min.apply(0, r.map(function (x) { return x[1]; })), z = Math.max.apply(0, r.map(function (x) { return x[2]; }));
    s -= (new Date(s * 864e5).getUTCDay() + 6) % 7;
    var W = Math.ceil((z - s + 1) / 7); if (W > 9) throw new Error("9주까지 그릴 수 있습니다(지금 " + W + "주)");
    var w = 716 / 7, h = 62, o = box(0, 0, 716, 24, NAVY);
    "월화수목금토일".split("").forEach(function (t, i) { o += T(w * (i + .5), 17, t, 12, 1, "#fff"); });
    for (var k = 0; k < W * 7; k++) {
      var d = s + k, dt = new Date(d * 864e5), x = k % 7 * w, y = 24 + Math.floor(k / 7) * h, off = d in hd, dd = dt.getUTCDate();
      o += box(x, y, w, h, k % 7 > 4 || off ? "#f3f4f6" : "#fff", "#d3dae1") + T(x + 7, y + 15, dd === 1 || !k ? dt.getUTCMonth() + 1 + "/" + dd : dd, 11.5, 1, off || k % 7 === 6 ? RED : "#444", "start") + (off ? T(x + w - 6, y + 15, hd[d], 10.3, 0, RED, "end") : "");
    }
    r.forEach(function (x, i) {
      var a = x[1] - s, last = x[2] - s, first = true, ln = /2/.test(x[3] || "") ? 1 : 0, c = col(x[4], i);
      while (a <= last) {
        var b = Math.min(last, Math.floor(a / 7) * 7 + 6), X = a % 7 * w + 3, V = (b - a + 1) * w - 6, y = 44 + Math.floor(a / 7) * h + ln * 20;
        o += box(X, y, V, 18, c, 0, 3) + (!first && b - a <= 1 ? "" : wid(x[0], 9) <= V - 4 ? TF(X + V / 2, y + 13, x[0], 11, 1, c === "#dfe5ea" ? "#24384f" : "#fff", 0, V - 4) : X + V + 4 + wid(x[0], 10) < 714 ? T(X + V + 4, y + 13, x[0], 10, 1, "#24384f", "start") : T(X - 4, y + 13, x[0], 10, 1, "#24384f", "end"));
        first = false; a = b + 1;
      }
    });
    return svg(25 + W * h, o);
  };
  D.dayline = function (q) {
    var G = [], M = {}, all = [], o = "";
    q.r.forEach(function (x) { if (!Object.prototype.hasOwnProperty.call(M, x[0])) { M[x[0]] = G.length; G.push([x[0], []]); } var a = hm(x[1]), b = hm(x[2]); if (b <= a) throw new Error("끝 시각이 시작보다 빠릅니다: " + (x[3] || x[0])); all.push(a, b); G[M[x[0]]][1].push([a, b, x[3] || "", x[4]]); });
    need(G, 1, 6);
    var lo = Math.floor(Math.min.apply(0, all)), hi = Math.ceil(Math.max.apply(0, all)), H = 26 + G.length * 42;
    function X(v) { return 100 + (v - lo) / (hi - lo) * 598; }
    for (var v = lo; v <= hi; v++) o += P("M" + f(X(v)) + " 20V" + H, 0, "#dfe5ea") + T(X(v), 14, v + "시", 10.5, 0, "#666");
    G.forEach(function (g, i) {
      var y = 26 + i * 42; o += box(0, y, 86, 36, "#ececec") + T(43, y + 23, g[0], 12, 1);
      g[1].forEach(function (s) {
        var c = col(s[3], i), n = Math.max(1, s[2].length * 10.5), w = X(s[1]) - X(s[0]) - 2, z = Math.min(11.3, Math.max(9.2, 11.3 * (w - 3) / n)), m = (X(s[0]) + X(s[1])) / 2;
        w = Math.max(w, n * z / 11.3 + 5);
        o += box(m - w / 2, y, w, 36, c) + T(m, y + 22, s[2], z, 1, c === "#dfe5ea" ? "#24384f" : "#fff");
      });
    });
    return svg(H + 2, o);
  };
  D.bars = function (q) {
    var r = q.r; need(r, 2, 10); var v = r.map(function (x) { var a = num(x[1], x[0]); if (a < 0) throw new Error("막대 값은 0 이상이어야 합니다: " + x[0]); return a; }), mx = Math.max.apply(0, v) || 1, o = "";
    r.forEach(function (x, i) { var y = 12 + i * 27, w = v[i] / mx * 430; o += T(180, y + 13, x[0], 12.3, 1, "#222", "end") + box(190, y, w, 18, v[i] === mx ? NAVY : MID) + T(196 + w, y + 13, x[2] || x[1], 11.5, 0, "#222", "start"); }); return svg(r.length * 27 + 18, o, "#f6f8fa");
  };
  D.orgchart = function (q) {
    var g = { "팀": [] }; q.r.forEach(function (x) { if (x[0] === "팀") g["팀"].push(x.slice(1)); else g[x[0]] = x.slice(1); });
    if (!g["총괄"]) throw new Error("총괄 | 이름 | 하는 일 줄이 필요합니다"); if (g["팀"].length < 2 || g["팀"].length > 4) throw new Error("팀은 2~4줄로 적어 주세요");
    function bx(x, y, w, a, c) { return box(x, y, w, 80, "#fff", c) + box(x, y, w, 28, c) + T(x + w / 2, y + 19, a[0], 13.5, 1, "#fff") + T(x + w / 2, y + 47, a[1], 11.8, 0, "#333") + T(x + w / 2, y + 65, a[2], 11.8, 0, "#333"); }
    var t = g["팀"], n = t.length, w = (712 - (n - 1) * 12) / n, m = t.map(function (_, i) { return 2 + i * (w + 12) + w / 2; }), L = g["왼쪽"], R = g["오른쪽"], ds = ' stroke-dasharray="4 3"', ln = "#8d98a3";
    var o = P("M358 40V72M358 152V196M" + f(m[0]) + " 196H" + f(m[n - 1]) + m.map(function (x) { return "M" + f(x) + " 196V212"; }).join("") + (R ? "M462 110H524" : ""), 0, ln, 1.6) + P((L ? "M192 110H254" : "") + m.map(function (x, i) { return t[i][3] ? "M" + f(x) + " 292V318" : ""; }).join("") || "M0 0", 0, ln, 1.6, ds);
    o += box(208, 4, 300, 36, TEAL, 0, 18) + T(358, 27, q.leg[0] || "발주기관", 14.5, 1, "#fff") + T(368, 60, "승인·점검 / 보고", 11, 0, RED, "start") + bx(254, 72, 208, g["총괄"], NAVY) + (L ? bx(4, 72, 188, L, GRAY) : "") + (R ? bx(524, 72, 188, R, "#8a5a2b") : "");
    t.forEach(function (x, i) { var a = m[i] - w / 2; o += bx(a, 212, w, x, BLUE) + (x[3] ? box(a, 318, w, 32, "#eaf1f7", "#9fb4c8") + T(m[i], 339, x[3], 12.2, 1) : ""); }); return svg(t.some(function (x) { return x[3]; }) ? 356 : 298, o);
  };
  D.room = function (q) {
    var lb = q.leg, n = q.r[0] ? Math.round(num(q.r[0][1], "모둠 수")) : 5, seat = q.r[1] ? Math.round(num(q.r[1][1], "모둠 인원")) : 4; if (n < 1 || n > 5 || seat < 1 || seat > 4) throw new Error("모둠은 1~5개, 모둠 인원은 1~4명까지 그립니다");
    var I = function (x, y, z) { return [358 + (x - y) * .92, 34 + (x + y) * .46 - (z || 0)]; }, Q = function (p) { return p.map(function (a) { return f(a[0]) + "," + f(a[1]); }).join(" "); }, G = function (p, c, s) { return '<polygon points="' + Q(p) + '" fill="' + c + '"' + (s ? ' stroke="' + s + '" stroke-width=".6"' : "") + "/>"; };
    var B = function (b) { var x = b[0], y = b[1], w = b[2], d = b[3], h = b[4]; return G([I(x, y, h), I(x + w, y, h), I(x + w, y + d, h), I(x, y + d, h)], b[5], "#5c6b7a") + G([I(x, y + d, h), I(x + w, y + d, h), I(x + w, y + d), I(x, y + d)], b[6]) + G([I(x + w, y, h), I(x + w, y + d, h), I(x + w, y + d), I(x + w, y)], b[7]); };
    var o = G([I(0, 0), I(380, 0), I(380, 330), I(0, 330)], "#eef2f5", "#9aa5b1") + B([0, 0, 380, 7, 46, "#d9e2ea", "#e6edf3", "#c4d0da"]) + B([0, 7, 7, 323, 46, "#d9e2ea", "#d2dce5", "#e3eaf0"]);
    var it = [[30, 14, 120, 5, 38, "#fff", "#f2b632", "#d8982a"], [215, 14, 120, 5, 44, "#dff1fb", MID, "#2a5f92"], [10, 278, 52, 34, 22, "#cfe6f6", "#a9c9df", "#93b8d1"], [340, 262, 30, 44, 20, "#f6e0c2", "#dcbf95", "#c9a97c"]];
    [[290, 70], [50, 70], [170, 70], [110, 200], [230, 200]].slice(0, n).forEach(function (g) { it.push([g[0], g[1], 52, 40, 22, "#fff", "#c9d2da", "#b3bec8"]); [[4, -17], [32, -17], [4, 46], [32, 46]].slice(0, seat).forEach(function (d) { it.push([g[0] + d[0], g[1] + d[1], 14, 11, 15, "#8fb0c8", "#6f93ad", "#5f839d"]); }); });
    it.sort(function (a, b) { return a[0] + a[1] - b[0] - b[1]; }).forEach(function (b) { o += B(b); });
    [[90, 16, 250, 24, "end", "기록 벽"], [275, 16, 590, 60, "start", "화면"], [320, 90, 610, 318, "start", "모둠"], [36, 296, 40, 300, "start", "출력 자리"], [355, 284, 470, 372, "start", "강사 자리"]].forEach(function (x, i) { var p = I(x[0], x[1], 25); o += P("M" + f(p[0]) + " " + f(p[1]) + "L" + x[2] + " " + x[3], 0, RED) + C(p[0], p[1], 3, RED) + T(x[2] + (x[4] === "start" ? 5 : -5), x[3] + 4, lb[i] || x[5], 12.5, 1, "#222", x[4]); });
    return svg(414, o, "", -22);
  };
  /* 직접 그린 삽화 3종. 사람·책·화면을 단순한 도형으로 그린다. 외부 그림을 쓰지 않는다. */
  var SKN = ["#f7cfae", "#eeb98f", "#f3c6a5"], HAIR = ["#3a3138", "#5b3a2e", "#2c3448"];
  function bust(x, y, s, c, k, hs) {
    var sk = SKN[k % 3], hr = HAIR[k % 3], o = (k % 3 === 1 ? P("M-40-62C-48-108-42-149 0-149C42-149 48-108 40-62z", hr) : "") + P("M-60 0C-60-36-44-50-18-55H18C44-50 60-36 60 0z", c) + P("M-12-74H12V-54Q0-42-12-54z", "#e0aa84") + P("M-31-108C-31-136 31-136 31-108V-98C31-78 14-66 0-66C-14-66-31-78-31-98z", sk) + P("M-34-100C-41-139-20-150 6-148C34-148 40-126 34-100C31-108 30-116 24-122C10-116-12-118-24-122C-30-116-31-108-34-100z", hr);
    o += C(-11, -98, 3, "#33292c") + C(11, -98, 3, "#33292c") + P("M-8-83Q0-75 8-83", 0, "#a24a3c", 2.6) + (hs ? P("M-36-100C-38-158 38-158 36-100", 0, hs, 6) + box(-43, -110, 13, 24, hs, 0, 6) + box(30, -110, 13, 24, hs, 0, 6) : "");
    return '<g transform="translate(' + f(x) + " " + f(y) + ") scale(" + s + ')">' + o + "</g>";
  }
  function bookic(x, y, s, c) { return '<g transform="translate(' + f(x) + " " + f(y) + ") scale(" + s + ')">' + P("M0 8C-34-12-78-14-118-2V66C-78 54-34 56 0 76C34 56 78 54 118 66V-2C78-14 34-12 0 8z", c) + P("M0 0C-32-20-74-22-108-10V54C-74 42-32 44 0 64C32 44 74 42 108 54V-10C74-22 32-20 0 0z", "#fff") + P("M0 0V64M-92 6C-66-1-38 1-16 13M-92 24C-66 17-38 19-16 31M92 6C66-1 38 1 16 13M92 24C66 17 38 19 16 31", 0, "#9fb4c8", 3) + "</g>"; }
  function tree(x, y, s) { return box(x - 2 * s, y - 16 * s, 4 * s, 16 * s, "#9a7a5a") + C(x, y - 26 * s, 13 * s, "#8fc7a4") + C(x + 7 * s, y - 20 * s, 9 * s, "#a9d6b8"); }
  var ROOM = {
    "책": function (x, y) { var o = "", K = [MID, "#ff7f6b", "#ffd93b", TEAL, SKY]; [30, 38, 26, 34, 40, 30, 36].forEach(function (h, i) { o += box(x + 12 + i * 9, y + 44 - h, 8, h, K[i % 5], 0, 1); }); return o + box(x + 8, y + 44, 72, 4, "#b98d62") + bust(x + 108, y + 78, .36, MID, 0) + bookic(x + 108, y + 66, .16, "#ff7f6b"); },
    "강사": function (x, y) { return box(x + 12, y + 10, 66, 40, "#2f6b5c", "#b98d62", 2) + P("M20 0L34 12L48-4", 0, "#fff", 2, ' transform="translate(' + (x + 4) + " " + (y + 28) + ')"') + bust(x + 104, y + 78, .4, "#ff7f6b", 1) + bust(x + 28, y + 90, .24, SKY, 2) + bust(x + 58, y + 90, .24, "#ffd93b", 0); },
    "상담": function (x, y) { return bust(x + 40, y + 76, .36, MID, 1, NAVY) + bust(x + 98, y + 76, .36, "#7cc242", 2, NAVY) + box(x + 10, y + 62, 120, 5, "#b98d62") + box(x + 58, y + 42, 22, 16, "#33475b", 0, 2) + box(x + 66, y + 58, 6, 4, "#33475b"); },
    "지도": function (x, y) { var o = box(x + 12, y + 8, 60, 54, "#eaf5ee", "#9fb4c8", 3); [[26, 20], [40, 16], [52, 24], [30, 34], [46, 38], [28, 50], [54, 50]].forEach(function (a, i) { o += C(x + a[0], y + a[1], 3.6, i % 2 ? "#ff7f6b" : MID); }); return o + P("M0 0L14-4L26 6L4 8L20 18L-2 30", 0, "#9fb4c8", 1.4, ' transform="translate(' + (x + 26) + " " + (y + 20) + ')"') + bust(x + 104, y + 78, .36, "#ffd93b", 2); },
    "연구": function (x, y) { var o = box(x + 10, y + 12, 58, 44, "#fff", "#9fb4c8", 3); [12, 22, 16, 30].forEach(function (h, i) { o += box(x + 17 + i * 12, y + 50 - h, 8, h, i === 3 ? "#ff7f6b" : SKY); }); return o + bust(x + 104, y + 78, .36, "#ffffff", 0) + C(x + 80, y + 30, 9, "#fff", NAVY, 2.4) + P("M" + (x + 86) + " " + (y + 37) + "l8 9", 0, NAVY, 3); },
    "화면": function (x, y) { return box(x + 14, y + 10, 112, 56, "#33475b", 0, 5) + box(x + 19, y + 15, 49, 46, "#fff3c4") + box(x + 72, y + 15, 49, 46, "#d5ecf9") + '<svg x="' + (x + 19) + '" y="' + (y + 15) + '" width="49" height="46" viewBox="0 0 49 46">' + bust(24, 47, .28, MID, 1) + '</svg><svg x="' + (x + 72) + '" y="' + (y + 15) + '" width="49" height="46" viewBox="0 0 49 46">' + bust(24, 47, .28, "#ff7f6b", 2) + "</svg>" + box(x + 62, y + 66, 16, 8, "#33475b"); }
  };
  D.cutaway = function (q) {
    var r = q.r; need(r, 4, 6); if (r.length % 2) throw new Error("방은 4줄이나 6줄로 적어 주세요"); var n = r.length / 2, bx = 216, w = 142, h = 84, t = 34, H = t + n * h + 16, F = ["#fdf6e3", "#eef6fb", "#f0f7ee", "#fbefe9", "#f1eff9", "#eaf3f8"];
    var o = box(0, H - 14, 716, 14, "#dfe9d8") + tree(22, H - 14, 1.1) + tree(50, H - 14, .8) + tree(694, H - 14, 1) + P("M" + (bx - 10) + " " + t + "L" + (bx + 8) + " 12H" + (bx + 2 * w - 8) + "L" + (bx + 2 * w + 10) + " " + t + "z", NAVY) + T(bx + w, 28, q.leg[0] || "", 12.5, 1, "#fff") + box(bx - 5, t, 2 * w + 10, n * h, "#c9d6e0");
    r.forEach(function (x, i) {
      var c = i % 2, y = t + Math.floor(i / 2) * h, X = bx + c * w; if (!ROOM[x[1]]) throw new Error("그림은 책·강사·상담·지도·연구·화면 가운데 고릅니다: " + (x[1] || "빈칸"));
      o += box(X + 1.5, y + 3, w - 3, h - 6, F[i]) + '<svg x="' + (X + 1.5) + '" y="' + (y + 3) + '" width="' + (w - 3) + '" height="' + (h - 6) + '" viewBox="0 0 139 78">' + ROOM[x[1]](0, 0) + "</svg>";
      var a = c ? "start" : "end", lx = c ? 530 : 186, ly = y + 30; o += P(c ? "M" + (X + w + 5) + " " + (ly - 5) + "H524" : "M" + (X - 5) + " " + (ly - 5) + "H192", 0, "#8d98a3", 1.4) + C(c ? X + w - 6 : X + 6, ly - 5, 3.4, RED) + T(lx, ly, x[0], 14, 1, "#1c3f74", a) + T(lx, ly + 19, x[2], 11.6, 0, "#333", a) + T(lx, ly + 35, x[3], 11.6, 0, "#333", a);
    }); return svg(H, o);
  };
  D.trail = function (q) {
    var r = q.r; need(r, 4, 7); var n = r.length, K = [SKY, MID, "#1c3f74", TEAL], o = P("M0 176C120 130 220 196 358 158S600 120 716 150V206H0z", "#e6f2e4") + tree(36, 172, 1) + tree(676, 158, 1.2), Y = function (x) { return 128 + 20 * Math.sin(x / 716 * Math.PI * 3); }, d = "", x;
    for (x = 0; x <= 716; x += 12) d += (x ? "L" : "M") + x + " " + f(Y(x)); o += P(d, 0, "#e9d3a8", 24) + P(d, 0, "#fff", 2, ' stroke-dasharray="10 9"');
    r.forEach(function (a, i) { var w = 716 / n, X = w * (i + .5), y = Y(X), c = K[Math.min(3, Math.floor(i * 4 / n))]; o += box(X - 1.5, 62, 3, y - 64, "#7a6a58") + P("M" + f(X + 1) + " 60H" + f(X + 40) + "L" + f(X + 32) + " 71L" + f(X + 40) + " 82H" + f(X + 1) + "z", c) + T(X + 17, 75.5, i + 1, 13, 1, i ? "#fff" : "#1c2f4a") + C(X, y, 6, "#fff", c, 4) + T(X, 20, a[0], 13.6, 1, "#1c3f74") + T(X, 40, a[1], 11.2, 0, RED) + T(X, 184, a[2], 11.6, 0, "#333") + T(X, 200, a[3], 11.6, 0, "#333"); });
    var b = 716 / n; o += bust(b * .5 - 26, Y(b * .5 - 26) + 3, .26, "#ffd93b", 0) + bust(b * (n - .5) - 28, Y(b * (n - .5) - 28) + 3, .3, "#ff7f6b", 1) + bust(b * (n - .5) - 50, Y(b * (n - .5) - 50) + 5, .26, MID, 2); return svg(208, o);
  };
  D.sidomap = function (q) {
    var G = { "인천": [0, 0], "서울": [1, 0], "경기": [2, 0], "강원": [3, 0], "충남": [0, 1], "세종": [1, 1], "충북": [2, 1], "경북": [3, 1], "전북": [0, 2], "대전": [1, 2], "대구": [2, 2], "울산": [3, 2], "광주": [0, 3], "전남": [1, 3], "경남": [2, 3], "부산": [3, 3], "제주": [0, 4] }, K = ["#a9d0ee", "#c4e3b0", "#ffd79a", "#ffb8a8", "#cfc4f0", "#a5dccf"], o = "", used = {};
    need(q.r, 2, 6); q.r.forEach(function (x, i) {
      var y = 10 + i * (270 / q.r.length); (x[1] || "").split(/[\s,·]+/).forEach(function (s) { if (!s) return; var g = G[s]; if (!g) throw new Error("시도 이름을 두 글자로 적어 주세요: " + s); if (used[s]) throw new Error("두 번 적은 시도가 있습니다: " + s); used[s] = 1; o += box(6 + g[0] * 60 + (g[1] % 2) * 8, 6 + g[1] * 55, 56, 51, K[i], 0, 9) + T(34 + g[0] * 60 + (g[1] % 2) * 8, 37 + g[1] * 55, s, 14, 1, "#17305a"); });
      o += box(290, y, 8, 270 / q.r.length - 9, K[i], 0, 3) + T(308, y + 16, x[0], 14, 1, "#1c3f74", "start") + T(308, y + 34, x[2], 11.8, 0, "#333", "start") + (x[3] ? T(308, y + 50, x[3], 11.8, 0, "#333", "start") : "");
    });
    Object.keys(G).forEach(function (s) { if (!used[s]) { var g = G[s]; o += box(6 + g[0] * 60 + (g[1] % 2) * 8, 6 + g[1] * 55, 56, 51, "#e3e9ef", 0, 9) + T(34 + g[0] * 60 + (g[1] % 2) * 8, 37 + g[1] * 55, s, 14, 0, "#7b8794"); } });
    return svg(286, o);
  };
  var LIST = [
    ["funnel", "깔때기", "줄어드는 과정", "선발·모집처럼 단계마다 수가 줄 때", "같은 크기 상자를 나란히 놓기", "단계 | 숫자 | 설명 (3~5줄)", "추천 | 60명 | 기관 추천과 공모\n서류 심사 | 40명 | 경력과 자료 확인\n시연 심사 | 24명 | 5분 시연\n위촉 | 20명 | 발주기관 승인"],
    ["donut", "고리", "전체 중 비중", "배점·예산처럼 합이 정해진 값을 나눌 때", "막대로 비중 그리기", "# 가운데 글\n항목 | 값 | 설명 (2~5줄)", "# 100점\n시연 | 40 | 듣는 사람을 살피는가\n자료 | 30 | 근거가 분명한가\n전문성 | 20 | 쟁점을 설명하는가\n협조 | 10 | 일정에 참여하는가"],
    ["ratio", "시간 띠", "시간 나누기", "한 차시나 하루를 활동으로 나눌 때", "시간표를 글로만 적기", "# 단위\n활동 | 값 (2~7줄)", "# 분\n도입 | 10\n활동 | 35\n공유 | 15"],
    ["bars", "막대", "크기 비교", "실적·인원처럼 0부터 재는 값을 견줄 때", "축을 0이 아닌 곳에서 시작하기", "이름 | 값 | 표시할 글 (2~10줄)", "실습형 | 420 | 420명\n강의형 | 310 | 310명\n토의형 | 180 | 180명"],
    ["dumbbell", "전후 비교", "두 때를 비교", "만족도처럼 차이가 작은 두 값을 견줄 때", "0에서 시작하지 않는 막대", "# 이전 이름 | 이후 이름\n항목 | 이전 값 | 이후 값 (2~7줄)", "# 작년 | 올해\n내용 | 4.30 | 4.50\n강사 | 4.50 | 4.70\n운영 | 4.40 | 4.60"],
    ["stairs", "계단", "깊어지는 단계", "성과 수준처럼 뒤로 갈수록 높아질 때", "화살표 상자", "단계 | 재는 방법 | 목표 (3~5줄)", "반응 | 설문 | 4.5점 이상\n학습 | 사전·사후 진단 | 점수 상승\n산출 | 표본 검토 | 확정률 90%\n적용 | 적용 계획서 | 전원 제출"],
    ["serpent", "꺾인 길", "긴 순서", "순서가 5~12단계일 때", "한 줄로 길게 늘인 화살표", "# 묶음1 | 묶음2 | 묶음3\n단계 | 시기 | 묶음 번호 (5~12줄)", "# 수업 전 | 수업 중 | 수업 뒤\n안내 | 3일 전 | 1\n접속 확인 | 전날 | 1\n자료 제공 | 당일 | 1\n출석 | 시작 | 2\n활동 | 수업 중 | 2\n질문 분류 | 수업 중 | 2\n과제 | 마감일 | 3\n회신 | 5일 이내 | 3\n이수 처리 | 다음 주 | 3"],
    ["swim", "담당별 흐름", "사람 사이를 오감", "자료나 승인이 담당 사이를 오갈 때", "번호 목록", "# 담당1 | 담당2 | 담당3\n담당 | 칸(1~5) | 하는 일 | 강조 (일어나는 순서대로)", "# 연수생 | 강사 | 자문위원\n연수생 | 1 | 초안\n강사 | 1 | 회신 | 강조\n연수생 | 2 | 수정본\n연수생 | 3 | 발표\n연수생 | 4 | 확정\n자문위원 | 4 | 표본 검토 | 강조"],
    ["gantt", "일정표", "기간과 겹침", "작업 기간과 기한을 함께 보일 때", "기간 없는 월별 표", "작업 | 시작 | 끝 | 기한 글 (끝을 비우면 점)\n겹침 | 시작 | 끝 | 이름\n완료일 | 날짜 | 글", "착수와 편성 | 2027-03-02 | 2027-03-15 | 보고 3. 15.\n자료 개발 | 2027-03-08 | 2027-04-09 | 승인 4. 9.\n강사 모임 | 2027-04-03\n운영 | 2027-04-12 | 2027-06-11\n결과보고 | 2027-06-07 | 2027-06-25\n겹침 | 2027-04-19 | 2027-04-27 | 시험 기간\n완료일 | 2027-06-25 | 완료 6. 25."],
    ["timeline", "보고 시점", "몇 번의 시점", "보고·납품처럼 때가 3~6번일 때", "달력 전체 그리기", "이름 | 때 | 내용1 | 내용2 (3~6줄)", "착수보고 | 7일 이내 | 운영 계획 | 보안 서약\n자료 | 4. 9. | 공통 자료 | 강사 명단\n중간보고 | 5. 14. | 이수 현황 | 운영 안내\n완료보고 | 6. 25. | 결과보고서 | 정산 서류"],
    ["loop4", "개선 고리", "되돌아옴", "결과를 다음 회차에 반영할 때", "끝이 막힌 화살표", "이름 | 하는 일 | 다음까지 시간 (4줄)", "운영 | 설문 수집 | 당일\n분석 | 낮은 문항 표시 | 1일 뒤\n결정 | 담당자 지정 | 2일 뒤\n수정 | 안내서 반영 | 다음 회차"],
    ["riskmap", "위험 지도", "가능성과 영향", "먼저 막을 위험을 고를 때", "상·중·하 글자만 있는 표", "위험 | 가능성 1~4 | 영향 1~4 (2~8줄)", "명단 지연 | 3 | 3\n수강 지연 | 4 | 2\n인원 쏠림 | 2 | 2\n이동 곤란 | 3 | 4\n저작권 | 1 | 3"],
    ["orgchart", "조직도", "책임과 보고", "누가 무엇을 맡는지 보일 때", "이름만 있는 나무 그림", "# 발주기관\n총괄 | 이름 | 하는 일1 | 하는 일2\n왼쪽 · 오른쪽 | 같은 형식\n팀 | 이름 | 일1 | 일2 | 연결 인력 (2~4줄)", "# 가상교육청\n총괄 | 사업총괄 1명 | 연락 창구 | 일정과 예산\n왼쪽 | 지원 조직 | 자료 검토 | 플랫폼\n오른쪽 | 자문위원 3명 | 표본 검토 | 의견서\n팀 | 교과팀 2명 | 자료 개발 | 강사 관리 | 강사 20\n팀 | 운영팀 3명 | 수강 관리 | 현장 운영 | 현장 요원 3\n팀 | 성과팀 1명 | 진단 분석 | 보고서 | 자문 지원"],
    ["room", "교실 배치", "공간", "분반실과 실습 자리를 보일 때", "네모 평면도", "# 이름표 5개(벽 | 화면 | 모둠 | 출력 | 강사)\n모둠 | 개수(1~5)\n인원 | 모둠당(1~4)", "# 기록 벽 | 화면 | 모둠 | 출력 자리 | 강사 자리\n모둠 | 5\n인원 | 4"],
    ["calendar", "달력", "겹침", "두 일정이 같은 주에 겹치거나 연휴에 걸릴 때", "겹침이 없는 단순 일정", "이름 | 시작 | 끝 | 줄(1줄·2줄) | 색\n쉬는 날 | 날짜 | 이름\n색: 진한색 하늘색 파랑 청록 회색 연한색", "1기 집합 연수 | 2027-01-25 | 2027-01-28 | 1줄 | 진한색\n2기 집합 연수 | 2027-02-01 | 2027-02-04 | 1줄 | 하늘색\n1기 학교 실행 | 2027-02-01 | 2027-02-05 | 2줄 | 청록\n성과공유회 | 2027-02-17 | | 1줄 | 회색\n쉬는 날 | 2027-02-08 | 대체휴일"],
    ["timetable", "시간표", "시간 배치", "여러 날의 과정을 시간대로 보일 때", "하루짜리 행사", "# 날 이름 (1~6개)\n시각 | 칸 이름 (2~14개)\n날 번호 | 시작 칸 | 칸 수 | 제목 | 설명 | 색", "# 1일차 | 2일차 | 3일차\n시각 | 09 | 10 | 11 | 13 | 14 | 15\n1 | 1 | 1 | 등록·개회 | | 회색\n1 | 2 | 2 | 수업 읽기 | 1~2차시 | 진한색\n1 | 4 | 3 | 단원 다시 짜기 | 3~5차시 | 파랑\n2 | 1 | 3 | 수업 만들기 | 6~8차시 | 하늘색\n2 | 4 | 3 | 동료 검토 | 9~11차시 | 진한색\n3 | 1 | 3 | 현장 방문 | 12~14차시 | 청록\n3 | 4 | 2 | 나눔 | 15~16차시 | 파랑\n3 | 6 | 1 | 폐회 | | 회색"],
    ["dayline", "하루 동선", "동시 진행", "같은 시각에 두 팀이나 차량이 함께 움직일 때", "일정이 한 줄뿐일 때", "줄 이름 | 시작 | 끝 | 할 일 | 색\n시각은 9 또는 13:30", "연수생 | 9 | 10 | 이동 | 회색\n연수생 | 10 | 12 | 기관 방문 | 진한색\n연수생 | 12 | 13:30 | 점심 | 연한색\n연수생 | 13:30 | 17 | 공연과 나눔 | 파랑\n버스 | 8:30 | 9 | 대기 | 연한색\n버스 | 9 | 10 | 운행 | 청록\n버스 | 10 | 12 | 주차장 대기 | 연한색\n안전 담당 | 9 | 9:30 | 인원 확인 | 회색\n안전 담당 | 17 | 17:30 | 인원 확인 | 회색"],
    ["cutaway", "단면 건물", "한 지붕 아래 자산", "우리가 가진 사람·자료·기술을 한눈에 보일 때", "로고와 아이콘 늘어놓기", "# 지붕 글\n이름 | 그림(책·강사·상담·지도·연구·화면) | 근거 | 이 사업에서 (4줄·6줄)", "# 제안사가 이미 가진 것\n교재 편집 | 책 | 편집자 20명 | 활동지를 감수\n연수 강사 | 강사 | 강사 60명 | 수업을 함께 봄\n지역 거점 | 지도 | 거점 12곳 | 학교를 방문\n상담 창구 | 상담 | 평일 9~18시 | 문의에 답변"],
    ["trail", "성장 길", "사람이 자라는 과정", "교육생이나 멘토가 단계를 밟아 자랄 때", "같은 크기 화살표", "단계 | 때 | 내용1 | 내용2 (4~7줄)", "입문 | 3월 | 기초 강의 | 8시간\n첫 수업 | 4월 | 함께 준비 | 1회\n되돌아보기 | 5월 | 녹화 보기 | 2회\n나눔 | 7월 | 사례 발표 | 1회"],
    ["sidomap", "시도 지도", "지역 나눔", "17개 시도를 권역으로 나눠 맡을 때", "실제 지형을 정밀하게 그리기", "권역 | 시도(두 글자, 띄어 쓰기) | 설명1 | 설명2 (2~6줄)", "수도권·강원 | 서울 인천 경기 강원 | 담당 2명 | 3월 방문\n충청권 | 대전 세종 충북 충남 | 담당 1명 | 3월 방문\n호남·제주 | 광주 전북 전남 제주 | 담당 1명 | 4월 방문\n영남권 | 부산 대구 울산 경북 경남 | 담당 2명 | 4월 방문"]
  ].map(function (x) { return { id: x[0], name: x[1], rel: x[2], when: x[3], avoid: x[4], format: x[5], sample: x[6] }; });
  function draw(id, text) { if (!Object.prototype.hasOwnProperty.call(D, id)) throw new Error("없는 도식입니다: " + id); return D[id](parse(text)); }
  function block(b) { try { return draw(b.fig, b.text); } catch (x) { return '<div class="note">※ 도식을 그리지 못했습니다: ' + e(x.message) + "</div>"; } }
  var API = { version: "ver2", list: LIST, draw: draw, block: block };
  if (typeof module !== "undefined" && module.exports) module.exports = API; else root.STDFIGS = API;
})(this);
