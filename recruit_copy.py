#!/usr/bin/env python3
"""
모집률 조기경보(ops_insights.recruit_alerts) 중 '경보·주의' 사업의 홍보 문구 기본 문안. 사업명·신청 인원은 내부 자료라 AI 로 보내지 않는다(2026-12-25).
- 입력: live/own_pipeline_export.json 
- 출력: live/recruit_copy.json {사업명: {"sms": 문자 90자, "notice": 공문·게시판 안내 3~4문장, "point": 홍보 포인트}}
- 운영DT 사업명이 들어가므로 history/(공개 저장소)에 캐시하지 않는다.
"""
import json
import sys
from datetime import date
from pathlib import Path

import ops_insights

HERE = Path(__file__).parent
MAX = 6
def main():
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "live/recruit_copy.json")
    try:
        recs = json.loads((HERE / "live" / "own_pipeline_export.json").read_text(encoding="utf-8")).get("records", [])
    except FileNotFoundError:
        return
    alerts = [a for a in ops_insights.recruit_alerts(recs)["items"] if a["level"] in ("경보", "주의")][:MAX]
    res = {}
    for a in alerts:
        c, end = a["course"], a["end"] or "[마감일]"
        res[c] = {"sms": f"[연수 안내] {c} 모집이 {end}에 마감됩니다. 신청: [신청 링크]"[:140],
                  "notice": f"{a['org']} 위탁 연수 '{c}' 신청을 받고 있습니다. 모집 기간은 {a['start']}~{end}입니다. "
                            "대상과 이수 기준은 [확인 필요]를 참고해 주십시오. 신청은 [신청 링크]에서 하실 수 있습니다.",
                  "point": f"{a['field']} 연수" if a.get("field") else ""}
    if res:
        out.write_text(json.dumps({"date": date.today().isoformat(), "model": "기본 문안", "items": res}, ensure_ascii=False), encoding="utf-8")
    print(f"모집 홍보 문구(기본 문안): {len(res)}건")


if __name__ == "__main__":
    main()
