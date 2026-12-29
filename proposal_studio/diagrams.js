/* 제안서 도식·차트 생성기 — 웹 앱(app.html)과 PDF 엔진(render.py → node)이 같은 코드를 쓴다.
   모든 색은 테마 CSS 변수(--primary 등)를 style 로 참조하므로 테마를 바꾸면 도식 색도 바뀐다.
   입력 텍스트는 전부 esc() 로 이스케이프한다(외부 데이터를 SVG 에 그대로 넣지 않음). */
(function (root) {
  "use strict";
  var ICONS = {};
  function setIcons(m) { ICONS = m || {}; }
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }
  function plain(s) { return String(s == null ? "" : s).replace(/\*\*/g, ""); }
  var V = function (k) { return "var(--" + k + ")"; };
  // 한글 기준 글자 폭 ≈ 글자 크기, 영문·숫자·공백은 0.55
  function tw(s, fs) { var w = 0; for (var i = 0; i < s.length; i++) w += /[ᄀ-￿]/.test(s[i]) ? 1 : 0.56; return w * fs; }
  function wrap(s, maxW, fs, maxLines) {
    var out = [], words = plain(s).split(/\s+/), line = "";
    words.forEach(function (w) { var t = line ? line + " " + w : w; if (tw(t, fs) > maxW && line) { out.push(line); line = w; } else line = t; });
    if (line) out.push(line);
    if (maxLines && out.length > maxLines) { out = out.slice(0, maxLines); out[maxLines - 1] = out[maxLines - 1].replace(/.{0,1}$/, "…"); }
    return out;
  }
  function text(x, y, s, o) {
    o = o || {}; var fs = o.fs || 13, lines = o.w ? wrap(s, o.w, fs, o.lines || 3) : [plain(s)], lh = fs * 1.3;
    var y0 = y - (o.mid ? (lines.length - 1) * lh / 2 : 0);
    return '<text x="' + x + '" y="' + y0 + '" text-anchor="' + (o.anchor || "middle") + '" dominant-baseline="middle" style="font-size:' + fs + 'px;font-weight:' + (o.bold ? 800 : 500) + ';fill:' + (o.fill || V("ink")) + '">' +
      lines.map(function (l, i) { return '<tspan x="' + x + '" dy="' + (i ? lh : 0) + '">' + esc(l) + "</tspan>"; }).join("") + "</text>";
  }
  function svg(w, h, body, label) { return '<svg class="dg" viewBox="0 0 ' + w + " " + h + '" width="100%" role="img" aria-label="' + esc(label || "도식") + '" style="display:block;max-height:' + Math.round(h * 0.42) + 'mm;font-family:inherit">' + body + "</svg>"; }
  function icon(name, x, y, size, color) {
    var ic = ICONS[name]; if (!ic) return "";
    var s = (size || 24) / 24;
    return '<g transform="translate(' + x + "," + y + ") scale(" + s + ')" style="fill:none;stroke:' + (color || V("primary")) + ';stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round">' + ic.d + "</g>";
  }
  function iconHtml(name, size) { var ic = ICONS[name]; if (!ic) return ""; return '<svg viewBox="0 0 24 24" width="' + (size || 22) + '" height="' + (size || 22) + '" aria-hidden="true" style="fill:none;stroke:currentColor;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round">' + ic.d + "</svg>"; }
  var FILLS = ["primary", "secondary", "accent", "primary-dark", "muted"];
  function fill(i) { return V(FILLS[i % FILLS.length]); }
  var NUM = "①②③④⑤⑥⑦⑧";

  // 순환(PDCA·환류): 원 위에 단계, 가운데 제목
  function cycle(b) {
    var it = b.items || [], n = Math.max(it.length, 1), W = 600, H = 350, cx = 300, cy = 175, R = 118, r = 54, out = "";
    out += '<circle cx="' + cx + '" cy="' + cy + '" r="' + R + '" style="fill:none;stroke:' + V("line") + ';stroke-width:10"/>';
    it.forEach(function (s, i) {
      var a = -Math.PI / 2 + i * 2 * Math.PI / n, a2 = a + Math.PI / n, x = cx + R * Math.cos(a), y = cy + R * Math.sin(a);
      var ax = cx + R * Math.cos(a2), ay = cy + R * Math.sin(a2), d = a2 * 180 / Math.PI + 90;
      out += '<path d="M-7,-6 L5,0 L-7,6 Z" transform="translate(' + ax + "," + ay + ") rotate(" + d + ')" style="fill:' + V("muted") + '"/>';
      out += '<circle cx="' + x + '" cy="' + y + '" r="' + r + '" style="fill:' + fill(i) + ';stroke:' + V("soft") + ';stroke-width:4"/>';
      out += s.icon ? icon(s.icon, x - 11, y - 34, 22, "#fff") + text(x, y + 6, s.title, { fs: 13, bold: 1, w: 92, fill: "#fff", mid: 1, lines: 2 })
                    : text(x, y, s.title, { fs: 14, bold: 1, w: 92, fill: "#fff", mid: 1, lines: 2 });
      if (s.body) { var bx = x + (Math.cos(a) >= -0.01 ? r + 10 : -r - 10), anc = Math.abs(Math.cos(a)) < 0.2 ? "middle" : (Math.cos(a) > 0 ? "start" : "end");
        var by = y;
        if (Math.abs(Math.cos(a)) < 0.2) bx = x + r + 12, anc = "start";
        out += text(bx, by, s.body, { fs: 11.5, w: 150, anchor: anc, fill: V("muted"), mid: 1 }); }
    });
    if (b.center) out += text(cx, cy, b.center, { fs: 15, bold: 1, w: 120, fill: V("primary-dark"), mid: 1 });
    return svg(W, H, out, b.center || "순환 도식");
  }
  // 위계(피라미드): 위가 좁다. items[0]=꼭대기
  function pyramid(b) {
    var it = b.items || [], n = Math.max(it.length, 1), W = 600, rowH = 52, H = n * (rowH + 6) + 8, top = 70, base = 330, out = "";
    it.forEach(function (s, i) {
      var y = 4 + i * (rowH + 6), w1 = top + (base - top) * i / n, w2 = top + (base - top) * (i + 1) / n, x0 = 175;
      out += '<path d="M' + (x0 - w1 / 2) + "," + y + " L" + (x0 + w1 / 2) + "," + y + " L" + (x0 + w2 / 2) + "," + (y + rowH) + " L" + (x0 - w2 / 2) + "," + (y + rowH) + ' Z" style="fill:' + fill(i) + '"/>';
      out += text(x0, y + rowH / 2, s.title, { fs: 13, bold: 1, w: Math.max(w1, 60) + 10, fill: "#fff", mid: 1, lines: 2 });
      out += '<line x1="' + (x0 + w2 / 2 + 8) + '" y1="' + (y + rowH / 2) + '" x2="350" y2="' + (y + rowH / 2) + '" style="stroke:' + V("line") + ';stroke-dasharray:3 3"/>';
      if (s.body) out += text(358, y + rowH / 2, s.body, { fs: 12, w: 236, anchor: "start", mid: 1, lines: 3 });
    });
    return svg(W, H, out, "위계 도식");
  }
  // 결합(벤): 2~3개 원의 교집합, 가운데 결합 효과
  function venn(b) {
    var it = (b.items || []).slice(0, 3), n = it.length || 2, W = 600, H = n === 3 ? 350 : 240, R = n === 3 ? 92 : 100, out = "";
    var P = n === 3 ? [[245, 120], [355, 120], [300, 215]] : [[230, 120], [370, 120]];
    it.forEach(function (s, i) { out += '<circle cx="' + P[i][0] + '" cy="' + P[i][1] + '" r="' + R + '" style="fill:' + fill(i) + ';fill-opacity:.22;stroke:' + fill(i) + ';stroke-width:2"/>'; });
    var L = n === 3 ? [[205, 85], [395, 85], [300, 268]] : [[180, 120], [420, 120]];
    it.forEach(function (s, i) { out += text(L[i][0], L[i][1], s.title, { fs: 14, bold: 1, w: 110, fill: V("primary-dark"), mid: 1, lines: 2 }) + (s.body ? text(L[i][0], L[i][1] + 30, s.body, { fs: 11, w: 120, fill: V("muted"), mid: 1, lines: 2 }) : ""); });
    if (b.center) { var c = n === 3 ? [300, 150] : [300, 120]; out += '<rect x="' + (c[0] - 52) + '" y="' + (c[1] - 18) + '" width="104" height="36" rx="18" style="fill:' + V("primary") + '"/>' + text(c[0], c[1], b.center, { fs: 12.5, bold: 1, w: 96, fill: "#fff", mid: 1, lines: 1 }); }
    return svg(W, H, out, "결합 도식");
  }
  // 로드맵(시간 흐름): 가로 선 위 시점, 아래 내용
  function roadmap(b) {
    var it = b.items || [], n = Math.max(it.length, 1), W = 600, H = 190, pad = Math.min(80, (600 / Math.max(n, 1)) / 2), gap = (W - pad * 2) / Math.max(n - 1, 1), out = "";
    out += '<line x1="' + pad + '" y1="62" x2="' + (W - pad) + '" y2="62" style="stroke:' + V("line") + ';stroke-width:6;stroke-linecap:round"/>';
    if (b.now != null) out += '<line x1="' + pad + '" y1="62" x2="' + (pad + gap * b.now) + '" y2="62" style="stroke:' + V("primary") + ';stroke-width:6;stroke-linecap:round"/>';
    it.forEach(function (s, i) {
      var x = n === 1 ? W / 2 : pad + gap * i, cw = Math.min(gap, 150) - 8;
      out += text(x, 28, s.when, { fs: 12, bold: 1, fill: V("primary") });
      out += '<circle cx="' + x + '" cy="62" r="11" style="fill:' + (s.key ? V("accent") : V("primary")) + ';stroke:#fff;stroke-width:3"/>';
      out += text(x, 96, s.title, { fs: 13, bold: 1, w: cw, mid: 0, lines: 2 });
      if (s.body) out += text(x, 134, s.body, { fs: 11, w: cw, fill: V("muted"), lines: 3 });
    });
    return svg(W, H, out, "추진 로드맵");
  }
  // 깔때기(선발·모집·참여 단계 수치)
  function funnel(b) {
    var it = b.items || [], n = Math.max(it.length, 1), W = 440, rowH = 46, H = n * (rowH + 6), out = "";
    it.forEach(function (s, i) {
      var y = i * (rowH + 6), w1 = 230 - i * (130 / n), w2 = 230 - (i + 1) * (130 / n), x0 = 118;
      out += '<path d="M' + (x0 - w1 / 2) + "," + y + " L" + (x0 + w1 / 2) + "," + y + " L" + (x0 + w2 / 2) + "," + (y + rowH) + " L" + (x0 - w2 / 2) + "," + (y + rowH) + ' Z" style="fill:' + fill(i) + '"/>';
      out += text(x0, y + rowH / 2, s.value, { fs: 16, bold: 1, fill: "#fff" });
      out += text(248, y + rowH / 2 - (s.body ? 8 : 0), s.title, { fs: 13, bold: 1, anchor: "start" }) + (s.body ? text(248, y + rowH / 2 + 11, s.body, { fs: 11, anchor: "start", fill: V("muted"), w: 188, lines: 1 }) : "");
    });
    return svg(W, H, out, "단계별 규모");
  }
  // 추진체계(허브): 가운데 주체, 둘레 협력 주체
  function hub(b) {
    var it = b.items || [], n = Math.max(it.length, 1), W = 600, H = 330, cx = 300, cy = 165, out = "";
    it.forEach(function (s, i) {
      var a = -Math.PI / 2 + i * 2 * Math.PI / n, x = cx + 205 * Math.cos(a), y = cy + 118 * Math.sin(a);
      out += '<line x1="' + cx + '" y1="' + cy + '" x2="' + x + '" y2="' + y + '" style="stroke:' + V("secondary") + ';stroke-width:2;stroke-dasharray:5 4"/>';
    });
    out += '<circle cx="' + cx + '" cy="' + cy + '" r="62" style="fill:' + V("primary") + '"/>' + text(cx, cy, b.center || "", { fs: 15, bold: 1, w: 104, fill: "#fff", mid: 1, lines: 3 });
    it.forEach(function (s, i) {
      var a = -Math.PI / 2 + i * 2 * Math.PI / n, x = cx + 205 * Math.cos(a), y = cy + 118 * Math.sin(a);
      out += '<rect x="' + (x - 84) + '" y="' + (y - 33) + '" width="168" height="66" rx="12" style="fill:' + V("soft") + ";stroke:" + fill(i) + ';stroke-width:2"/>';
      out += text(x, y - (s.body ? 15 : 0), s.title, { fs: 13, bold: 1, w: 158, lines: 1, fill: V("primary-dark") }) + (s.body ? text(x, y + 11, s.body, { fs: 10.2, w: 158, lines: 2, fill: V("muted"), mid: 1 }) : "");
    });
    return svg(W, H, out, "추진체계");
  }
  // 막대(가로, 한 계열): 직접 값 표시, 단일 색(크기 비교) — 강조 항목만 accent
  function bars(b) {
    var it = b.items || [], W = 600, rowH = 30, H = it.length * rowH + (b.unit ? 22 : 6), max = b.max || Math.max.apply(null, it.map(function (x) { return +x.value || 0; }).concat([1])), lx = 150, bw = 380, out = "";
    if (b.unit) out += text(W - 4, 9, "(단위: " + b.unit + ")", { fs: 10.5, anchor: "end", fill: V("muted") });
    var y0 = b.unit ? 20 : 2;
    it.forEach(function (s, i) {
      var y = y0 + i * rowH, w = Math.max(2, bw * (+s.value || 0) / max);
      out += text(lx - 10, y + rowH / 2, s.label, { fs: 12, anchor: "end", w: lx - 14, lines: 1 });
      out += '<rect x="' + lx + '" y="' + (y + 6) + '" width="' + w + '" height="' + (rowH - 12) + '" rx="4" style="fill:' + (s.hi ? V("accent") : V("primary")) + '"/>';
      out += text(lx + w + 8, y + rowH / 2, (+s.value).toLocaleString("ko-KR"), { fs: 12, bold: 1, anchor: "start" });
    });
    return svg(W, H, out, b.title || "막대 그래프");
  }
  // 도넛(구성비): 범례 + 비율 직접 표시, 조각 사이 흰 간격
  function donut(b) {
    var it = b.items || [], tot = it.reduce(function (a, x) { return a + (+x.value || 0); }, 0) || 1, W = 440, H = 220, cx = 105, cy = 110, R = 92, r = 56, a0 = -Math.PI / 2, out = "";
    it.forEach(function (s, i) {
      var f = (+s.value || 0) / tot, a1 = a0 + f * 2 * Math.PI, lg = f > 0.5 ? 1 : 0;
      var p = function (rr, a) { return (cx + rr * Math.cos(a)).toFixed(1) + "," + (cy + rr * Math.sin(a)).toFixed(1); };
      out += '<path d="M' + p(R, a0) + " A" + R + "," + R + " 0 " + lg + " 1 " + p(R, a1) + " L" + p(r, a1) + " A" + r + "," + r + " 0 " + lg + " 0 " + p(r, a0) + ' Z" style="fill:' + fill(i) + ';stroke:#fff;stroke-width:2"/>';
      var ly = 40 + i * 30; out += '<rect x="222" y="' + (ly - 7) + '" width="14" height="14" rx="3" style="fill:' + fill(i) + '"/>' + text(244, ly, s.label, { fs: 12.5, anchor: "start", w: 130, lines: 1 }) + text(W - 8, ly, Math.round(f * 1000) / 10 + "%", { fs: 12.5, bold: 1, anchor: "end" });
      a0 = a1;
    });
    if (b.center) out += text(cx, cy, b.center, { fs: 14, bold: 1, w: 100, mid: 1, fill: V("primary-dark") });
    return svg(W, H, out, b.title || "구성비");
  }

  /* ───── 2025~26 수주 제안서식 레이아웃 블록(HTML) ───── */
  function m(s) { return esc(s).replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>").replace(/==(.+?)==/g, "<mark>$1</mark>").replace(/__(?=[^\s_])(.+?[^\s_]|[^\s_])__/g, "<u><strong>$1</strong></u>").replace(/\n/g, "<br>"); }
  function ic(n, sz) { return n && ICONS[n] ? '<span class="xi">' + iconHtml(n, sz || 16) + "</span>" : ""; }
  function badge(b) { return b ? '<span class="xbadge">' + esc(b) + "</span>" : ""; }
  // 결론 띠(어두운 바탕, 도식 맨 아래) · 전제 띠(테두리, 도식 맨 위)
  function band(b) { return '<div class="xband ' + (b.tone === "line" ? "line" : "dark") + '">' + ic(b.icon || (b.tone === "line" ? "circle-help" : "badge-check"), 16) + "<span>" + m(b.text) + "</span></div>"; }
  // 단계 카드열: 머리띠(번호·제목·영문 소제목) + 체크 목록, 사이 화살표, 강조 카드 1개
  function steps(b) {
    var it = b.items || [];
    return '<div class="xsteps" style="grid-template-columns:' + it.map(function () { return "1fr"; }).join(" 14px ") + '">' + it.map(function (s, i) {
      return (i ? '<div class="xarr">›</div>' : "") + '<div class="xstep' + (s.hi ? " hi" : "") + '">' + badge(s.badge) + '<div class="xh">' + ic(s.icon, 18) + "<b>" + esc(s.no || String(i + 1).padStart(2, "0")) + ". " + esc(plain(s.title)) + "</b>" + (s.en ? "<small>" + esc(s.en) + "</small>" : "") + "</div>" +
        (s.sub ? '<div class="xsub">' + m(s.sub) + "</div>" : "") + '<ul class="xchk">' + (s.checks || []).map(function (c) { return "<li>" + m(c) + "</li>"; }).join("") + "</ul></div>";
    }).join("") + "</div>" + (b.result ? band({ text: b.result }) : "");
  }
  // 수직 흐름: 왼쪽 단계 칸(STEP·제목·주체) + 오른쪽 내용(칩·본문), 아래 화살표, 마지막 결론 띠
  function vflow(b) {
    return '<div class="xvflow">' + (b.items || []).map(function (s, i) {
      return (i ? '<div class="xdown">↓</div>' : "") + '<div class="xv' + (s.hi ? " hi" : "") + '">' + badge(s.badge) + '<div class="xl"><span class="xtag">' + esc(s.step || (i + 1) + "단계") + "</span><b>" + esc(plain(s.title)) + "</b>" + (s.owner ? "<small>" + esc(s.owner) + "</small>" : "") + '</div><div class="xr">' +
        (s.chips ? '<div class="xchips">' + s.chips.map(function (c) { return "<span>" + esc(c) + "</span>"; }).join("<i>+</i>") + "</div>" : "") + (s.body ? '<div class="xbody">' + ic(s.icon, 18) + "<span>" + m(s.body) + "</span></div>" : "") + "</div></div>";
    }).join("") + (b.result ? '<div class="xdown">↓</div>' + band({ text: b.result }) : "") + "</div>";
  }
  // 번호 카드 격자(차별성 6가지 등): 큰 연한 번호 + 아이콘 + 제목 + 본문
  function numcards(b) {
    var it = b.items || [], cols = b.cols || (it.length % 3 === 0 ? 3 : 2);
    return '<div class="xnum" style="grid-template-columns:repeat(' + cols + ',1fr)">' + it.map(function (c, i) {
      return '<div class="xn' + (c.hi ? " hi" : "") + '">' + badge(c.badge) + '<div class="xnh"><span class="no">' + String(i + 1).padStart(2, "0") + "</span>" + ic(c.icon, 16) + "</div><b>" + esc(plain(c.title)) + "</b><p>" + m(c.body || "") + "</p></div>";
    }).join("") + "</div>" + (b.result ? band({ text: b.result }) : "");
  }
  // 병렬 트랙: 두세 개 열, 열마다 머리띠 + 역할 배지 단계, 아래 합류 결론
  function tracks(b) {
    var it = b.items || [];
    return (b.head ? '<div class="xthead">' + ic("building-2", 16) + "<b>" + m(b.head) + "</b></div>" : "") + '<div class="xtracks" style="grid-template-columns:repeat(' + it.length + ',1fr)">' + it.map(function (t, k) {
      return '<div class="xt t' + (k % 3) + '"><div class="xth">' + esc(plain(t.title)) + "</div>" + (t.steps || []).map(function (s, i) {
        return (i ? '<div class="xdown s">↓</div>' : "") + '<div class="xts"><span class="xrole">' + esc(s.role || "") + "</span><div><small>" + esc(s.when || "") + "</small><b>" + esc(plain(s.title)) + "</b></div></div>";
      }).join("") + "</div>";
    }).join("") + "</div>" + (b.result ? '<div class="xdown">↓</div>' + band({ text: b.result }) : "");
  }
  // 구성원 열(컨소시엄): 이름 + 주관/협력 꼬리표 + 역할 띠 + 주요 실적
  function members(b) {
    var it = b.items || [];
    return '<div class="xmem" style="grid-template-columns:repeat(' + it.length + ',1fr)">' + it.map(function (c) {
      return '<div class="xm' + (c.lead ? " lead" : "") + '"><b class="nm">' + esc(c.name) + '</b><span class="rl">' + (c.lead ? "★ 주관기관" : "협력기관") + '</span><div class="sm">' + m(c.summary || "") + '</div><div class="pt"><small>&lt;주요 실적 및 성과&gt;</small><ul>' + (c.points || []).map(function (p) { return "<li>" + m(p) + "</li>"; }).join("") + "</ul></div></div>";
    }).join("") + "</div>";
  }
  // 대비(기존 vs 본 제안): 왼쪽 회색, 오른쪽 강조
  function versus(b) {
    return '<div class="xvs"><div class="a"><b>' + esc(b.left_title || "일반적 방식") + "</b><ul>" + (b.left || []).map(function (x) { return "<li>" + m(x) + "</li>"; }).join("") + '</ul></div><div class="mid">▶</div><div class="b"><b>' + esc(b.right_title || "본 제안") + "</b><ul>" + (b.right || []).map(function (x) { return "<li>" + m(x) + "</li>"; }).join("") + "</ul></div></div>" + (b.result ? band({ text: b.result }) : "");
  }

  // 지붕형(2024 비상 '사업 이해'): 꼭대기 목표 → 기둥 3~4개(각 제목·밑받침) → 바닥 띠(기반)
  function arch(b) {
    var it = b.pillars || b.items || [];
    return '<div class="xarch"><div class="roof"><span>' + m(b.top || b.title || "") + '</span></div>' + (b.mid ? '<div class="mid">' + (b.mid_left ? '<span class="side">' + m(b.mid_left) + '</span>' : "") + '<b>' + m(b.mid) + '</b>' + (b.mid_right ? '<span class="side">' + m(b.mid_right) + '</span>' : "") + "</div>" : "") +
      '<div class="cols" style="grid-template-columns:repeat(' + Math.max(1, it.length) + ',1fr)">' + it.map(function (p) {
        return '<div class="pil"><div class="cap">' + ic(p.icon, 16) + "<b>" + m(p.title) + '</b></div><div class="foot">' + m(p.body || "") + "</div></div>";
      }).join("") + "</div>" + (b.base ? '<div class="base">' + m(b.base) + "</div>" : "") + "</div>";
  }
  // 협업 쌍(2024 비상 '전제조건'): 두 주체 머리 + 가운데 원 + 행마다 [왼쪽 약속 | 오른쪽 약속]
  function pair(b) {
    var rows = b.rows || [];
    return '<div class="xpair"><div class="heads"><span class="l">' + m(b.left || "") + '</span><span class="c">' + m(b.center || "협력") + '</span><span class="r">' + m(b.right || "") + "</span></div>" +
      rows.map(function (r) {
        var cell = function (x, side) { x = x || {}; return '<div class="cell ' + side + '"><b>' + m(x.title || "") + "</b>" + ((x.items || []).length ? "<ul>" + x.items.map(function (i) { return "<li>" + m(i) + "</li>"; }).join("") + "</ul>" : "") + "</div>"; };
        return '<div class="prow">' + cell(r[0], "l") + cell(r[1], "r") + "</div>";
      }).join("") + "</div>" + (b.result ? band({ text: b.result }) : "");
  }
  // 조립 도식(board, 2026-12-20): 왼쪽 이름표 열 + 행마다 칸(진한 머리띠 + 옅은 본문의 두 층), 칸 사이 ›, 행 사이 ▼, 맨 아래 결론 띠.
  // 칸: {h:머리, t:본문(줄바꿈 \n), n:큰 숫자, u:단위, hi:강조(도식 전체 1~2개), tag:꼬리표}. 행: {label, sub, cells, flow(칸 사이 화살표), cols(열 수 고정)}
  function board(b) {
    var rows = b.rows || [], lw = b.label_w || 26;
    var head = b.cols ? '<div class="xbr xbhd" style="grid-template-columns:' + lw + 'mm 1fr"><div class="xbl0">' + esc(b.corner || "") + '</div><div class="xbc" style="grid-template-columns:repeat(' + b.cols.length + ',1fr)">' + b.cols.map(function (c) { return "<span>" + m(c) + "</span>"; }).join("") + "</div></div>" : "";
    return '<div class="xbd">' + head + rows.map(function (r, i) {
      var cs = r.cells || [], n = r.cols || cs.length, flow = r.flow, tpl = [];
      for (var k = 0; k < cs.length; k++) { tpl.push("1fr"); if (flow && k < cs.length - 1) tpl.push("11px"); }
      var inner = cs.map(function (c, k) {
        var body = (c.n != null ? '<div class="xbn"><strong>' + esc(c.n) + "</strong>" + (c.u ? "<em>" + esc(c.u) + "</em>" : "") + "</div>" : "") + (c.t ? '<div class="xbt">' + m(c.t) + "</div>" : "");
        if (c.empty) return (flow && k ? "<div></div>" : "") + "<div></div>";
        return (flow && k ? '<div class="xarr">›</div>' : "") + '<div class="xbx' + (c.hi ? " hi" : "") + '">' + (c.tag ? '<span class="xbtag">' + esc(c.tag) + "</span>" : "") + (c.h ? '<div class="xbh">' + m(c.h) + "</div>" : "") + '<div class="xbb">' + body + "</div></div>";
      }).join("");
      return (i && b.down !== false ? '<div class="xdown s">▼</div>' : "") + '<div class="xbr' + (r.hi ? " hi" : "") + '" style="grid-template-columns:' + lw + 'mm 1fr"><div class="xbl"><b>' + m(r.label || "") + "</b>" + (r.sub ? "<small>" + m(r.sub) + "</small>" : "") + '</div><div class="xbc" style="grid-template-columns:' + (r.cols ? "repeat(" + r.cols + ",1fr)" : tpl.join(" ")) + '">' + inner + "</div></div>";
    }).join("") + "</div>" + (b.result ? '<div class="xdown">▼</div>' + band({ text: b.result }) : "");
  }
  /* 표준안 ver2 도식: {type:'fig', fig:'funnel', text:'줄마다 칸 | 칸'} */
  var SF = typeof require === "function" && typeof module !== "undefined" ? require("./std/figs.js") : root.STDFIGS;
  function fig(b) { return SF ? SF.block(b) : ""; }
  // 주고받는 순서(2026-12-25, 원본의 절차 그림): actors=[이름] 2~5, msgs=[{from,to,text}] (번호는 0부터)
  function seq(b) {
    var A = (b.actors || []).slice(0, 5), M = (b.msgs || []).slice(0, 10), n = Math.max(1, A.length), W = 660, cw = W / n, H = 46 + M.length * 30;
    var X0 = function (i) { return cw * (Math.max(0, Math.min(n - 1, +i || 0)) + 0.5); };
    var d = A.map(function (a, i) { return '<line x1="' + X0(i) + '" y1="30" x2="' + X0(i) + '" y2="' + H + '" style="stroke:' + V("line") + ';stroke-dasharray:3 3"/><rect x="' + (X0(i) - cw * 0.4) + '" y="2" width="' + cw * 0.8 + '" height="28" rx="3" style="fill:' + V(i % 2 ? "primary-dark" : "primary") + '"/>' + text(X0(i), 17, a, { fs: 12, bold: 1, fill: "#fff", w: cw * 0.76, lines: 1 }); }).join("");
    d += M.map(function (q, k) {
      var y = 56 + k * 30, x1 = X0(q.from), x2 = X0(q.to), dir = x2 >= x1 ? 1 : -1;
      if (x1 === x2) return '<rect x="' + (x1 - cw * 0.42) + '" y="' + (y - 13) + '" width="' + cw * 0.84 + '" height="21" rx="3" style="fill:' + V("soft") + ';stroke:' + V("accent") + '"/>' + text(x1, y - 2, q.text, { fs: 11, w: cw * 0.8, lines: 1 });
      return '<line x1="' + x1 + '" y1="' + y + '" x2="' + (x2 - 6 * dir) + '" y2="' + y + '" style="stroke:' + V("primary") + ';stroke-width:1.6"/><path d="M' + x2 + " " + y + "l" + (-8 * dir) + " -4v8z" + '" style="fill:' + V("primary") + '"/>' + text((x1 + x2) / 2, y - 8, q.text, { fs: 11, w: Math.abs(x2 - x1) - 10, lines: 1 });
    }).join("");
    return svg(W, H, d, b.title || "순서");
  }
  // 단계 행(원본의 '때 → 하는 일'): rows=[{when,title,body}]
  function chevrons(b) {
    return '<div class="xchev">' + (b.rows || []).slice(0, 8).map(function (r, i) { return '<div class="cr c' + (i % 3) + '"><span class="w">' + m(r.when || "") + '</span><b>' + m(r.title || "") + '</b><span class="t">' + m(r.body || "") + "</span></div>"; }).join("") + "</div>";
  }
  // 꺾은선(누적·추이): labels=[때], values=[수]. 실제 계획 값만
  function line(b) {
    var L = b.labels || [], v = (b.values || []).map(function (x) { return +String(x).replace(/,/g, "") || 0; }), n = v.length; if (n < 2) return "";
    var W = 660, H = 150, mx = Math.max.apply(null, v) || 1, X0 = function (i) { return 40 + i * (600 / (n - 1)); }, Y = function (x) { return 118 - 96 * x / mx; };
    var d = '<line x1="30" y1="118" x2="650" y2="118" style="stroke:' + V("line") + '"/><polyline points="' + v.map(function (x, i) { return X0(i) + "," + Y(x); }).join(" ") + '" style="fill:none;stroke:' + V("primary") + ';stroke-width:2.4"/>';
    d += v.map(function (x, i) { return '<circle cx="' + X0(i) + '" cy="' + Y(x) + '" r="4" style="fill:#fff;stroke:' + V("primary") + ';stroke-width:2"/>' + text(X0(i), Y(x) - 12, x.toLocaleString("en-US") + (b.unit || ""), { fs: 10.5, bold: 1 }) + text(X0(i), 134, L[i] || "", { fs: 11, fill: V("muted") }); }).join("");
    return svg(W, H, d, b.title || "추이");
  }
  var X = { seq: seq, chevrons: chevrons, line: line, fig: fig, board: board, arch: arch, pair: pair, band: band, steps: steps, vflow: vflow, numcards: numcards, tracks: tracks, members: members, versus: versus };
  var R = { cycle: cycle, pyramid: pyramid, venn: venn, roadmap: roadmap, funnel: funnel, hub: hub, bars: bars, donut: donut };
  function render(b) {
    var x = X[b && b.type];
    if (x) return '<div class="diagram x">' + (b.title ? '<div class="xtitle">' + m(b.title) + "</div>" : "") + (b.premise ? band({ text: b.premise, tone: "line" }) : "") + x(b) + (b.note ? '<div class="note">※ ' + esc(plain(b.note)) + "</div>" : "") + "</div>";
    var f = R[b && b.type]; return f ? '<div class="diagram">' + (b.title ? '<div class="btitle">' + esc(plain(b.title)) + "</div>" : "") + f(b) + (b.note ? '<div class="note">※ ' + esc(plain(b.note)) + "</div>" : "") + "</div>" : ""; }
  var API = { setIcons: setIcons, render: render, iconHtml: iconHtml, types: Object.keys(R).concat(Object.keys(X)), esc: esc };
  if (typeof module !== "undefined" && module.exports) module.exports = API; else root.DIAGRAMS = API;
})(this);
