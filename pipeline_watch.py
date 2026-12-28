#!/usr/bin/env python3
"""
B1 수집 장애 감시 - 매일 배포 끝에 실행(deploy.yml, if: always()).

  - 핵심 점검: 나라장터 건전성, 입찰공고·낙찰·사전규격 0건, 경쟁사 낙찰 조회 전부 실패, 대시보드 조합 성공, Cloudflare 배포 성공
  - 결과를 history/pipeline_watch.jsonl 에 1줄 누적(최근 120일) - 관리 탭 '시스템 구조'에서 표로 본다
  - SENTRY_DSN 이 있으면 Sentry 크론 감시(daily-deploy)에 ok/error 체크인 → 실패·미실행 시 Sentry 가 메일 알림
    (무료 요금제 크론 감시 1개 안에서 사용. DSN 은 시크릿에만, 로그에는 '설정됨/미설정'만)
  - 빠른 배포(수집 생략)는 체크인하지 않는다(수집이 실제로 돈 날만 감시 대상)
env: QUICK, HEALTHY, COMBINE, CFDEPLOY, EVENT
"""
import json
import os
import re
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).parent
OUT = HERE / "history" / "pipeline_watch.jsonl"
SLUG = "daily-deploy"
KST = timezone(timedelta(hours=9))


def _j(p, d=None):
    try:
        return json.loads((HERE / p).read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return d


def checks():
    env = os.environ.get
    out = []
    full = _j("live/full_live.json", {}) or {}
    a = full.get("analytics") or {}
    nb, nw, ns = len(a.get("입찰공고") or []), len(a.get("낙찰정보") or []), len(a.get("사전규격") or [])
    out.append(("나라장터 건전성", env("HEALTHY") == "true", f"입찰 {nb} · 낙찰 {nw} · 사전규격 {ns}", True))
    out.append(("입찰공고·낙찰 수집", nb > 0 and nw > 0, "0건이면 조회 조건 변경 의심(g2b_probe_api.yml)", True))
    # 2026-12-18: 사전규격이 137건→0건이어도 '정상'으로 보였다(입찰·낙찰만 봤기 때문). 0건이면 실패로 표시.
    out.append(("사전규격 수집", ns > 0, f"{ns}건" + (" (조회 실패 의심)" if ns == 0 else ""), True))
    # 2026-12-18: 경쟁사 낙찰 조회가 100회 중 100회 실패해도 감시에 항목이 없어 '정상'이었다.
    #   전부 실패 = 실패(Sentry 알림), 절반 이상 실패 = 경고, 실행 기록이 오늘이 아니면 경고.
    cw = _j("history/competitor_wins_status.json", {}) or {}
    _calls, _failed = int(cw.get("calls") or 0), int(cw.get("failed") or 0)
    _cw_today = cw.get("date") == datetime.now(KST).date().isoformat()
    _all_fail = _calls > 0 and _failed >= _calls
    out.append(("경쟁사 낙찰 조회", not _all_fail, f"{_calls}회 중 {_failed}회 실패" + (" → 전부 실패" if _all_fail else ""), True))
    if not _all_fail:
        _warn = (not _cw_today) or (_calls > 0 and _failed * 2 >= _calls)
        _wm = f"마지막 실행 {cw.get('date') or '기록 없음'}" if not _cw_today else f"{_calls}회 중 {_failed}회 실패"
        if not _warn and cw.get("items") == 0:
            _warn, _wm = True, "응답 0건 — 조회 조건 확인"
        out.append(("경쟁사 낙찰 조회 상태", not _warn, _wm if _warn else f"정상 · 마지막 낙찰 {cw.get('last_win') or '-'}", False))
    # 2026-12-27: 조간 검토가 '성공'으로 끝나도 저장에 실패했다. 결과(어제 지면의 검토 표시)로 확인한다.
    _y = (datetime.now(KST).date() - timedelta(days=1)).isoformat()
    _b = _j(f"briefings/{_y}.json", {}) or {}
    if _b:
        _rv = bool((_b.get("draft") or {}).get("reviewed"))
        out.append(("조간 검토 저장", _rv, "어제 지면 검토됨" if _rv else f"{_y} 지면 미검토", False))
    out.append(("대시보드 조합", env("COMBINE") == "success", env("COMBINE") or "-", True))
    out.append(("Cloudflare 배포", env("CFDEPLOY") == "success", env("CFDEPLOY") or "-", True))
    ec = _j("history/edu_contracts_status.json", {}) or {}
    out.append(("교육청 수의계약", bool(ec.get("total")), f"{ec.get('total', 0)}건", False))
    ai = _j("history/ai_insights_status.json", {}) or {}
    _ad = ai.get("date", "")
    _today = datetime.now(KST).date().isoformat()
    _pv = ai.get("provider") or "무료 AI"
    _am = (f"오늘 해석 정상({_pv})" if ai.get("ok") else f"오늘 실패({str(ai.get('error', ''))[:30]}) → 이전 해석본 사용") if _ad == _today \
        else f"오늘 실행 기록 없음(마지막 {_ad or '-'}) → 이전 해석본 사용"
    out.append(("AI 해석", bool(ai.get("ok")) and _ad == _today, _am, False))  # False=경고 단계(이전 해석본 유지)
    # 2026-11-30 토큰 절약형: 무료 AI 상태·브리핑 초벌을 매일 감시 → 이상이면 비공개 저장소 알림(source_alert)으로 미리 안내
    st = _j("history/ai_status.json", {}) or {}
    # 2026-12-16: EXAONE 은 무료 AI 사용에서 빠져 감시 항목도 뺌
    today = datetime.now(KST).date().isoformat()
    b = _j(f"briefings/{today}.json", {}) or {}
    dr = b.get("draft") or {}
    out.append(("브리핑 AI 초벌", bool(b), ("AI 초벌" + (" · 검토됨" if dr.get("reviewed") else " · 검토 전")) if dr else ("직접 작성본" if b else "오늘 초벌 없음 → 07:00 루틴이 직접 작성"), False))
    # 2026-12-05: Claude 정기 작업 미실행 감시(토큰 한도·세션 정지로 밀리는 경우 바로 알림)
    from datetime import timedelta as _td
    td = datetime.now(KST).date()
    unrev = [d for d in (td - _td(days=1), td - _td(days=2))
             if not ((_j(f"briefings/{d.isoformat()}.json", {}) or {}).get("draft") or {}).get("reviewed")]
    out.append(("Claude 조간 검토", len(unrev) < 2, "최근 이틀 검토 누락" if len(unrev) >= 2 else "정상", False))
    # 2026-12-11 컨설팅②: 실행 '성공'이 아니라 결과 파일 날짜로 감시(교사단체 소식 19일 무증상 정지 재발 방지)
    try:
        import freshness as _fr
        late = []
        for n, f, k, cad, _tab in _fr.SOURCES:
            if cad < 7:
                continue
            st = _fr._stamp(str(HERE / f) if not f.startswith("_private/") else f, k)
            m = _fr.DT.search(str(st or ""))
            age = (td - datetime.fromisoformat(m.group(1)).date()).days if m else 99
            if age > cad + 1:
                late.append(f"{n} {age}일")
        # 접속 실패로 이전 목록을 유지 중인 회사는 파일 날짜가 새것이라 실제로 모은 날로 따로 본다(2026-12-28)
        for n, v in ((_j("history/competitor_course_catalog.json", {}) or {}).get("companies") or {}).items():
            m = _fr.DT.search(str(v.get("kept_from") or ""))
            age = (td - datetime.fromisoformat(m.group(1)).date()).days if m else 0
            if age > 8:
                late.append(f"{n} 과정 목록 {age}일")
        out.append(("주간 수집 결과 날짜", not late, ", ".join(late) or "정상", False))
    except Exception as e:  # noqa: BLE001
        out.append(("주간 수집 결과 날짜", False, f"점검 실패({type(e).__name__})", False))
    # AI 결과물이 옛것으로 버티는 '조용한 실패' 감시(2026-12-25: 답을 못 읽어 8일간 옛 키워드를 쓴 사고)
    for nm, f, cap in (("교사 트렌드 AI 키워드", "teacher_trend2027_ai.json", 8), ("경영 스토리라인 해석", "exec_story_last.json", 3)):
        kd = str((_j("history/" + f, {}) or {}).get("date") or "")
        try:
            kage = (td - datetime.fromisoformat(kd).date()).days
        except ValueError:
            kage = 99
        out.append((nm, kage <= cap, f"마지막 {kd or '없음'}" + (f"({kage}일 지남)" if kage > cap else ""), False))
    priv = next((Path(x) for x in (os.environ.get("PRIVATE_DATA_DIR", ""), "_private", "private.local") if x and Path(x).is_dir()), None)
    if priv:
        bd = priv / "reports" / "board" / f"{td:%Y-%m}.json"
        out.append(("Claude 가상 이사회", td.day < 4 or bd.exists(), "이번 달 회의록 " + ("있음" if bd.exists() else "없음(2일 예정)"), False))
        wk = sorted((priv / "weekly_data").glob("20??-??-W?.json"))
        age = (datetime.now().timestamp() - wk[-1].stat().st_mtime) / 86400 if wk else 99
        last = wk[-1].stem if wk else "없음"
        out.append(("Claude 주간보고", bool(wk), f"마지막 {last}", False))
        try:  # 0. 전체흐름 주간 해석(월요일 갱신) — 빠지면 지난주 글이 남으므로 날짜로 감시
            fage = (td - datetime.fromisoformat((_j(str(priv / "strategy_room" / "weekly_flow.json"), {}) or {}).get("as_of", "")).date()).days
        except ValueError:
            fage = 99
        out.append(("Claude 주간 전체흐름", fage <= 8, f"{fage}일 전 글" if fage < 99 else "기록 없음", False))
        # U2(2026-12-11): AI 공간 자료 신선도 — 07:00 루틴이 올린 날짜 표식(내용 없음)으로 2일 이상 밀림 감시
        asj = _j(str(priv / "status" / "ai_space.json"), {}) or {}
        try:
            aage = (td - datetime.fromisoformat(asj.get("built", "")).date()).days
        except ValueError:
            aage = 99
        out.append(("AI 공간 자료", aage < 2, f"기준 {asj.get('built') or '기록 없음'}" + (f" · {aage}일 밀림" if aage >= 2 else ""), False))
    # 2026-12-28 화면 숫자 대조: 두 곳에서 따로 보이는 값이 같은지
    try:
        import admin_flow
        import edu_contracts
        import flow_view
        diff = []
        a, b = admin_flow._public()[0], len(flow_view.open_bids(flow_view.kst_today()))
        if a != b:
            diff.append(f"마감 전 공고 관리 {a} · 일반 {b}")
        e = edu_contracts.build()
        if e.get("available"):
            n = sum(v["n"] for v in e["by_sido"].values())
            lines = sum(bool(x.strip()) for x in edu_contracts.HIST.read_text(encoding="utf-8").splitlines())
            if not e["total"] == n == lines:
                diff.append(f"수의계약 총 {e['total']} · 지역 합 {n} · 누적 {lines}")
        out.append(("화면 숫자 대조", not diff, ", ".join(diff) or "일치", False))
    except Exception as ex:  # noqa: BLE001
        out.append(("화면 숫자 대조", False, f"점검 실패({type(ex).__name__})", False))
    return out


def checkin(status):
    dsn = os.environ.get("SENTRY_DSN", "").strip()
    m = re.match(r"https://([0-9a-f]+)@([^/]+)/(\d+)$", dsn)
    if not m:
        print("Sentry:", "미설정" if not dsn else "형식 오류")
        return "미설정" if not dsn else "형식 오류"
    key, host, pid = m.groups()
    url = f"https://{host}/api/{pid}/cron/{SLUG}/{key}/?status={status}"
    try:
        with urllib.request.urlopen(urllib.request.Request(url, method="GET"), timeout=15) as r:
            print("Sentry 체크인:", status, r.status)
            return f"{status} 전송"
    except Exception as e:  # noqa: BLE001
        print("Sentry 체크인 실패:", type(e).__name__)
        return "전송 실패"


def main():
    quick = os.environ.get("QUICK") == "true"
    cs = checks()
    critical_fail = [n for n, ok, _, crit in cs if crit and not ok]
    status = "error" if critical_fail else "ok"
    for n, ok, memo, crit in cs:
        print(f"  {'✅' if ok else ('❌' if crit else '⚠️')} {n} - {memo}")
    sent = "빠른 배포 - 체크인 생략" if quick else checkin(status)
    row = {"at": datetime.now(KST).strftime("%Y-%m-%d %H:%M"), "event": os.environ.get("EVENT", ""), "quick": quick,
           "status": status, "fail": critical_fail, "sentry": sent,
           "checks": [{"n": n, "ok": ok, "m": memo, "c": crit} for n, ok, memo, crit in cs]}
    lines = OUT.read_text(encoding="utf-8").splitlines() if OUT.exists() else []
    lines = (lines + [json.dumps(row, ensure_ascii=False)])[-120:]
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"감시 결과: {status}" + (f" ({', '.join(critical_fail)})" if critical_fail else ""))
    if critical_fail:
        print(f"::warning::수집 장애 감시: {', '.join(critical_fail)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
