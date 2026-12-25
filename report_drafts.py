#!/usr/bin/env python3
"""
B2G 결과보고서 초안(기본 양식): 최근 끝난 운영DT 사업의 결과보고서 골격과 장학사 보고 요지. 내부 자료라 AI 로 보내지 않는다(2026-12-25).
- 입력: live/own_pipeline_export.json 의 사업명·기관·지역·분야·기간·목표/신청 인원만(개인정보·소통 원문 없음)
- 출력: live/report_drafts.json {사업명: {"summary", "report", "next"}} — history 에 저장하지 않는다(사업명 포함).
"""
import json
import re
import sys
from datetime import date
from pathlib import Path

from ops_insights import num, parse_date

HERE = Path(__file__).parent
MAX = 4
def main():
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "live/report_drafts.json")
    try:
        recs = json.loads((HERE / "live" / "own_pipeline_export.json").read_text(encoding="utf-8")).get("records", [])
    except FileNotFoundError:
        return
    today = date.today()
    done = []
    for r in recs:
        end = parse_date(r.get("trainEnd"))
        if end and 0 <= (today - end).days <= 75 and (re.search(r"완료|종료|정산", str(r.get("status") or "")) or (today - end).days >= 3):
            done.append((end, r))
    done = [r for _, r in sorted(done, key=lambda x: x[0], reverse=True)[:MAX]]
    outd = {}
    for r in done:
        c, org, goal, app = r.get("courseName", ""), r.get("org") or "[발주기관]", num(r.get("targetCount")), num(r.get("appliedCount"))
        people = f"목표 {goal:,.0f}명, 신청 {app:,.0f}명" + (f"(신청률 {app / goal * 100:.0f}%)" if goal else "") if app else "[확인 필요: 신청 인원]"
        term = f"{r.get('trainStart') or '[시작일]'}~{r.get('trainEnd') or '[종료일]'}"
        outd[c] = {"summary": f"'{c}' 사업을 {term}에 운영했습니다. {people}이며, 이수 인원은 [확인 필요]입니다.",
                   "report": f"1. 사업 개요\n- 사업명: {c}\n- 발주기관: {org}\n- 연수 기간: {term}\n- 분야: {r.get('field') or '[확인 필요]'}\n\n"
                             f"2. 운영 결과\n- {people}\n- 이수 인원·이수율: [확인 필요]\n\n"
                             "3. 성과\n- 만족도: [확인 필요]\n- 현장 적용 사례: [확인 필요]\n\n4. 개선·차기 제안\n- 운영 중 개선점: [확인 필요]\n- 차기 제안: [확인 필요]",
                   "next": "이수율·만족도를 확인한 뒤 차기 제안을 작성합니다.", "org": r.get("org", ""), "end": r.get("trainEnd", "")}
    if outd:
        out.write_text(json.dumps({"date": today.isoformat(), "items": outd}, ensure_ascii=False), encoding="utf-8")
    print(f"결과보고 초안(기본 양식): {len(outd)}건")


if __name__ == "__main__":
    main()
