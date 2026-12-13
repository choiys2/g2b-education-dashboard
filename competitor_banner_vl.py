"""경쟁사 공개 이벤트 화면 배너 판독(주 1회, 2026-12-13 승인).

공개 이벤트 목록 화면을 캡처(JPEG 압축)해 이미지 읽기 AI 로 '제목·혜택·기간·대상'만 뽑는다.
- 공개 홍보 화면만, 로그인·개인정보 없음. 실행당 이미지 AI 호출 상한 NV_VL_MAX_CALLS(기본 5).
- 6일 안에 돌린 기록이 있으면 건너뛴다(FORCE=1 이면 강제).
결과: history/competitor_banner_vl.json (최근 12주 보관)
"""
import base64
import json
import os
import re
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import gemini_client as g

OUT = Path("history/competitor_banner_vl.json")
KST = timezone(timedelta(hours=9))
PAGES = [
    ("티처빌", "https://www.teacherville.co.kr/cs/eventpromotion/eventList.edu"),
    ("아이스크림", "https://teacher.i-scream.co.kr/event/all/list.do"),
]
PROMPT = ("이 그림은 교원 원격연수원의 공개 이벤트 목록 화면이다. 화면에 보이는 이벤트·프로모션 배너마다 "
          "제목(title), 혜택(benefit: 할인·무료·포인트·경품 등, 없으면 빈 문자열), 기간(period: 보이는 그대로), "
          "대상(target: 예 '전체 교사','신규 회원', 없으면 빈칸)을 뽑아 "
          "배너 하나당 한 줄로 '제목 | 혜택 | 기간 | 대상' 형식으로만 답하라(설명·번호·머리말 없이). "
          "화면에 없는 내용은 지어내지 말고, 최대 12줄.")


def parse(text):
    """'제목 | 혜택 | 기간 | 대상' 줄 → 항목. 2026-12-14: JSON 답이 자주 깨져 줄 형식으로 바꿈."""
    items = []
    for ln in (text or "").splitlines():
        ln = re.sub(r"^\s*(?:[-*•]|\d{1,2}[.)])\s*", "", ln).strip()
        if "|" not in ln or ln.startswith(("제목", "title")):
            continue
        parts = [x.strip() for x in ln.split("|")] + ["", "", ""]
        if parts[0]:
            items.append(dict(zip(("title", "benefit", "period", "target"), (x[:120] for x in parts[:4]))))
    return items[:12]


def _load():
    try:
        return json.loads(OUT.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return {}


def shot(url):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 1280, "height": 1800}, user_agent="Mozilla/5.0 vs-insight-dashboard/1.0")
        pg.goto(url, wait_until="networkidle", timeout=45000)
        pg.wait_for_timeout(1500)
        data = pg.screenshot(type="jpeg", quality=60, full_page=False)
        b.close()
    return base64.b64encode(data).decode()


def main():
    d = _load()
    today = datetime.now(KST).date()
    last = d.get("date")
    any_ok = any(v.get("ok") for v in (d.get("brands") or {}).values())
    if last and any_ok and os.environ.get("FORCE") != "1" and (today - date.fromisoformat(last)).days < 6:
        print(f"[배너판독] 최근 실행 {last} — 이번 주는 건너뜀")
        return 0
    if not os.environ.get("NVIDIA_API_KEY"):
        print("[배너판독] 이미지 AI 키 미설정 — 건너뜀")
        return 0
    week = {"date": today.isoformat(), "brands": {}}
    for brand, url in PAGES:
        try:
            img = shot(url)
        except Exception as e:  # noqa: BLE001
            print(f"[배너판독] {brand} 캡처 실패: {type(e).__name__}")
            continue
        res = g.nvidia_vl(PROMPT, [img], as_text=True)
        items = parse(res)
        week["brands"][brand] = {"url": url, "items": items, "ok": bool(items)}
        print(f"[배너판독] {brand}: {len(items)}건 ({'성공' if items else '실패'})")
    prev = {b: {i["title"] for i in v.get("items", [])} for b, v in (d.get("brands") or {}).items()}
    for b, v in week["brands"].items():
        for i in v["items"]:
            i["new"] = bool(prev) and i["title"] not in prev.get(b, set())
    hist = ([{"date": d["date"], "brands": d.get("brands", {})}] if d.get("date") and any_ok else []) + (d.get("hist") or [])
    out = {**week, "hist": hist[:11]}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
