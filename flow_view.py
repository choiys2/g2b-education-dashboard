#!/usr/bin/env python3
"""'0. 전체흐름' 탭(일반 화면): 공개 자료만으로 소식 → 발주 → 지역 → 우리 과정을 한 장에 잇는다. 규칙 기반·AI 호출 없음."""
import collections
import json
import re
from datetime import date, datetime, timedelta, timezone
from html import escape
from pathlib import Path

H = Path(__file__).parent / "history"
TP = {"ai": "AI·디지털", "safety": "안전", "eval": "평가", "care": "돌봄", "mind": "마음건강", "basic": "기초학력", "teacher": "교원", "career": "진로",
      "parent": "학부모", "multi": "다문화", "special": "특수", "curri": "교육과정", "lesson": "수업", "math": "수학"}
KW = {"AI": "AI|인공지능|챗GPT|클로드", "평가": "평가|서술|논술", "마음·상담": "마음|상담|정서|번아웃", "학부모·민원": "학부모|민원|교권", "다문화": "다문화|이주", "기초학력": "기초학력|문해"}


def _lines(name):
    try:
        return [json.loads(x) for x in (H / name).read_text(encoding="utf-8").splitlines() if x.strip()]
    except (OSError, ValueError):
        return []


def _table(head, rows):
    if not rows:
        return '<p class="f0-none">데이터 준비 중</p>'
    return ("<table><thead><tr>" + "".join(f"<th>{escape(str(h))}</th>" for h in head) + "</tr></thead><tbody>"
            + "".join("<tr>" + "".join(f"<td>{escape(str(c))}</td>" for c in r) + "</tr>" for r in rows) + "</tbody></table>")


def _card(key, roles, title, num, unit, body, tab, label):
    return (f'<section class="f0-card" data-roles="{roles}" data-k="{key}"><h3>{title}</h3><p class="f0-num">{num}<small>{unit}</small></p>{body}'
            f'<button type="button" class="f0-go" data-go="{tab}">→ {label}에서 자세히</button></section>')


def build(today=None):
    today = today or datetime.now(timezone(timedelta(hours=9))).date()
    sig = _lines("edu_office_signals.jsonl")
    recent = [s for s in sig if (today - timedelta(days=7)).isoformat() <= str(s.get("d", "")) <= today.isoformat()]
    topics = collections.Counter(t for s in recent for t in s.get("tp") or [] if t in TP).most_common(3)
    regions = collections.Counter(s["s"] for s in recent if s.get("s")).most_common(3)

    bids = [b for b in _lines("training_bids.jsonl") if str(b.get("c") or "") >= today.isoformat()
            and re.search("교원|교사|교직|연수원", b.get("t", "")) and "현장체험" not in b.get("t", "")]
    bids.sort(key=lambda b: b["c"])
    plans = [p for p in _lines("order_plans.jsonl") if re.search("(교원|교사|교직원).*연수|직무연수", p.get("t", ""))]

    try:
        cat = json.loads((H / "competitor_course_catalog.json").read_text(encoding="utf-8"))["companies"]
    except (OSError, ValueError, KeyError):
        cat = {}
    ours = next((n for n in cat if "비바샘" in n), None)
    total = {n: len(cat[n].get("courses") or []) for n in cat}
    cnt = {n: {k: sum(bool(re.search(r, c.get("title", ""))) for c in cat[n].get("courses") or []) for k, r in KW.items()} for n in cat}
    share = [(n, f"{cnt[n]['AI'] * 100 / total[n]:.0f}%") for n in cat if total[n]]
    low = sorted(cnt.get(ours, {}).items(), key=lambda x: x[1])[:2]

    def trim(t):
        return t if len(t) <= 22 else t[:21] + "…"

    cards = [
        _card("out", "plan lead", "① 밖에서 바뀐 것", len(recent), "건 · 교육청 소식 7일", _table(["주제", "건"], [(TP[k], v) for k, v in topics]), "trend2027", "시장·정책"),
        _card("bid", "sales lead", "② 발주", len(bids), "건 · 마감 전 교원연수 공고",
              _table(["마감", "시도", "공고"], [(b["c"][5:], b.get("r", ""), trim(b["t"])) for b in bids[:3]]) + f'<p>교원연수 발주계획 {len(plans)}건</p>', "g2bfull", "조달·발주"),
        _card("reg", "sales ops", "③ 먼저 볼 지역", len(regions), "곳 · 소식이 많은 곳",
              _table(["시도", "소식", "발주계획"], [(s, n, sum(p.get("r") == s for p in plans)) for s, n in regions]), "pipeline", "영업"),
        _card("course", "plan lead ops", "④ 우리 과정", total.get(ours, 0), "개 · 공개 과정",
              _table(["연수원", "AI 과정 비중"], share) + (f'<p>적은 주제: {escape(" , ".join(f"{k} {v}개" for k, v in low))}</p>' if low else ""), "competitor", "경쟁·성과"),
    ]
    todo = []
    if bids:
        todo.append(f"{bids[0]['c'][5:].replace('-', '/')} 마감 공고 참가 여부")
    if low:
        todo.append(f"{' / '.join(k for k, _ in low)} 과정 검토")
    if regions:
        best = max(regions, key=lambda x: sum(p.get("r") == x[0] for p in plans))[0]
        todo.append(f"{best} 접촉 시점")
    as_of = max((str(s.get("d", "")) for s in sig if str(s.get("d", "")) <= today.isoformat()), default=today.isoformat())
    chips = "".join(f'<button type="button" data-role="{v}" aria-pressed="{"true" if not v else "false"}">{t}</button>'
                    for v, t in (("", "전체"), ("plan", "콘텐츠 기획"), ("ops", "운영"), ("sales", "영업"), ("lead", "셀 리더")))
    return (f'<div class="f0"><h2>이번 주 전체 흐름 <small>기준 {escape(as_of)}</small></h2><div class="f0-roles" role="group" aria-label="내 역할">{chips}</div>'
            f'<div class="f0-grid">{"".join(cards)}</div>'
            + (f'<div class="f0-todo"><b>이번 주 확인할 일</b>' + "".join(f"<label><input type=\"checkbox\"> {escape(t)}</label>" for t in todo) + "</div>" if todo else "")
            + "</div>")


if __name__ == "__main__":
    print(build(date.today())[:200])
