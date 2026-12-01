#!/usr/bin/env python3
"""
관리 탭 '27 전략실' 맨 위 '그라운드 지표' 카드 (관리 비밀번호 암호문 안에만 실린다)
  - 원본: 비공개 저장소 strategy_room/ground_kpi.json (내부 자료 — 공개 저장소에 수치를 두지 않는다)
  - 외부 공개 지표(교사 메이커 플랫폼)는 teacher_makers_view 와 나란히 비교
"""
import json
from html import escape as h

NOTE = "font-size:12.5px;color:var(--muted);line-height:1.6;"
LAB = [("teachers", "가입 교사"), ("students", "가입 학생"), ("classes", "학급"), ("apps", "교사앱스 등록"), ("commits", "누적 커밋")]


def _load():
    import strategy_room as sr
    d = sr._private()
    if not d:
        return None
    p = d / "strategy_room" / "ground_kpi.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def build(sec):
    G = _load()
    if not G or not G.get("rows"):
        return ""
    rows = sorted(G["rows"], key=lambda r: r["d"])
    cur, prev = rows[-1], (rows[-2] if len(rows) > 1 else None)
    tiles = []
    for k, lab in LAB:
        v = cur.get(k)
        if v is None:
            tiles.append(f"<div class='g-t'><div style='{NOTE}'>{lab}</div><b>미확인</b></div>")
            continue
        dl = ""
        if prev and isinstance(prev.get(k), int):
            dl = f"<span style='font-size:12px;color:#10b981;'> {v - prev[k]:+,}</span>"
        tiles.append(f"<div class='g-t'><div style='{NOTE}'>{lab}</div><b style='font-size:18px;'>{v:,}</b>{dl}</div>")
    mk = ""
    try:
        S = (__import__("teacher_makers_view").load() or {}).get("sites") or {}
        mk = " · ".join(f"{h(s['name'])} {('교사 ' + format(s['m']['teachers'], ',')) if s.get('m', {}).get('teachers') else ''}{(' 앱 ' + format(s['m']['apps'], ',')) if s.get('m', {}).get('apps') else ''}"
                        for s in S.values() if s.get("m"))
    except Exception:  # noqa: BLE001
        pass
    msg = "".join(f"<li>{h(x)}</li>" for x in G.get("messages", [])[:4])
    lk = "".join(f"<li>{h(x)}</li>" for x in G.get("links_to_training", [])[:4])
    body = ("<style>.g-t{border:1px solid var(--line);border-radius:10px;padding:8px 10px;min-width:0}</style>"
            f"<p style='{NOTE}'>기준 {h(cur['d'])} · 출처 {h(G.get('source', ''))} · 새 자료를 받으면 갱신</p>"
            "<div style='display:grid;grid-template-columns:repeat(auto-fit,minmax(min(130px,100%),1fr));gap:8px;'>" + "".join(tiles) + "</div>"
            + (f"<p style='{NOTE}margin-top:8px;'>비교 — 교사 메이커 플랫폼: {mk}</p>" if mk else "")
            + "<div style='display:grid;grid-template-columns:repeat(auto-fit,minmax(min(300px,100%),1fr));gap:12px;margin-top:8px;font-size:13px;line-height:1.65;'>"
            f"<div><b>핵심 메시지</b><ul style='margin:4px 0;padding-left:18px;'>{msg}</ul></div>"
            f"<div><b>연수원 연결</b><ul style='margin:4px 0;padding-left:18px;'>{lk}</ul></div></div>"
            + (f"<p style='{NOTE}'>요청할 것: {h(G['ask'])}</p>" if G.get("ask") else ""))
    return sec("🌱 그라운드 지표 (비바샘 LAB)", "교사 요구를 바로 반영하는 자사 플랫폼 — 교사 메이커 생태계와 연수 상품의 연결점", body)
