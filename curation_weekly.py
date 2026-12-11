#!/usr/bin/env python3
"""
주 1회 큐레이션 갱신(사용자 지시 2026-12-11 "샘메이드 제품 추천 정보 주 1회 갱신").
- static_data/sammade.json(샘메이드 추천)·static_data/samall_trend.json(샘몰 트렌드)에 '이번 주 새 신호' 블록을 다시 채운다.
- 공개 뉴스 RSS(키 없음) 검색 → 최근 7일 기사 상위 8건, 무료 AI(공개 자료만, 파일당 1회) → 신규 후보 최대 3건('AI 초안').
- 후보의 근거 링크는 이번 주 수집 기사에서만 허용(지어낸 링크 차단). 기존 큐레이션 목록은 건드리지 않는다(curated_as_of 유지).
- 토큰 절약: Claude 는 쓰지 않는다. 무료 AI 실패 시 기사 신호만 갱신한다.
"""
import json
import os
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
KST = timezone(timedelta(hours=9))
AI_MAX = int(os.environ.get("CURATION_AI_MAX", "2"))
JOBS = [
    ("static_data/sammade.json", ["바이브 코딩", "에듀테크", "AI 디지털교과서", "교사 AI", "수업 도구", "학습지원 소프트웨어"],
     r"교사|학교|수업|교실|교육|학생|에듀",
     "교사가 수업·업무에 쓰거나 바이브 코딩으로 직접 만드는 도구, 이를 '샘메이드' 상품(키트·연수 묶음)으로 바꾸는 아이디어"),
    ("static_data/samall_trend.json", ["셀프 선물", "스몰 럭셔리", "연말 선물", "교사 선물", "직장인 선물", "소비 트렌드"],
     r"선물|럭셔리|굿즈|소비|트렌드|구매|인기|판매|기획전",
     "교사 본인이 사는 5만~10만 원대 생활·업무 용품(셀프 선물). 학부모가 교사에게 주는 선물은 제외(청탁금지법)"),
]


def signals(qs, today, keep=None):
    from teacher_pulse import gnews
    seen, out = set(), []
    for q in qs:
        for r in gnews(q) or []:
            u, t = r.get("u") or "", (r.get("t") or "").strip()
            k = re.sub(r"\W", "", t)[:24]
            if not (u.startswith("https://") and t) or k in seen or (keep and not re.search(keep, t)) or re.search(r"여행|관광|무릉도원|부고|사망", t) or (r.get("d") or "") < (today - timedelta(days=8)).isoformat():
                continue
            seen.add(k)
            out.append({"q": q, "t": t[:90], "u": u, "d": r.get("d")})
    out.sort(key=lambda x: x["d"] or "", reverse=True)
    return out[:8]


def picks(sig, topic, used):
    if not sig or used[0] >= AI_MAX:
        return []
    used[0] += 1
    try:
        import gemini_client as g
        lst = "\n".join(f"{i}. {s['t']} ({s['d']})" for i, s in enumerate(sig))
        r = g.generate_json(
            f"주제: {topic}\n아래는 이번 주 공개 기사 제목이다(번호. 제목).\n{lst}\n\n"
            "이 기사들에서 확인되는 흐름만 근거로, 교원 대상 상품·기획 후보를 최대 3개 JSON 배열로 답하라. "
            '각 항목: {"n":"상품·기획명(20자 이내)","why":"교사에게 필요한 이유 1문장","src":근거 기사 번호}. 근거가 없으면 [] 로 답하라.',
            public=True)
    except Exception as e:  # noqa: BLE001
        print(f"[알림] 무료 AI 후보 생략: {type(e).__name__}")
        return []
    out = []
    for x in r if isinstance(r, list) else []:
        try:
            s = sig[int(x.get("src"))]
        except (TypeError, ValueError, IndexError, AttributeError):
            continue
        n, why = str(x.get("n") or "").strip()[:30], str(x.get("why") or "").strip()[:90]
        if n and why:
            out.append({"n": n, "why": why, "t": s["t"], "u": s["u"], "ev": "AI 초안"})
    return out[:3]


def main():
    today = datetime.now(KST).date()
    used = [0]
    for path, qs, keep, topic in JOBS:
        p = HERE / path
        d = json.loads(p.read_text(encoding="utf-8"))
        sig = signals(qs, today, keep)
        if not sig:
            print(f"[알림] {path}: 이번 주 기사 신호 0건 — 기존 유지")
            continue
        d.setdefault("curated_as_of", d.get("as_of"))
        d["weekly"] = {"date": today.isoformat(), "signals": sig, "picks": picks(sig, topic, used)}
        d["as_of"] = today.isoformat()
        p.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(f"{path}: 신호 {len(sig)}건 · 후보 {len(d['weekly']['picks'])}건")


if __name__ == "__main__":
    main()
