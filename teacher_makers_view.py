#!/usr/bin/env python3
"""
관리 탭 '📡 커뮤니티 동향' 아래 '교사 메이커 플랫폼' 칸 (관리 비밀번호 암호문 안에만 실린다)
  - history/teacher_makers.json (teacher_makers.py 주 1회) : 도름스·티픽스·틸더스 규모·인기 앱·연수 신호
  - candidates() : 결정 보드 '결정 후보'에 넣을 '교사 메이커 → 연수 상품' 후보 (strategy_room 에서 호출)
"""
import json
from collections import Counter
from html import escape as h
from pathlib import Path

HERE = Path(__file__).parent
SRC = HERE / "history" / "teacher_makers.json"
LAB = {"teachers": "가입 교사", "visitors24": "24시간 방문", "apps": "앱·자료", "members": "회원(틸더스)", "devs": "개발자",
       "curators": "큐레이터", "trainings": "강의·연수", "sites": "큐레이션 사이트", "tools": "교실 도구"}
NOTE = "font-size:12.5px;color:var(--muted);line-height:1.6;"


def load():
    try:
        return json.loads(SRC.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return None


def _prev(series, key, before):
    for r in reversed(series):
        if r["d"] < before and r.get(key) is not None:
            return r
    return None


def _cell(k, mk, v, series, gen):
    p = _prev(series, f"{k}_{mk}", gen)
    if p is None or not p.get(f"{k}_{mk}"):
        return f"<b>{v:,}</b>"
    pv = p[f"{k}_{mk}"]
    d = v - pv
    pct = d / pv * 100
    col = "#10b981" if d > 0 else "#dc2626" if d < 0 else "var(--muted)"
    return f"<b>{v:,}</b> <span style='color:{col};font-size:12px;'>{d:+,} ({pct:+.0f}%)</span><div style='{NOTE}'>{h(p['d'][5:].replace('-', '/'))} 대비</div>"


def build(sec=None):
    D = load()
    sec = sec or (lambda t, d, b: f"<section class='panel'><p class='panel-title'>{t}</p><p class='panel-desc'>{d}</p>{b}</section>")
    if not D:
        return sec("교사 메이커 플랫폼", "도름스·티픽스·틸더스 규모와 연수 신호", f"<p style='{NOTE}'>데이터 준비 중</p>")
    S, series, gen = D.get("sites") or {}, D.get("series") or [], D.get("generated", "")
    cards = []
    for k, s in S.items():
        m = s.get("m") or {}
        rows = "".join(f"<tr><td>{h(LAB.get(mk, mk))}</td><td class='num'>{_cell(k, mk, v, series, gen)}</td></tr>" for mk, v in m.items() if isinstance(v, int))
        hot = s.get("hot") or []
        hot_t = ", ".join(h(x["t"] + (f"({x['c']})" if x.get("c") else "")) if isinstance(x, dict) else h(x) for x in hot[:6])
        sig = "".join(f"<li>{h(x)}</li>" for x in (s.get("signals") or [])[:4])
        warn = (f"<div style='margin-top:6px;padding:6px 8px;border-radius:8px;background:color-mix(in srgb,#ef4444 10%,transparent);font-size:12.5px;'>⚠️ 연수 신호에 경쟁·기관 연계: <b>{h(', '.join(s['comp']))}</b></div>"
                if s.get("comp") else "")
        state = "" if s.get("ok") else " <span style='color:#dc2626;font-size:12px;'>(이번 주 수집 실패 · 지난 값)</span>"
        cards.append(f"<div style='border:1px solid var(--line);border-radius:12px;padding:12px 14px;min-width:0;'>"
                     f"<p style='margin:0 0 6px;font-weight:700;'>{h(s.get('name', k))} <span style='{NOTE}'>{h(s.get('kind', ''))}</span>{state}</p>"
                     f"<table class='tbl' style='width:100%;'><tbody>{rows}</tbody></table>"
                     + (f"<p style='margin:8px 0 2px;font-size:12.5px;font-weight:700;'>인기 앱·메이커</p><p style='{NOTE}'>{hot_t}</p>" if hot_t else "")
                     + (f"<p style='margin:8px 0 2px;font-size:12.5px;font-weight:700;'>연수·강사 신호</p><ul style='margin:0;padding-left:18px;font-size:12.5px;line-height:1.6;'>{sig}</ul>" if sig else "")
                     + warn + "</div>")
    grid = "<div style='display:grid;grid-template-columns:repeat(auto-fit,minmax(min(280px,100%),1fr));gap:12px;'>" + "".join(cards) + "</div>"
    cands = candidates(D)
    ctab = ("<p style='margin:14px 0 6px;font-weight:700;'>교사 메이커 → 연수 상품 후보</p><ol style='margin:0;padding-left:20px;font-size:13px;line-height:1.7;'>"
            + "".join(f"<li><b>{h(a)}</b><div style='{NOTE}'>{h(b)}</div></li>" for a, b, *_ in cands) + "</ol>") if cands else ""
    body = (f"<p style='{NOTE}'>기준 {h(gen)} · 매주 갱신 · 공개 첫 화면 기준(로그인 화면 제외). 증감은 직전 기록 대비. "
            "교사가 만든 앱·강좌가 늘수록 '교사 = 경쟁자이자 강사 후보'입니다. 후보는 결정 보드 '결정 후보'에도 올라갑니다.</p>" + grid + ctab)
    return sec("🧩 교사 메이커 플랫폼 (도름스·티픽스·틸더스)", "교사가 직접 만들고 유통하는 앱·강좌의 규모와 연수 신호", body)


def candidates(D=None):
    """(결정안, 근거, 담당, 기한일수, KPI)"""
    D = D or load()
    if not D:
        return []
    S, out = D.get("sites") or {}, []
    comp_sites = [s for s in S.values() if s.get("comp")]
    for s in comp_sites[:1]:
        out.append((f"교사 메이커 연계 원격연수 대응안({s.get('name')})",
                    f"{s.get('name')} 연수 신호에 {', '.join(s['comp'])} 연계: " + (s.get("signals") or [""])[0][:70], "1셀", 14, "메이커 강사 3명 접촉"))
    cats = Counter(x["c"] for s in S.values() for x in (s.get("hot") or []) if isinstance(x, dict) and x.get("c"))
    top = [c for c, _ in cats.most_common(2)]
    if top:
        out.append((f"'{' · '.join(top)}' 교사 제작 앱 활용 연수 기획",
                    f"교사 메이커 플랫폼 인기 앱 분류 상위({', '.join(f'{c} {n}' for c, n in cats.most_common(3))})", "1셀", 30, "기획안 1건"))
    if any(any("바이브" in x or "코딩" in x for x in (s.get("signals") or [])) for s in S.values()):
        out.append(("'교사 AI 앱 만들기(바이브코딩)' 연수 개설 여부", "교사 커뮤니티 바이브코딩 강좌 모집·마감 신호", "1셀", 30, "개설 결정"))
    return out[:3]


if __name__ == "__main__":
    print(build()[:400])
    print(candidates())
