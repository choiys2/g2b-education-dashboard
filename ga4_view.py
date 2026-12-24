#!/usr/bin/env python3
"""
관리 탭 '📈 연수원 방문·유입'(사용자 승인 2026-12-24: 관리 페이지만 · 방문 추이/유입 경로/많이 본 페이지/지역·기기).
- 데이터: 연수원 사이트의 Google Analytics 4 를 Analytics Data API(v1beta, 읽기 전용)로 조회. 배포(조합) 때 최대 6회, 표준 할당량 안(무료).
- 인증: 서비스 계정(GA4_SA_JSON, 없으면 GOOGLE_SHEETS_SA_JSON)을 GA4 속성에 '뷰어'로 추가. 속성 ID = GA4_PROPERTY_ID(숫자).
  키·속성 ID 는 GitHub Secrets 에만 두고 로그에는 설정 여부만 쓴다. 조회 결과는 저장 파일 없이 관리 탭 암호문(ADMIN_PASSWORD) 안에만 실린다.
- 개인 식별 정보 없음: 집계 숫자(사용자 수·세션·조회)와 페이지 경로(쿼리 제외)·채널·시도·기기 종류만. 외부 AI 로 보내지 않는다(내부 성과 자료).
- 판단 문장은 규칙 기반(0 AI). 외부 텍스트는 모두 escape.
"""
import json
import os
from html import escape as h

API = "https://analyticsdata.googleapis.com/v1beta/properties/{}:runReport"
SCOPE = "https://www.googleapis.com/auth/analytics.readonly"
MAX_CALLS = 8  # 배포당 호출 상한(실제 6회)
CUR, PRE = {"startDate": "27daysAgo", "endDate": "today"}, {"startDate": "55daysAgo", "endDate": "28daysAgo"}
SIDO = {"Seoul": "서울", "Busan": "부산", "Daegu": "대구", "Incheon": "인천", "Gwangju": "광주", "Daejeon": "대전", "Ulsan": "울산", "Sejong City": "세종",
        "Gyeonggi-do": "경기", "Gangwon-do": "강원", "Chungcheongbuk-do": "충북", "North Chungcheong Province": "충북", "Chungcheongnam-do": "충남",
        "South Chungcheong Province": "충남", "Jeollabuk-do": "전북", "North Jeolla Province": "전북", "Jeollanam-do": "전남", "South Jeolla Province": "전남",
        "Gyeongsangbuk-do": "경북", "North Gyeongsang Province": "경북", "Gyeongsangnam-do": "경남", "South Gyeongsang Province": "경남", "Jeju-do": "제주", "Jeju": "제주"}
CH = {"Organic Search": "검색", "Direct": "직접 입력·북마크", "Referral": "다른 사이트 링크", "Organic Social": "SNS", "Paid Search": "유료 검색", "Email": "이메일",
      "Display": "배너", "Unassigned": "분류 안 됨", "Organic Video": "동영상", "Paid Social": "유료 SNS", "Cross-network": "교차 네트워크", "Organic Shopping": "쇼핑"}
DEV = {"mobile": "모바일", "desktop": "PC", "tablet": "태블릿", "smart tv": "TV"}


def _creds():
    prop = os.environ.get("GA4_PROPERTY_ID", "").strip()
    raw = (os.environ.get("GA4_SA_JSON") or os.environ.get("GOOGLE_SHEETS_SA_JSON") or "").strip()
    return (prop, raw) if prop.isdigit() and raw else (None, None)


def _session(raw):
    from google.oauth2 import service_account
    from google.auth.transport.requests import AuthorizedSession
    return AuthorizedSession(service_account.Credentials.from_service_account_info(json.loads(raw), scopes=[SCOPE]))


def _run(s, prop, body, state):
    if state["n"] >= MAX_CALLS:
        raise RuntimeError("호출 상한")
    state["n"] += 1
    r = s.post(API.format(prop), json=body, timeout=30)
    if r.status_code != 200:
        raise RuntimeError(f"HTTP {r.status_code}")
    return r.json()


def _rows(j):
    out = []
    for r in j.get("rows") or []:
        out.append(([d.get("value", "") for d in r.get("dimensionValues", [])], [float(m.get("value") or 0) for m in r.get("metricValues", [])]))
    return out


def load():
    """None = 키·속성 ID 없음. 실패 시 {'error': 종류}. 값·키는 출력하지 않는다."""
    prop, raw = _creds()
    if not prop:
        print("GA4 방문 지표: 미설정(GA4_PROPERTY_ID·서비스 계정 키)")
        return None
    st = {"n": 0}
    try:
        s = _session(raw)
        M = lambda *n: [{"name": x} for x in n]
        D = lambda *n: [{"name": x} for x in n]
        tot = _rows(_run(s, prop, {"dateRanges": [CUR, PRE], "metrics": M("activeUsers", "sessions", "newUsers", "screenPageViews", "engagementRate", "averageSessionDuration")}, st))
        day = _rows(_run(s, prop, {"dateRanges": [CUR], "dimensions": D("date"), "metrics": M("activeUsers", "sessions"), "orderBys": [{"dimension": {"dimensionName": "date"}}]}, st))
        ch = _rows(_run(s, prop, {"dateRanges": [CUR, PRE], "dimensions": D("sessionDefaultChannelGroup"), "metrics": M("sessions", "engagedSessions", "keyEvents"), "limit": 12}, st))
        pg = _rows(_run(s, prop, {"dateRanges": [CUR], "dimensions": D("pagePath", "pageTitle"), "metrics": M("screenPageViews", "activeUsers"),
                                  "orderBys": [{"metric": {"metricName": "screenPageViews"}, "desc": True}], "limit": 20}, st))
        rg = _rows(_run(s, prop, {"dateRanges": [CUR], "dimensions": D("region"), "metrics": M("activeUsers", "sessions"),
                                  "dimensionFilter": {"filter": {"fieldName": "country", "stringFilter": {"value": "South Korea"}}},
                                  "orderBys": [{"metric": {"metricName": "activeUsers"}, "desc": True}], "limit": 25}, st))
        dv = _rows(_run(s, prop, {"dateRanges": [CUR], "dimensions": D("deviceCategory"), "metrics": M("sessions", "activeUsers")}, st))
        print(f"GA4 방문 지표: 조회 {st['n']}회")
        return {"tot": tot, "day": day, "ch": ch, "pg": pg, "rg": rg, "dv": dv}
    except Exception as e:  # noqa: BLE001 — 값·키는 출력하지 않는다
        print("GA4 방문 지표 조회 실패:", type(e).__name__, str(e)[:60])
        return {"error": type(e).__name__ + (": " + str(e)[:40] if "HTTP" in str(e) else "")}


def _split(rows, idx=1):
    """두 기간(CUR, PRE) 행 → {키: (이번, 직전)}. 조회 때 dateRange 차원이 마지막에 붙는다."""
    cur, pre = {}, {}
    for dims, mets in rows:
        rng = dims[-1] if dims else ""
        key = tuple(dims[:-1]) if len(dims) > 1 else ("전체",)
        (pre if rng == "date_range_1" else cur)[key] = mets
    return cur, pre


def _pct(a, b):
    return None if not b else (a - b) / b * 100


def _chg(a, b):
    p = _pct(a, b)
    if p is None:
        return "-"
    return f'<span style="color:var({"--own" if p >= 0 else "--rival"})">{p:+.0f}%</span>'


def build(sec=None, data=None):
    G = data if data is not None else load()
    if G is None:
        return ('<div class="cpv-wrap"><p class="cpv-note">연수원 방문 지표는 데이터 준비 중입니다.</p>'
                '<p class="cpv-note">준비물: ① 연수원 사이트의 GA4 속성 ID ② 읽기 권한(뷰어)을 준 서비스 계정 키 — 둘 다 깃허브 시크릿(GA4_PROPERTY_ID · GA4_SA_JSON)에 등록하면 다음 배포부터 채워집니다.</p></div>')
    if G.get("error"):
        return f'<div class="cpv-wrap"><p class="cpv-note">방문 지표 조회 오류({h(G["error"])}) — 속성 ID·서비스 계정 뷰어 권한·Analytics Data API 사용 설정을 확인하세요. 다음 배포 때 다시 시도합니다.</p></div>'
    tc, tp = _split(G["tot"])
    c, p = tc.get(("전체",), [0] * 6), tp.get(("전체",), [0] * 6)
    if not any(c) and not any(p):  # 한 기간만 있을 때 dims 가 비어 있어 단일 행으로 오는 경우
        rows = G["tot"]
        c = rows[0][1] if rows else [0] * 6
        p = rows[1][1] if len(rows) > 1 else [0] * 6

    def kpi(lab, a, b, fmt="{:,.0f}"):
        return f'<div class="uk-k"><small>{h(lab)}</small><b>{fmt.format(a)}</b><span>직전 28일 {fmt.format(b)} · {_chg(a, b)}</span></div>'
    mm = lambda s: f"{int(s // 60)}분 {int(s % 60)}초"
    ks = (kpi("활성 사용자", c[0], p[0]) + kpi("세션", c[1], p[1]) + kpi("신규 사용자", c[2], p[2]) + kpi("화면 조회", c[3], p[3])
          + f'<div class="uk-k"><small>참여율</small><b>{c[4] * 100:.0f}%</b><span>직전 {p[4] * 100:.0f}%</span></div>'
          + f'<div class="uk-k"><small>평균 체류</small><b>{mm(c[5])}</b><span>직전 {mm(p[5])}</span></div>')
    day = G["day"]
    mx = max((m[0] for _, m in day), default=1) or 1
    spark = "".join(f'<div class="uk-w" title="{h(d[0][4:6] + "/" + d[0][6:8])} {m[0]:,.0f}명"><i style="height:{max(3, m[0] / mx * 70):.0f}px"></i><small>{h(d[0][6:8])}</small></div>' for d, m in day[-28:])
    cc, cp_ = _split(G["ch"])
    chrows = sorted(cc.items(), key=lambda kv: -kv[1][0])
    sess_tot = sum(v[0] for _, v in chrows) or 1
    ch_html = "".join(f'<tr><td>{h(CH.get(k[0], k[0]))}</td><td class="num">{v[0]:,.0f}</td><td class="num">{v[0] / sess_tot * 100:.0f}%</td>'
                      f'<td class="num">{(v[1] / v[0] * 100 if v[0] else 0):.0f}%</td><td class="num">{v[2]:,.0f}</td><td class="num">{_chg(v[0], cp_.get(k, [0])[0])}</td></tr>' for k, v in chrows[:10]) \
        or '<tr><td colspan="6">데이터 준비 중</td></tr>'
    pv_tot = sum(m[0] for _, m in G["pg"]) or 1
    pg_html = "".join(f'<tr><td>{h((d[1] or "-")[:46])}<br><small style="color:var(--muted)">{h(d[0][:60])}</small></td><td class="num">{m[0]:,.0f}</td><td class="num">{m[0] / pv_tot * 100:.0f}%</td><td class="num">{m[1]:,.0f}</td></tr>' for d, m in G["pg"][:15]) \
        or '<tr><td colspan="4">데이터 준비 중</td></tr>'
    rg_tot = sum(m[0] for _, m in G["rg"]) or 1
    rg_html = "".join(f'<tr><td>{h(SIDO.get(d[0], d[0]))}</td><td class="num">{m[0]:,.0f}</td><td class="num">{m[0] / rg_tot * 100:.0f}%</td></tr>' for d, m in G["rg"][:17]) or '<tr><td colspan="3">데이터 준비 중</td></tr>'
    dv_tot = sum(m[0] for _, m in G["dv"]) or 1
    dv_html = "".join(f'<tr><td>{h(DEV.get(d[0].lower(), d[0]))}</td><td class="num">{m[0]:,.0f}</td><td class="num">{m[0] / dv_tot * 100:.0f}%</td></tr>' for d, m in sorted(G["dv"], key=lambda x: -x[1][0])) or '<tr><td colspan="3">데이터 준비 중</td></tr>'
    # 규칙 기반 해석(내부 판단 → 관리 탭에만)
    rec = []
    pc = _pct(c[0], p[0])
    if pc is not None:
        rec.append(f"활성 사용자 {c[0]:,.0f}명 — 직전 28일 대비 {pc:+.0f}%. {'늘고 있습니다.' if pc >= 5 else '줄고 있어 유입 경로를 먼저 확인하세요.' if pc <= -5 else '비슷한 수준입니다.'}")
    if chrows:
        top = chrows[0]
        rec.append(f"유입 1위는 {CH.get(top[0][0], top[0][0])}({top[1][0] / sess_tot * 100:.0f}%). " + ("한 경로 의존이 큽니다(60% 이상) — 다른 경로 보강 필요." if top[1][0] / sess_tot >= .6 else "경로가 분산돼 있습니다."))
        grow = [(k, _pct(v[0], cp_.get(k, [0])[0])) for k, v in chrows if cp_.get(k, [0])[0] >= 30]
        grow = [x for x in grow if x[1] is not None]
        if grow:
            g = max(grow, key=lambda x: x[1])
            if g[1] >= 20:
                rec.append(f"가장 크게 늘어난 경로: {CH.get(g[0][0], g[0][0])} {g[1]:+.0f}%.")
    if c[1]:
        rec.append(f"신규 사용자 비율 {c[2] / c[0] * 100:.0f}%" if c[0] else "")
    mob = next((m[0] for d, m in G["dv"] if d[0].lower() == "mobile"), 0)
    if mob:
        rec.append(f"모바일 비중 {mob / dv_tot * 100:.0f}% — " + ("모바일 화면 우선 점검." if mob / dv_tot >= .5 else "PC 이용이 더 많습니다."))
    if G["pg"]:
        t5 = sum(m[0] for _, m in G["pg"][:5]) / pv_tot * 100
        rec.append(f"상위 5개 페이지가 조회의 {t5:.0f}%(상위 20개 기준).")
    rec_html = "".join(f"<li>{h(x)}</li>" for x in rec if x)
    note = '<p class="cpv-note">집계 숫자만 표시(개인 식별 정보 없음). GA4 표준 보고서 기준이라 광고 차단·동의 거부 방문은 빠질 수 있고, 기준일은 어제까지 최근 28일입니다.</p>'
    return (f'<div class="cpv-wrap"><div class="cpv-grid">'
            f'<section class="cpv-card"><header><span class="cpv-ic">📈</span><div><b>연수원 방문 추이</b><small>최근 28일 · 직전 28일 대비</small></div></header>'
            f'<div class="uk-ks">{ks}</div><div class="uk-ws" aria-label="일별 활성 사용자">{spark}</div>'
            f'<div class="br-out"><p><strong>읽는 법</strong></p><ul class="qa-h">{rec_html}</ul></div>{note}</section>'
            f'<section class="cpv-card"><header><span class="cpv-ic">🧭</span><div><b>유입 경로</b><small>세션 · 비중 · 참여 세션 비율 · 핵심 이벤트 · 직전 대비</small></div></header>'
            f'<div class="tbl-wrap"><table class="data"><thead><tr><th>경로</th><th class="num">세션</th><th class="num">비중</th><th class="num">참여</th><th class="num">이벤트</th><th class="num">증감</th></tr></thead><tbody>{ch_html}</tbody></table></div></section>'
            f'<section class="cpv-card"><header><span class="cpv-ic">📄</span><div><b>많이 본 페이지</b><small>화면 조회 · 비중(상위 20 기준) · 사용자</small></div></header>'
            f'<div class="tbl-wrap"><table class="data"><thead><tr><th>페이지</th><th class="num">조회</th><th class="num">비중</th><th class="num">사용자</th></tr></thead><tbody>{pg_html}</tbody></table></div></section>'
            f'<section class="cpv-card"><header><span class="cpv-ic">🗺️</span><div><b>지역(시도)·기기</b><small>활성 사용자 기준</small></div></header>'
            f'<div class="tbl-wrap"><table class="data"><thead><tr><th>시도</th><th class="num">사용자</th><th class="num">비중</th></tr></thead><tbody>{rg_html}</tbody></table></div>'
            f'<div class="tbl-wrap"><table class="data"><thead><tr><th>기기</th><th class="num">세션</th><th class="num">비중</th></tr></thead><tbody>{dv_html}</tbody></table></div></section>'
            f'</div></div>')


if __name__ == "__main__":
    demo = {"tot": [(["date_range_0"], [1200, 1900, 400, 6100, .62, 140]), (["date_range_1"], [1000, 1600, 380, 5200, .58, 128])],
            "day": [([f"202612{d:02d}"], [30 + d, 50 + d]) for d in range(1, 24)],
            "ch": [(["Organic Search", "date_range_0"], [900, 600, 40]), (["Direct", "date_range_0"], [700, 500, 30]), (["Organic Search", "date_range_1"], [700, 450, 30])],
            "pg": [(["/", "비바샘 원격교육연수원"], [1500, 800]), (["/course/1", "과정 A"], [400, 200])],
            "rg": [(["Seoul"], [300, 400]), (["Gyeonggi-do"], [250, 330])], "dv": [(["mobile"], [1100, 700]), (["desktop"], [800, 500])]}
    out = build(data=demo)
    print(len(out), "ok" if "활성 사용자" in out else "FAIL")
    print(build(data=None)[:60])
