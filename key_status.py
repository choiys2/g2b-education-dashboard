#!/usr/bin/env python3
"""
🔑 키 상태판(관리 칸, 컨설팅 ③ 2026-12-11) — 외부 키·연결의 설정 여부·마지막 성공·조치를 한 표로.
값은 절대 읽지 않는다: 수집 결과 파일에 남은 '설정됨/성공/실패' 흔적만 모은다(0 AI 호출). 분기 1회 점검 권장.
"""
import html
import json
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
E = html.escape


def _j(p, d=None):
    try:
        return json.loads((HERE / p).read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return d


def rows():
    ai = _j("history/ai_status.json", {}) or {}
    tp = _j("history/teacher_pulse.json", {}) or {}
    tg = _j("history/teacher_group_news.json", {}) or {}
    fc = _j("history/firecrawl_usage.json", {}) or {}
    ex = ai.get("exaone") or {}
    br = [x for x in ((ai.get("briefing") or {}).get("ai") or []) if x.get("n") == "Gemini"]
    nerr = (tp.get("src_err") or {}).get("검색A")
    nvia = (tg.get("via") or {}).get("naver")
    R = [
        ("Gemini(무료 AI 1순위)", ai.get("gemini_key"), (ai.get("briefing") or {}).get("at") if any(x.get("ok") for x in br) else None,
         "정상" if any(x.get("ok") for x in br) else ("실패" if br else "기록 없음"), "한도 초과·모델 종료 시 예비 순서로 자동 전환"),
        ("Workers AI(예비 2순위)", ai.get("cf_key"), None, "설정됨" if ai.get("cf_key") else "미설정", "배포 키와 공용 — 배포가 되면 유효"),
        ("Groq(예비 3순위)", ai.get("groq_key"), None, "설정됨" if ai.get("groq_key") else "미설정", "무료 등급 키 등록 시 예비 1단 추가(선택)"),
        ("EXAONE(예비 4순위)", ex.get("key"), ai.get("at") if ex.get("test") == "성공" else None, ex.get("test") or "기록 없음",
         "시간 초과 반복 시 주소·모델(저장소 변수) 확인"),
        ("OpenAI(크레딧 있을 때)", ai.get("openai_key"), None, "설정됨" if ai.get("openai_key") else "미설정", "크레딧 소진 시 자동 건너뜀"),
        ("네이버 검색(커뮤니티·단체 소식)", None, tp.get("generated") if not nerr else None,
         f"실패({nerr})" if nerr else ("실패(0건)" if nvia == 0 else "정상"),
         "401 = 키 인증 실패 → 네이버 개발자센터에서 재발급 후 시크릿 교체" if (nerr == "401" or nvia == 0) else "-"),
        ("Firecrawl(월 상한)", None, None, f"이번 달 {fc.get(date.today().strftime('%Y-%m'), 0)}회 / 500",
         "월 500회 넘기 전 자동 중단"),
    ]
    return [(n, k, last, st, act) for n, k, last, st, act in R]


def build(sec=None):
    sec = sec or (lambda t, d, b: f"<section class='panel'><p class='panel-title'>{t}</p><p class='panel-desc'>{d}</p>{b}</section>")
    R = rows()
    bad = [r for r in R if str(r[3]).startswith(("실패", "미설정", "기록 없음"))]
    col = lambda s: "#b91c1c" if str(s).startswith("실패") else ("#c2410c" if str(s).startswith(("미설정", "기록 없음")) else "#0e7a6e")
    td = "padding:6px 8px;border-bottom:1px solid var(--border);text-align:left;vertical-align:top"
    tr = "".join(f"<tr><td style='{td}'><b>{E(n)}</b></td><td style='{td}'>{'설정됨' if k else ('미설정' if k is False else '-')}</td>"
                 f"<td style='{td}'><b style='color:{col(st)}'>{E(str(st))}</b></td><td style='{td}'>{E(str(last or '-'))}</td><td style='{td}'>{E(act)}</td></tr>" for n, k, last, st, act in R)
    body = (f"<p style='font-size:13px;margin:0 0 8px'>점검 대상 {len(R)}개 · 조치 필요 <b style='color:#b91c1c'>{len(bad)}개</b> · 기준 {date.today().isoformat()} · 분기 1회(3·6·9·12월 첫 주) 점검</p>"
            "<div class='tbl-wrap'><table style='width:100%;border-collapse:collapse;font-size:12.8px'><thead><tr>"
            + "".join(f"<th style='{td}'>{c}</th>" for c in ("연결", "키", "상태", "마지막 성공", "조치")) + "</tr></thead><tbody>" + tr + "</tbody></table></div>"
            "<p style='font-size:12px;color:var(--muted);margin:8px 0 0'>키 값은 읽지 않고 수집 결과에 남은 성공·실패 흔적만 봅니다. 키 교체는 저장소 설정의 비밀값에서만 합니다.</p>")
    return sec("🔑 키 상태판", "외부 연결 키가 살아 있는지 한 표로 봅니다. 빨강은 지금 대체 경로로 돌고 있어 수집 범위가 줄어든 상태입니다.", body)


if __name__ == "__main__":
    for r in rows():
        print(r)
