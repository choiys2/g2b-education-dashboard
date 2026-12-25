#!/usr/bin/env python3
"""순환 인포그래픽 공용 틀 (사용자 선택 2026-12-25) — 관리 화면 '연결고리 한 장'·'데이터 흐름'·'샘브릿지 ver2' 가 함께 쓴다.

ring(uid, nodes, center, sub, lab_names) → HTML 문자열. 매일 바뀌는 숫자를 그대로 그리므로 그림 파일을 저장하지 않는다.
  nodes: n(번호) · t(짧은 이름) · v(큰 숫자, 짧게) · st(ok/warn/bad/none) · body(누르면 나오는 HTML — 호출하는 쪽에서 escape)
- 스크립트 없이 라디오 버튼 + CSS 로 고른다(키보드 화살표로도 이동). 처음에는 가장 막힌 단계가 열려 있다.
- 색은 막힘(빨강)·보강(주황)만 쓰고 상태는 글자로도 적는다. 좁은 화면은 원 대신 세로 단계형.
- 내용(내부 자료)은 이 파일에 없다. 외부 라이브러리 없음.
"""
import html
import math

E = lambda s: html.escape(str(s if s is not None else ""))
LAB = {"ok": "양호", "warn": "보강", "bad": "막힘", "none": "입력 전"}

CSS = """<style>
.rg{container-type:inline-size;margin:6px 0;padding:5px}
.rg-b{display:grid;gap:16px;align-items:center}
.rg-ring{position:relative;width:100%;max-width:560px;aspect-ratio:1;margin:0 auto;border:0;padding:0;min-width:0;container-type:inline-size}
.rg-ring svg{position:absolute;inset:0;width:100%;height:100%}
.rg-mid{position:absolute;left:30%;right:30%;top:50%;transform:translateY(-50%);text-align:center;color:var(--ink);word-break:keep-all}
.rg-mid b{display:block;font-size:clamp(15px,3.9cqw,21px);line-height:1.35}.rg-mid span{display:block;margin-top:5px;font-size:12.5px;line-height:1.5;color:var(--ink-2)}
.rg-n{--c:color-mix(in srgb,var(--muted) 50%,var(--surface));position:absolute;box-sizing:border-box;width:22%;height:22%;transform:translate(-50%,-50%);border-radius:50%;border:3px solid var(--c);background:var(--surface);color:var(--ink);
 display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;cursor:pointer;line-height:1.25;word-break:keep-all}
.rg-n input{position:absolute;opacity:0;width:100%;height:100%;margin:0;cursor:pointer;inset:0}
.rg-n .v{font-size:clamp(14px,3.5cqw,19px);font-weight:800;white-space:nowrap}.rg-n .t{font-size:12px;font-weight:700}.rg-n .s{font-size:12px;color:var(--muted)}
.rg-n.warn{--c:#d97706}.rg-n.bad{--c:#dc2626;background:color-mix(in srgb,#dc2626 8%,var(--surface))}.rg-n.warn .s{color:color-mix(in srgb,#d97706 60%,var(--ink))}.rg-n.bad .s{color:color-mix(in srgb,#dc2626 65%,var(--ink));font-weight:700}.rg-n.none{border-style:dashed}
.rg-n:hover{box-shadow:0 0 0 3px color-mix(in srgb,var(--accent) 25%,transparent)}
.rg-n:has(input:checked){box-shadow:0 0 0 4px var(--accent)}.rg-n:has(input:focus-visible){outline:3px solid var(--ink);outline-offset:5px}
.rg-p>div{border:1px solid var(--border);border-radius:12px;background:var(--surface);padding:15px 17px;font-size:13.5px;line-height:1.65;color:var(--ink)}
.rg-p>div+div{margin-top:10px}.rg-p h4{margin:0 0 7px;font-size:16px}.rg-p h4 small{font-size:12.5px;font-weight:700;color:var(--ink-2)}.rg-p p{margin:0 0 7px}
.rg-p dl{margin:0}.rg-p dt{font-size:12px;font-weight:700;color:var(--muted);margin-top:8px}.rg-p dd{margin:1px 0 0}
.rg-go{font:inherit;font-size:12.5px;font-weight:700;padding:7px 12px;margin:10px 6px 0 0;border:1px solid var(--border);border-radius:999px;background:var(--surface-2);color:var(--ink);cursor:pointer}
.rg-all{display:inline-flex;gap:7px;align-items:center;font-size:12.5px;color:var(--ink-2);margin-top:10px;cursor:pointer;min-height:32px}
@container (min-width:860px){.rg-b{grid-template-columns:minmax(0,1.1fr) minmax(0,1fr)}}
@container (max-width:480px){.rg-ring{aspect-ratio:auto;container-type:normal;display:flex;flex-direction:column;gap:18px}.rg-ring svg{display:none}
 .rg-mid{position:static;transform:none;text-align:left}
 .rg-n{position:relative;left:auto!important;top:auto!important;transform:none;width:100%;height:auto;min-height:50px;border-radius:12px;flex-direction:row;gap:9px;justify-content:flex-start;padding:7px 12px;text-align:left}
 .rg-n .v{order:2;margin-left:auto;font-size:15px}.rg-n .s{order:3;min-width:44px;text-align:right}
 .rg-n:not(:last-child)::after{content:'↓';position:absolute;left:50%;top:calc(100% + 1px);font-size:13px;line-height:16px;color:var(--muted)}
 .rg-n:last-child::after{content:'↺ 처음 단계로 이어집니다';position:absolute;left:12px;top:calc(100% + 5px);font-size:12px;color:var(--muted)}
 .rg-ring{padding-bottom:22px}}
@media print{.rg-p>div{display:block!important}}
</style>"""


def _arcs(n):
    """원 둘레의 화살표 n개(마지막은 처음으로 돌아가는 화살표)."""
    R, node, step, out = 390, 110, 360 / n, []
    half = math.degrees(2 * math.asin(node / (2 * R))) + 3.5
    pt = lambda a, r=R: (500 + r * math.sin(math.radians(a)), 500 - r * math.cos(math.radians(a)))
    for i in range(n):
        a, b = i * step + half, (i + 1) * step - half
        (x1, y1), (x2, y2), tip = pt(a), pt(b - 3), pt(b)
        p, q = pt(b - 3.4, R - 13), pt(b - 3.4, R + 13)
        c = "var(--accent)" if i == n - 1 else "var(--muted)"
        out.append(f"<path d='M{x1:.1f} {y1:.1f}A{R} {R} 0 0 1 {x2:.1f} {y2:.1f}' fill='none' stroke='{c}' stroke-width='6'/>"
                   f"<path d='M{tip[0]:.1f} {tip[1]:.1f}L{p[0]:.1f} {p[1]:.1f}L{q[0]:.1f} {q[1]:.1f}Z' fill='{c}'/>")
    return f"<svg viewBox='0 0 1000 1000' aria-hidden='true'>{''.join(out)}</svg>"


def go(pane, label="자세히 보기"):
    return f"<button type='button' class='rg-go' onclick='admPane(\"{E(pane)}\")'>{E(label)} →</button>"


def ring(uid, nodes, center, sub="", lab_names=None):
    names = {**LAB, **(lab_names or {})}
    n = len(nodes)
    if n < 3:
        return "<p style='color:var(--muted)'>데이터 준비 중</p>"
    first = next((i for s in ("bad", "warn") for i, x in enumerate(nodes) if x["st"] == s), 0)
    lab, pan, css = "", "", ""
    for i, x in enumerate(nodes):
        a = math.radians(i * 360 / n)
        st = x["st"] if x["st"] in LAB else "none"
        lab += (f"<label class='rg-n {st}' style='left:{50 + 39 * math.sin(a):.2f}%;top:{50 - 39 * math.cos(a):.2f}%'>"
                f"<input type='radio' name='{uid}' id='{uid}-{i}'{' checked' if i == first else ''}>"
                f"<span class='t'>{E(x['n'])} {E(x['t'])}</span><span class='v'>{E(x['v'])}</span><span class='s'>{E(names[st])}</span></label>")
        pan += f"<div class='{uid}-p{i}'><h4>{E(x['n'])} {E(x['t'])} <small>· {E(names[st])}</small></h4>{x['body']}</div>"
        css += f"#{uid}:has(#{uid}-{i}:checked) .{uid}-p{i},"
    css = (f"<style>@supports selector(:has(*)){{#{uid} .rg-p>div{{display:none}}{css}#{uid}:has(.rg-all input:checked) .rg-p>div{{display:block}}}}</style>")
    return (CSS + css + f"<div class='rg' id='{uid}'><div class='rg-b'><fieldset class='rg-ring' aria-label='{E(center)} — 단계를 고르면 설명이 나옵니다'>"
            + _arcs(n) + f"<div class='rg-mid'><b>{E(center)}</b><span>{E(sub)}</span></div>" + lab
            + f"</fieldset><div><div class='rg-p' aria-live='polite'>{pan}</div>"
            "<label class='rg-all'><input type='checkbox'> 모든 단계 설명 펼치기</label></div></div></div>")
