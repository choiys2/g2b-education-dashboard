#!/usr/bin/env python3
"""'0. 전체흐름' 탭(일반 화면): 이번 주 새 흐름 → 읽는 법 → 열어볼 화면.

해석 글은 비공개 strategy_room/weekly_flow.json 의 cp 에서만 읽는다(공개 저장소에 두지 않는다). 매주 월요일 갱신.
오늘 줄(마감 전 공고)만 공개 history 로 매일 새로 계산한다. AI 호출 없음.
"""
import json
import os
import re
from datetime import date, datetime, timedelta, timezone
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
H = HERE / "history"
ROLES = (("plan", "콘텐츠 기획"), ("ops", "운영"), ("sales", "영업"), ("lead", "셀 리더"))
STALE = 8  # 월요일 갱신이 빠지면 화면에 표시


def _lines(name):
    try:
        return [json.loads(x) for x in (H / name).read_text(encoding="utf-8").splitlines() if x.strip()]
    except (OSError, ValueError):
        return []


def kst_today():
    return datetime.now(timezone(timedelta(hours=9))).date()


def load():
    """비공개 주간 해석. 없거나 깨졌으면 빈 값."""
    for d in (os.environ.get("PRIVATE_DATA_DIR", "").strip(), HERE / "_private", HERE / "private.local"):
        if d and Path(d).is_dir():
            try:
                return json.loads((Path(d) / "strategy_room" / "weekly_flow.json").read_text(encoding="utf-8"))
            except (OSError, ValueError):
                return {}
    return {}


def rich(t):
    """이스케이프한 뒤 **굵게** 만 되살린다."""
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", escape(str(t or "")))


def chain(items):
    return '<p class="f0-ch">' + "<i aria-hidden='true'>→</i>".join(f"<span>{escape(str(x))}</span>" for x in items or []) + "</p>" if items else ""


def stale(as_of, today):
    try:
        return (today - date.fromisoformat(str(as_of))).days > STALE
    except ValueError:
        return True


def open_bids(today):
    """마감 전 교원연수 공고(공개 자료). 재공고로 두 번 든 것은 하나로."""
    out = {}
    for b in _lines("training_bids.jsonl"):
        t = b.get("t", "")
        if str(b.get("c") or "")[:10] >= today.isoformat() and re.search("교원|교사|교직|연수원", t) and "현장체험" not in t:
            out[re.sub(r"\W|긴급|재공고", "", t)] = b
    return sorted(out.values(), key=lambda b: b["c"])


def build(today=None):
    today = today or kst_today()
    W = load()
    C = W.get("cp") or {}
    bids = open_bids(today)
    live = ("<p class='f0-live'><b>오늘</b> " + (f"마감 전 교원연수 공고 {len(bids)}건 · " + " · ".join(
        f"{escape(b['c'][5:10].replace('-', '/'))} {escape(b.get('r', ''))} {escape(b['t'][:30])}{'…' if len(b['t']) > 30 else ''}" for b in bids[:3])
        if bids else "마감 전 교원연수 공고가 없습니다") + "</p>")
    if not C.get("title"):
        return f'<div class="f0"><h2>이번 주 전체 흐름</h2>{live}<p>데이터 준비 중</p></div>'

    def go(tab, label):
        return f'<button type="button" class="f0-go" data-go="{escape(str(tab))}">{escape(str(label))} →</button>'

    warn = '<p class="f0-warn">지난주 해석입니다 · 갱신 필요</p>' if stale(W.get("as_of"), today) else ""
    chips = '<button type="button" data-role="" aria-pressed="true">전체</button>' + "".join(
        f'<button type="button" data-role="{k}" aria-pressed="false">{n}</button>' for k, n in ROLES)
    stories = "".join(
        f'<article class="f0-card" data-roles="{escape(" ".join(s.get("roles") or []))}"><h4>{rich(s.get("h"))}</h4>{chain(s.get("chain"))}'
        f'<p><b class="f0-k">새로 나온 것</b> {rich(s.get("new"))}</p><p><b class="f0-k">읽는 법</b> {rich(s.get("read"))}</p>'
        f'{go(s.get("tab"), s.get("go") or "자세히 보기")}<small>근거: {escape(str(s.get("ev") or ""))}</small></article>' for s in C.get("stories") or [])
    pages = "".join(f'<li><b>{escape(p.get("name", ""))}</b><span>{rich(p.get("new"))}</span><span class="f0-rd">{rich(p.get("read"))}</span>{go(p.get("tab"), "열기")}</li>'
                    for p in C.get("pages") or [])
    todo = "".join(f'<div class="f0-card" data-roles="{k}"><b class="f0-k">{n}</b><p>{rich((C.get("roles") or {}).get(k))}</p></div>'
                   for k, n in ROLES if (C.get("roles") or {}).get(k))
    return (f'<div class="f0"><p class="f0-k">이번 주 읽을 흐름 · 기준 {escape(str(W.get("as_of")))}</p>{warn}<h2>{rich(C["title"])}</h2><p class="f0-lead">{rich(C.get("lead"))}</p>'
            f'{live}<div class="f0-roles" role="group" aria-label="내 역할">{chips}</div>'
            f'<h3>이번 주 새 흐름 <small>AI 분석 · 원문 확인 후 사용</small></h3><div class="f0-grid">{stories}</div>'
            f'<h3>페이지마다 이것만 보세요</h3><ul class="f0-pages">{pages}</ul>'
            f'<h3>내 일로 바꾸면</h3><div class="f0-grid f0-mine">{todo}</div>'
            f'<p class="f0-foot">매주 월요일 갱신 · 해석은 결론이 아니라 확인할 거리입니다. {escape(str(C.get("note") or ""))}</p></div>')


if __name__ == "__main__":
    print(build()[:300])
