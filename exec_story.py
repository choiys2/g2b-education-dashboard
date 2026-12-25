#!/usr/bin/env python3
"""
경영 종합 '지표 스토리라인' 해석 - 시장·경쟁·기회는 무료 AI 가 공개 자료로, 자사는 화면의 규칙 문장으로.

- 입력: live/_exec_inputs.json (combine_dashboard.py 가 exec_summary.build 결과를 저장). 이 중 PUBLIC(공개 입찰·계약·학교 통계)만 AI 로 보낸다 — 배너·운영 사업·소통·목표는 보내지 않는다(사용자 결정 2026-12-25).
- 출력: live/exec_story.json, 실패하면 history/exec_story_last.json(마지막 성공본)을 날짜와 함께 쓴다.
- 하루 1회 호출(무료 한도 영향 작음).
"""
import json
import sys
from datetime import date
from pathlib import Path

import gemini_client as gc

HERE = Path(__file__).parent
LAST = HERE / "history" / "exec_story_last.json"

PUBLIC = ("market", "contracts", "b2s", "leading_n", "new_courses_7d")
PROMPT = """너는 교원연수 시장 분석가다. 아래 JSON은 오늘 기준 공개 자료로 만든 교원연수 시장·경쟁 지표다(own 은 비바샘원격교육연수원의 공개 계약). 데이터에 있는 수치만 인용하고, 없는 수치는 만들지 마라.
시장(market)·경쟁(competition)·기회(opportunity) 3단계로 '이 숫자가 말하는 것'을 한국어로 써라. 반드시 아래 JSON 형식:
{"market": {"say": "해석 2문장(수치 인용)", "so": "그래서 해야 할 일 1문장"},
 "competition": {"say": "...", "so": "..."}, "opportunity": {"say": "...", "so": "..."},
 "bottom_line": "경영진에게 한 줄 결론(50자 이내)"}
데이터:
"""


def main():
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "live/exec_story.json")
    try:
        data = json.loads((HERE / "live" / "_exec_inputs.json").read_text(encoding="utf-8"))
    except FileNotFoundError:
        print("[경고] _exec_inputs.json 없음 - 스토리라인 건너뜀", file=sys.stderr)
        return
    data = {k: data.get(k) for k in PUBLIC}
    res = None
    if gc.ready():
        try:
            r = gc.generate_json(PROMPT + json.dumps(data, ensure_ascii=False), public=True)
            res = {k: {"say": str((r.get(k) or {}).get("say", ""))[:300], "so": str((r.get(k) or {}).get("so", ""))[:160]}
                   for k in ("market", "competition", "opportunity")}
            if not all(v["say"] for v in res.values()):
                raise RuntimeError("해석 일부가 비어 있음")
            res["bottom_line"] = str(r.get("bottom_line", ""))[:120]
            res["date"] = date.today().isoformat()
            res["model"] = gc.last_provider()
            LAST.write_text(json.dumps(res, ensure_ascii=False), encoding="utf-8")
        except Exception as e:
            print(f"[경고] 스토리라인 해석 실패: {gc.mask(e)[:200]}", file=sys.stderr)
    if res is None and LAST.exists():
        res = json.loads(LAST.read_text(encoding="utf-8"))
        res["stale"] = True
        res.pop("self", None)
    if res:
        out.write_text(json.dumps(res, ensure_ascii=False), encoding="utf-8")
        print(f"스토리라인: {res.get('date')} {'(이전본)' if res.get('stale') else ''}")


if __name__ == "__main__":
    main()
