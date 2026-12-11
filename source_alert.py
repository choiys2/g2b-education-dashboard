#!/usr/bin/env python3
"""수집 장애 알림(효율-2, 사용자 결정 2026-11-28: 비공개 저장소 알림 글).

매일 전체 수집 끝에 자료별 신선도(freshness.build)와 핵심 단계 감시(history/pipeline_watch.jsonl 마지막 줄)를 모아
비공개 저장소 alerts/source_alert.json 에 쓴다. 비공개 저장소의 워크플로(source-alert.yml)가 이 파일을 보고
알림 글(이슈)을 열거나 갱신·종료하며, GitHub 가 가입 메일로 알려 준다. 공개 저장소에는 아무것도 남기지 않는다.
사용: python source_alert.py _private/alerts/source_alert.json
"""
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).parent
KST = timezone(timedelta(hours=9))


def collect():
    import freshness
    try:
        full = json.loads((HERE / "live" / "full_live.json").read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        full = {}
    F = freshness.build(full)
    bad = [{"name": r["name"], "tab": r["tab"], "state": r["state"], "at": r.get("at"), "age": r.get("age"), "cad": r.get("cad")}
           for r in F["rows"] if r["state"] in ("지연", "중단", "대체본", "없음")]
    fail = []
    try:
        last = (HERE / "history" / "pipeline_watch.jsonl").read_text(encoding="utf-8").strip().splitlines()[-1]
        row = json.loads(last)
        fail = row.get("fail") or []
        # 무료 AI·브리핑 초벌 이상도 알림에 포함(2026-11-30: AI 정책 변경·수집 이상을 사전에 안내)
        fail += [c["n"] for c in row.get("checks") or [] if not c.get("ok") and c.get("n") in ("무료 AI(EXAONE)", "브리핑 AI 초벌", "Claude 조간 검토", "Claude 가상 이사회", "주간 수집 결과 날짜")]
    except Exception:  # noqa: BLE001
        pass
    return bad, fail


def main(out):
    bad, fail = collect()
    now = datetime.now(KST)
    level = "중단" if (fail or any(b["state"] in ("중단", "없음") for b in bad)) else ("지연" if bad else "정상")
    key = "|".join(sorted(fail) + sorted(f"{b['name']}:{b['state']}" for b in bad))  # 같은 내용이면 알림을 다시 보내지 않게
    body = {"checked": now.strftime("%Y-%m-%d %H:%M"), "level": level, "key": key, "pipeline_fail": fail, "stale": bad}
    p = Path(out)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(body, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"수집 상태: {level} · 핵심 단계 실패 {len(fail)} · 지연·중단 자료 {len(bad)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1] if len(sys.argv) > 1 else "_private/alerts/source_alert.json"))
