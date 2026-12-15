#!/usr/bin/env python3
"""연결 키 점검 - 값은 절대 출력하지 않고 '설정됨/미설정'·형식·조회 결과 건수만 남긴다(CLAUDE.md 보안 1)."""
import os
import re


def st(name, rx=None):
    v = os.environ.get(name, "").strip()
    if not v:
        return "미설정"
    if rx and not re.match(rx, v):
        return "설정됨(형식 확인 필요)"
    return "설정됨"


print("SENTRY_DSN:", st("SENTRY_DSN", r"^https://[0-9a-f]+@[\w.-]+/\d+$"))
print("POSTHOG_KEY:", st("POSTHOG_KEY", r"^phc_\w+$"))
print("POSTHOG_PERSONAL_API_KEY:", st("POSTHOG_PERSONAL_API_KEY", r"^phx_\w+$"))
print("POSTHOG_PROJECT_ID:", st("POSTHOG_PROJECT_ID", r"^\d+$"))
print("FIRECRAWL_API_KEY:", st("FIRECRAWL_API_KEY", r"^fc-\w+$"))
print("OPENAI_API_KEY:", st("OPENAI_API_KEY", r"^sk-[\w-]+$"))
print("EXAONE_API_KEY:", "설정됨" if os.environ.get("EXAONE_API_KEY") else "미설정", "(주소·모델은 기본값 api.exaone.ai · k-exaone_v2.5)")
print("GROQ_API_KEY:", "설정됨" if os.environ.get("GROQ_API_KEY") else "미설정", "(무료 예비 3순위)")
try:
    u = __import__("dashboard_usage").load()
    if u is None:
        print("사용 분석 조회: 키 없음")
    elif u.get("error"):
        print("사용 분석 조회: 실패", u["error"])
    else:
        print("사용 분석 조회: 성공, 탭", len(u["rows"]), "개")
except Exception as e:  # noqa: BLE001
    print("사용 분석 조회: 오류", type(e).__name__)

# AI 연결 상태 기록(값 없음) - 전체 수집 때 history/ai_status.json 으로 커밋돼 배포 기록 없이도 확인 가능
try:
    import json
    from datetime import datetime, timedelta, timezone
    pres = lambda k: bool(os.environ.get(k, "").strip())
    exa = {"key": False, "test": "사용 안 함(2026-12-16 제외)"}
    if False:  # 2026-12-16 EXAONE 무료 AI 사용 제외
        try:
            import gemini_client as g
            r = g.exaone_chat('다음 문장의 핵심어 2개를 JSON {"k": [..]} 로: "교육청 서·논술형 평가 연수가 늘고 있다"')
            why = next((u[2] for u in reversed(g.USED) if u[0] == "EXAONE" and not u[1]), "")
            exa["test"] = "성공" if r is not None else ("실패(시간 초과)" if "timed out" in why.lower() else f"실패({why or '응답 없음'})")
        except Exception as e:  # noqa: BLE001
            exa["test"] = "실패: " + type(e).__name__
    out = {"at": datetime.now(timezone(timedelta(hours=9))).strftime("%Y-%m-%d %H:%M"),
           "exaone": exa, "gemini_key": pres("GEMINI_API_KEY"), "groq_key": pres("GROQ_API_KEY"), "cf_key": pres("CLOUDFLARE_API_TOKEN"), "openai_key": pres("OPENAI_API_KEY")}
    os.makedirs("history", exist_ok=True)
    try:  # 브리핑 초벌 기록 등 기존 항목은 유지
        old = json.load(open("history/ai_status.json", encoding="utf-8"))
    except Exception:  # noqa: BLE001
        old = {}
    with open("history/ai_status.json", "w", encoding="utf-8") as f:
        json.dump({**old, **out}, f, ensure_ascii=False, indent=1)
    print("AI 연결 상태:", json.dumps(out, ensure_ascii=False))
except Exception as e:  # noqa: BLE001
    print("AI 연결 상태 기록 실패:", type(e).__name__)
