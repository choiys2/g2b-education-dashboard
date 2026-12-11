#!/usr/bin/env python3
"""
🏢 2027 CG 셀별 계획(관리 › 경영 판단, 2026-12-11) — 사업혁신전략 CG 경영계획(셀별 실행안)을 부서·셀 탭으로.
원본 정리본은 비공개 저장소 strategy_room/cg_plan_2027.json(내부 자료 — 외부 AI 미사용, Claude 가 정리).
탭은 CSS 라디오 방식(스크립트 없이 동작). 0 AI 호출.
"""
import html
import json
import os
from pathlib import Path

HERE = Path(__file__).resolve().parent
E = html.escape


def _private():
    env = os.environ.get("PRIVATE_DATA_DIR", "").strip()
    for d in ([Path(env)] if env else []) + [HERE / "_private", HERE / "private.local", HERE.parent / "vs-insight-private"]:
        if d.is_dir():
            return d
    return None


def load():
    p = _private()
    try:
        return json.loads((p / "strategy_room/cg_plan_2027.json").read_text(encoding="utf-8")) if p else None
    except Exception:  # noqa: BLE001
        return None


CSS = ("<style>.cgp input{position:absolute;opacity:0;pointer-events:none}.cgp .tl{display:flex;flex-wrap:wrap;gap:6px;margin:6px 0 10px}"
       ".cgp .tl label{cursor:pointer;padding:6px 12px;border:1px solid var(--border);border-radius:999px;font-size:12.8px;background:var(--surface-2)}"
       ".cgp .pn{display:none}.cgp .ours{border-color:#0e7a6e}"
       ".cgp .cc{border:1px solid var(--border);border-radius:10px;padding:12px 14px;background:var(--surface)}"
       ".cgp .cc h5{margin:10px 0 4px;font-size:13px}.cgp .cc ul{margin:0;padding-left:18px;font-size:12.8px;line-height:1.6}"
       ".cgp table{width:100%;border-collapse:collapse;font-size:12.8px}.cgp td,.cgp th{padding:5px 8px;border-bottom:1px solid var(--border);text-align:left;vertical-align:top}</style>")


def _ul(xs):
    return "<ul>" + "".join(f"<li>{E(x)}</li>" for x in xs) + "</ul>" if xs else "<p style='font-size:12.5px;color:var(--muted)'>데이터 준비 중</p>"


def _cell(c):
    kp = ("<table><tbody>" + "".join(f"<tr><td style='width:38%'>{E(a)}</td><td><b>{E(b)}</b></td></tr>" for a, b in c.get("kpi", [])) + "</tbody></table>") if c.get("kpi") else ""
    return (f"<div class='cc'><b style='font-size:14px'>{E(c['name'])}</b><div style='font-size:12.5px;color:var(--ink-2);margin-top:2px'>“{E(c.get('slogan', ''))}”"
            + (f" · 예산 {E(c['budget'])}" if c.get("budget") else "") + "</div>"
            + "<h5>📊 2026 돌아보기</h5>" + _ul(c.get("review"))
            + "<h5>🎯 2027 핵심 과제</h5>" + _ul(c.get("goals"))
            + ("<h5>📏 KPI·목표</h5>" + kp if kp else "")
            + ("<h5>🗓️ 분기 흐름</h5>" + _ul(c.get("road")) if c.get("road") else "")
            + ("<h5>🔗 연수원(우리)과 맞물리는 지점</h5>" + _ul(c.get("link")) if c.get("link") else "") + "</div>")


def _tabs(gid, items):
    """items = [(id, label, html, extra_cls)] → CSS 라디오 탭"""
    rad = "".join(f"<input type='radio' name='{gid}' id='{gid}-{i}'{' checked' if n == 0 else ''}>" for n, (i, *_r) in enumerate(items))
    lab = "<div class='tl'>" + "".join(f"<label for='{gid}-{i}' class='{cls}'>{E(lb)}</label>" for i, lb, _h, cls in items) + "</div>"
    pns = "".join(f"<div class='pn' id='{gid}-p-{i}'>{h}</div>" for i, _lb, h, _c in items)
    show = "".join(f"#{gid}-{i}:checked~div #{gid}-p-{i}{{display:block}}#{gid}-{i}:checked~.tl label[for={gid}-{i}]{{background:#0f6cbd;color:#fff;border-color:#0f6cbd}}" for i, *_r in items)
    return f"<style>{show}</style>{rad}{lab}<div>{pns}</div>"


def build(sec=None):
    sec = sec or (lambda t, d, b: f"<section class='panel'><p class='panel-title'>{t}</p><p class='panel-desc'>{d}</p>{b}</section>")
    D = load()
    if not D:
        return sec("🏢 2027 CG 셀별 계획", "", "<p>데이터 준비 중</p>")
    dept_tabs = []
    for d in D["depts"]:
        cells = [(c["id"], c["name"].replace(" Cell", "").replace("비바샘", ""), _cell(c), "") for c in d["cells"]]
        dept_tabs.append((d["id"], ("⭐ " if d.get("ours") else "") + d["name"], f"<div class='cgp'>{_tabs('cgc' + d['id'], cells)}</div>", "ours" if d.get("ours") else ""))
    joint = ("<table><thead><tr><th>공동 과제</th><th>함께하는 셀</th><th>연수원 관점 포인트</th></tr></thead><tbody>"
             + "".join(f"<tr><td><b>{E(a)}</b></td><td>{E(b)}</td><td>{E(c)}</td></tr>" for a, b, c in D.get("joint", [])) + "</tbody></table>")
    over = (f"<div class='cc'><p style='font-size:13px;margin:0 0 8px'><b>{E(D['cg'])} 방향</b> — {E(D['vision'])}</p>"
            "<h5>🤝 셀을 가로지르는 공동 과제</h5>" + joint + "<h5>⚠️ 사업총괄이 볼 리스크</h5>" + _ul(D.get("risks")) + "</div>")
    dept_tabs.insert(0, ("all", "🧭 CG 한눈에", over, ""))
    n = sum(len(d["cells"]) for d in D["depts"])
    body = (CSS + f"<p style='font-size:12.5px;color:var(--muted);margin:0 0 4px'>부서 {len(D['depts'])}개 · 셀 {n}개 · 기준 {E(D['as_of'])} · 출처: {E(D['source'])}</p>"
            + f"<div class='cgp'>{_tabs('cgd', dept_tabs)}</div>")
    return sec("🏢 2027 CG 셀별 계획", "사업혁신전략 CG 각 부서·셀의 2026 성과와 2027 과제·KPI·연수원 연계 지점을 탭으로 봅니다. 셀 실적이 바뀌면 채팅으로 알려 주세요.", body)


if __name__ == "__main__":
    print(len(build()))
