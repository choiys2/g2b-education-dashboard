#!/usr/bin/env python3
"""주간 전체흐름 분석에 쓸 근거를 짧게 추린다(규칙 기반, AI 호출 없음).

python3 flow_prep.py  → 지난 7일 소식(중복 제거), 지난주 대비, 연수 공고·재공고, 작년 이맘때 공고, 경쟁사 행사, 과정 수.
같은 기사 중복과 지역 표기 오류를 여기서 걸러, 분석하는 쪽이 원자료 전체를 읽지 않게 한다.
"""
import collections
import json
import re
from datetime import date, timedelta

from flow_view import H, _lines, kst_today

THEMES = {"평가": r"서·?논술|바칼로레아|평가시스템|평가지원|학생평가|수행평가", "AI·디지털": r"AI|인공지능|디지털|에듀테크", "경력단계": r"신규교사|저경력|중경력|임용 ?전|은퇴|퇴직|생애단계",
          "교권·민원": r"교권|민원", "학부모": "학부모", "기초학력·맞춤": r"기초학력|맞춤통합|문해", "독서·토론": r"독서|토론", "다문화": r"다문화|이주배경",
          "마음건강": r"마음|정서|상담", "고교학점제·진로": r"학점제|진로|진학"}
SIDO = "서울|부산|대구|인천|대전|울산|세종|경기|강원|충북|충남|전북|전남광주|전남|광주|경북|경남|제주"
KEY = lambda t: re.sub(r"\W|네이버|블로그|다음", "", re.split(r" : | - ", t)[0])[:28]


def news(a, b):
    out = {}
    for x in _lines("edu_office_signals.jsonl"):
        if a.isoformat() <= str(x.get("d", "")) < b.isoformat():
            m = re.match(rf"({SIDO})\S{{0,6}}교육청", x["t"])
            out.setdefault(KEY(x["t"]), dict(x, s=m[1] if m else x.get("s", "")))
    return list(out.values())


def main():
    t = kst_today()
    now, prev = news(t - timedelta(7), t + timedelta(1)), news(t - timedelta(14), t - timedelta(7))
    print(f"# 기준 {t} · 소식 {len(now)}건(지난주 {len(prev)}건, 중복 제거)")
    for k, r in THEMES.items():
        a = [x for x in now if re.search(r, x["t"])]
        print(f"\n## {k} {len(a)}건(지난주 {sum(bool(re.search(r, x['t'])) for x in prev)}) · 지역 {len({x['s'] for x in a})}")
        for x in a[:7]:
            print(f"- {x['d'][5:]} {x['s']} {x['t'][:72]}")
    bids = [b for b in _lines("training_bids.jsonl") if re.search("교원|교사|교직|연수원|직무연수", b.get("t", "")) and "현장체험" not in b["t"]]
    seen = collections.Counter(re.sub(r"\W|긴급|재공고", "", b["t"]) for b in bids if b["d"] >= (t - timedelta(60)).isoformat())
    show = lambda b: f"- {b['d']} {b.get('r', '')} {b['t'][:56]} · {(b.get('a') or 0) / 1e8:.2f}억 · 마감 {b.get('c') or '-'}"
    print("\n## 최근 30일 연수 공고 (★ = 60일 안에 같은 이름이 2번 이상 = 재공고)")
    for b in [b for b in bids if b["d"] >= (t - timedelta(30)).isoformat()][-20:]:
        print(show(b) + (" ★" if seen[re.sub(r"\W|긴급|재공고", "", b["t"])] > 1 else ""))
    print("\n## 작년 이맘때(앞으로 60일)와 같은 때 나온 공고 5천만 원 이상")
    lo, hi = t - timedelta(365), t - timedelta(305)
    for b in sorted((b for b in bids if lo.isoformat() <= b["d"] <= hi.isoformat() and (b.get("a") or 0) >= 5e7), key=lambda b: -b["a"])[:12]:
        print(show(b))
    print("\n## 새 경쟁사 행사 14일")
    for e in _lines("competitor_events.jsonl"):
        if e.get("first_seen", "") >= (t - timedelta(14)).isoformat() and not e.get("seed"):
            print(f"- {e['first_seen']} {e['company']} {e['title'][:50]} · {e.get('period', '')}")
    try:
        cat = json.loads((H / "competitor_course_catalog.json").read_text(encoding="utf-8"))
        print(f"\n## 과정 수(제목 기준, {cat.get('captured_date')})")
        for n, v in cat["companies"].items():
            T = [c.get("title", "") for c in v.get("courses") or []]
            print(f"- {n} {len(T)}: " + ", ".join(f"{k} {sum(bool(re.search(r, x)) for x in T)}" for k, r in {**THEMES, "평가": r"평가|논술|루브릭"}.items()))
    except (OSError, ValueError, KeyError):
        print("\n과정 목록 없음")


if __name__ == "__main__":
    main()
