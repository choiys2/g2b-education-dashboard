#!/usr/bin/env python3
"""
조간 AI 초벌 자동 1차 검수(규칙 기반, 무료·외부 AI 없음) — 2026-12-05 사용자 결정
Claude 검토가 멈춘 날에도 지면 품질을 지키기 위해 radar.yml 에서 briefing_draft.py 바로 뒤에 실행한다.

  1) 섹션 기사 제목이 수집본(history/edutech_radar.json) 제목과 맞지 않으면 그 기사를 뺀다(지어낸 기사 차단).
  2) 헤드라인이 막연하면(다양한·노력·동향·추진 중 등, 숫자·기관명 없음) 가장 중요한 실제 기사 제목으로 바꾼다.
  3) 공개 지면에 수집 방법·도구 이름이 보이면 그 문장을 지운다(방법론 비노출).
  결과는 draft.auto_check = {ok, fixed[], at} 로 남기고 history/ai_status.json 의 briefing.auto_check 에도 적는다.
  Claude 검토(07:00)가 돌면 그 뒤에 사람 수준 검토를 덧붙인다. 이미 reviewed=true 인 지면은 건드리지 않는다.
  python briefing_autocheck.py [YYYY-MM-DD]
"""
import difflib
import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).parent
KST = timezone(timedelta(hours=9))
VAGUE = re.compile(r"다양한|노력|동향|추진\s?중|살펴보|최근\s?72시간|여러\s|각종|변화와\s|위한\s노력")
ORG = re.compile(r"교육청|교육부|과기정통부|국회|대학|교과서|[0-9]")
LEAK = re.compile(r"수집본|수집\s|레이더|크롤|스크레이|Gemini|EXAONE|Workers AI|Firecrawl|GitHub|Cloudflare|72시간")


def _j(p, d=None):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return d


def _fix_plural(o):
    """무료 AI 가 '들'을 중국어 글자로 쓰는 버릇 정정(2026-12-28: 하루 9곳). 고친 곳 수를 돌려준다."""
    n = 0
    for k, v in (list(o.items()) if isinstance(o, dict) else list(enumerate(o)) if isinstance(o, list) else []):
        if isinstance(v, str):
            n += v.count("们")
            o[k] = v.replace("们", "들")
        else:
            n += _fix_plural(v)
    return n


def check(day):
    p = HERE / "briefings" / f"{day}.json"
    b = _j(p)
    if not b:
        return None
    dr = b.setdefault("draft", {})
    if dr.get("reviewed"):
        return {"ok": True, "fixed": [], "skip": "이미 검토됨"}
    if dr.get("auto_check"):   # 2026-12-15: 하루 한 번만(오후 재수집 때 다시 돌면 수집본이 바뀌어 실제 기사를 잘못 뺌)
        return {"ok": True, "fixed": [], "skip": "오늘 이미 1차 검수함"}
    R = _j(HERE / "history" / "edutech_radar.json", {}) or {}
    same_day = str(R.get("collected_at", ""))[:10] == day      # 같은 날 수집본일 때만 '없는 기사' 판정(지난 지면 오판 방지)
    titles = [str(i.get("title") or "") for i in R.get("items") or []] if same_day else []
    fixed, best = [], None
    for s in b.get("sections") or []:
        keep = []
        for it in s.get("items") or []:
            m = difflib.get_close_matches(str(it.get("title") or ""), titles, 1, 0.55) if titles else [it.get("title")]  # 판정 불가면 유지
            if m:
                keep.append(it)
                if best is None and it.get("priority") and s.get("id") in ("education", "society", "edtech"):
                    best = it
            else:
                fixed.append(f"수집본에 없는 기사 제외: {str(it.get('title'))[:40]}")
        s["items"] = keep
    L = b.get("lead") or {}
    h = re.sub(r"<[^>]+>", "", str(L.get("headline") or ""))
    if best and (VAGUE.search(h) or not ORG.search(h) or len(h) < 14):
        L["headline"] = best["title"]
        L["sub"] = re.sub(r"<[^>]+>", "", str(best.get("body") or ""))[:80]
        fixed.append(f"막연한 헤드라인 교체: {h[:30]}")
    for k in ("lede", "sub"):
        v = str(L.get(k) or "")
        if LEAK.search(v):
            L[k] = " ".join(x for x in re.split(r"(?<=[.!?다])\s+", v) if not LEAK.search(x)).strip()
            fixed.append(f"{k} 방법 노출 문장 삭제")
    n_cjk = _fix_plural(b)
    if n_cjk:
        fixed.append(f"한자 오타 정정(들): {n_cjk}곳")
    dr["auto_check"] = {"ok": not fixed, "fixed": fixed, "at": datetime.now(KST).strftime("%Y-%m-%d %H:%M")}
    p.write_text(json.dumps(b, ensure_ascii=False, indent=1), encoding="utf-8")
    st_p = HERE / "history" / "ai_status.json"
    st = _j(st_p, {}) or {}
    st.setdefault("briefing", {})["auto_check"] = {"day": day, "fixed": len(fixed), "at": dr["auto_check"]["at"]}
    st_p.write_text(json.dumps(st, ensure_ascii=False, indent=1), encoding="utf-8")
    return dr["auto_check"]


if __name__ == "__main__":
    d = sys.argv[1] if len(sys.argv) > 1 else datetime.now(KST).date().isoformat()
    r = check(d)
    print("자동 1차 검수:", "지면 없음" if r is None else (r.get("skip") or f"수정 {len(r['fixed'])}곳"), *(r or {}).get("fixed", []), sep="\n  ")
