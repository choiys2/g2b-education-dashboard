#!/usr/bin/env python3
"""
live/full_live.json + live/g2b_full_export.json + live/neis_full_export.json
+ live/own_pipeline_export.json  ->  dashboard_template.html 채워서 live/neis_dashboard_full.html

통합 대시보드(시장분석/AI에듀테크/학교단위발주/AI선도학교/나라장터종합/영업파이프라인)를
매일 최신 데이터로 재생성한다. 이 스크립트가 combine 단계의 전부다:
  1) NEIS 학교수 x G2B 지역별 실적 -> DATA/TOTALS (시장분석 탭)
  2) full_live.json에서 AI 키워드 필터+중복제거+사업유형 분류 -> AI_ROWS (AI·에듀테크 탭)
  3) neis_full_export의 leading_schools -> LEADING_ROWS/LEADING_BY_REGION/LEADING_ENRICHED
  4) g2b_full_export.json 그대로 -> G2B_FULL (나라장터종합 탭)
  5) own_pipeline_export.json 가공 -> PIPE (영업파이프라인 탭, 지역기회점수 포함)
"""
import json, os, re, sys
from collections import defaultdict

import analytics as an
import beta_features as bf

STRENGTH = {"대구", "강원", "경북", "광주", "전북", "전남", "경기", "충남", "세종", "충북"}
REGIONS = ["서울","부산","대구","인천","광주","대전","울산","세종","경기","강원",
           "충북","충남","전북","전남","경북","경남","제주"]

AI_KEYWORDS = ["AI", "인공지능", "AIDT", "디지털교과서", "에듀테크", "메타버스", "VR", "코딩교육",
               "스마트교육", "디지털 튜터", "AI튜터", "생성형", "챗봇", "빅데이터", "디지털 전환",
               "온라인 플랫폼", "이러닝", "e러닝"]
EXCLUDE_ALWAYS = ["급식", "수련활동", "교육여행", "기숙사", "현장체험학습", "통학버스"]



def _safe(fn, name):
    """보조 패널 계산 실패가 대시보드 전체 조합을 멈추지 않게 한다."""
    try:
        return fn()
    except Exception as e:
        print(f"[경고] {name} 계산 실패: {type(e).__name__}: {str(e)[:120]}")
        return None


def _branch(opp):
    """비상 지사(총판) 주소록 암호문 복호화 -> 교육지원청·공고·학교 연결(로그인 뒤 화면만, 이름·전화는 로그에 남기지 않음)."""
    p, key = "static_data/branch_network.enc.json", os.environ.get("STRATEGY_KEY", "")
    if not os.path.exists(p) or not key:
        print("총판 연계:", "파일 없음" if not os.path.exists(p) else "STRATEGY_KEY 미설정 - 시도별 집계만 표시")
        return None
    try:
        import strategy_crypto, branch_network
        d = branch_network.build(strategy_crypto.decrypt(load(p), key), opp)
        print(f"총판 연계: 복호화 · {len(d['rows'])}곳 · 기준 {d.get('as_of')} · 지도 위치 {sum(1 for r in d['rows'] if r.get('loc'))}곳")
        return d
    except Exception as e:
        print(f"총판 연계: 실패({type(e).__name__})")
        return None


def _office_apps():
    """오피스 휴게실·회의실에 연결할 앱 카드. 비공개 개인 앱 목록(app_home.personal_apps: https·허용 도메인 검증됨)에서 휴게실(축구·자동차·사무라이)·회의실 앱만 고른다."""
    try:
        import app_home
        apps = app_home.personal_apps()
    except Exception as e:  # noqa: BLE001
        print("오피스 앱 오류:", type(e).__name__)
        return {}
    out = {}
    for a in apps:
        n = str(a.get("name") or "")
        key = ("samurai" if any(w in n for w in ("사무라이", "무사", "검객")) else "car" if any(w in n for w in ("자동차", "레이싱", "드라이브")) else "game" if any(w in n for w in ("축구", "게임", "피파", "FIFA")) else ("meeting" if any(w in n for w in ("회의", "전략")) else None))
        if "아이언건" in n:
            key = "game2"   # 휴게실 네 번째 칸(이름에 '아이언건')
        if "슬램덩크" in n:
            key = "game3"   # 휴게실 다섯 번째 칸(이름에 '슬램덩크')
        if "스타크" in n:
            key = "game4"   # 휴게실 여섯 번째 칸(이름에 '스타크')
        if key and key not in out:
            out[key] = {k: a[k] for k in ("name", "desc", "icon", "color", "url")}
    print(f"오피스 앱: {len(out)}개")
    return out


def _region_programs():
    """지역 연계 사업(교육혁신 선도지역 등) + 시군 -> 지도 시군구 코드(총판·채택·AI 중점 연결 키)."""
    p = "static_data/region_programs.json"
    if not os.path.exists(p):
        return None
    import branch_network as bn
    d = load(p)
    for pg in d.get("programs", []):
        for r in pg.get("regions", []):
            r["codes"] = bn.sgg_codes(r["sido"], r["sgg"])
    n = sum(len(pg.get("regions", [])) for pg in d.get("programs", []))
    print(f"지역 연계 사업: {len(d.get('programs', []))}개 · 시군 {n}곳 · 지도 연결 {sum(1 for pg in d['programs'] for r in pg['regions'] if r['codes'])}곳")
    return d


def _adoption():
    """비상 교과서 채택(학교별 주문) 암호문 복호화 - 로그인 뒤 화면만. 학교명은 로그에 남기지 않는다."""
    p, key = "static_data/textbook_adoption.enc.json", os.environ.get("STRATEGY_KEY", "")
    if not os.path.exists(p) or not key:
        print("교과서 채택:", "파일 없음" if not os.path.exists(p) else "STRATEGY_KEY 미설정 - 표시 안 함")
        return None
    try:
        import strategy_crypto
        d = strategy_crypto.decrypt(load(p), key)
        print(f"교과서 채택: 복호화 · 학교 {len(d['schools'])}곳 · 채택 {sum(1 for r in d['schools'] if r[8])}곳 · 기준 {d.get('as_of')}")
        return d
    except Exception as e:
        print(f"교과서 채택: 실패({type(e).__name__})")
        return None


def _pool_people():
    """강사풀 개인 정보(핵심 강사·단체 대표·활동 상위 강사) 복호화 - 이름은 로그에 남기지 않는다."""
    p = "static_data/pool_people.enc.json"
    key = os.environ.get("STRATEGY_KEY", "")
    if not os.path.exists(p) or not key:
        print("강사 정보:", "파일 없음" if not os.path.exists(p) else "STRATEGY_KEY 미설정 - 집계만 표시")
        return None
    try:
        import strategy_crypto
        d = strategy_crypto.decrypt(load(p), key)
        print(f"강사 정보: 복호화 · 핵심 {len(d.get('core', []))} · 대표 {len(d.get('leaders', []))} · 상위 {len(d.get('top', []))}")
        return d
    except Exception as e:
        print(f"강사 정보: 복호화 실패({type(e).__name__}) - 집계만 표시")
        return None


def _match_bids(days=60):
    """강사 매칭용 최근 연수 입찰(공고번호 단위 중복 제거) - 공개 조달 정보만."""
    from datetime import date, timedelta
    p, cut, seen, out = "history/training_bids.jsonl", (date.today() - timedelta(days=days)).isoformat(), set(), []
    if not os.path.exists(p):
        return []
    for line in open(p, encoding="utf-8").read().splitlines()[::-1]:
        try:
            b = json.loads(line)
        except Exception:
            continue
        no = (b.get("k") or "").rsplit("-", 1)[0]
        if (b.get("d") or "") < cut or no in seen:
            continue
        seen.add(no)
        out.append({"k": b.get("k"), "t": b.get("t"), "o": b.get("o"), "r": b.get("r"), "d": b.get("d"), "a": b.get("a"), "u": b.get("u")})
    return sorted(out, key=lambda b: b["d"] or "", reverse=True)[:150]


def _pool_url():
    """강사풀 링크(시크릿/변수) - 값은 출력하지 않고 설정 여부만 로그에 남긴다."""
    u = os.environ.get("INSTRUCTOR_POOL_URL", "").strip()
    print("강사풀 링크:", "설정됨" if u.startswith("https://claude.ai/") else ("형식 오류(https://claude.ai/ 로 시작해야 함)" if u else "미설정"))
    return u or None


_TAG_OK = re.compile(r"</?(?:strong|b|em|i|br|span|small|sub|sup|u|mark|p|ul|ol|li)\s*/?>", re.I)
_URL_BAD = {'"': "%22", "'": "%27", "<": "%3C", ">": "%3E", " ": "%20", "`": "%60"}


def _neutral(v, cnt):
    """화면에 들어갈 데이터의 마지막 방어막(2026-11-16 보안 점검).
    - 속성 없는 서식 태그(<strong> 등)만 남기고 나머지 '<' 는 전각 '＜' 로 바꿔 태그 주입을 막는다.
    - http 로 시작하는 주소 값은 따옴표·꺾쇠·공백을 퍼센트 인코딩해 href 속성 탈출을 막는다.
    cnt 에는 바뀐 개수만 센다(값은 로그에 남기지 않는다)."""
    if isinstance(v, str):
        if v[:8].lower().startswith(("http://", "https://")):
            if any(c in v for c in _URL_BAD):
                cnt[0] += 1
                return "".join(_URL_BAD.get(c, c) for c in v)
            return v
        if "<" not in v:
            return v
        out, last = [], 0
        for m in _TAG_OK.finditer(v):
            seg = v[last:m.start()]
            if "<" in seg:
                cnt[0] += seg.count("<")
            out.append(seg.replace("<", "＜")); out.append(m.group(0)); last = m.end()
        seg = v[last:]
        if "<" in seg:
            cnt[0] += seg.count("<")
        out.append(seg.replace("<", "＜"))
        return "".join(out)
    if isinstance(v, list):
        return [_neutral(x, cnt) for x in v]
    if isinstance(v, dict):
        return {k: _neutral(x, cnt) for k, x in v.items()}
    return v


def _course_pl_public():
    """콘텐츠·매출 탭용 과정별 판매 지표(참고 데이터). 원자료는 비공개 저장소 content_pl/course_pl.json —
    원가·제작비·손익 열은 빼고 매출·판매 수만 싣는다(손익은 관리 탭 '콘텐츠 손익' 칸에서만)."""
    f = __import__("pathlib").Path(__file__).resolve().parent / "_private" / "content_pl" / "course_pl.json"
    if not f.exists():
        return None
    try:
        d = json.loads(f.read_text(encoding="utf-8"))
    except Exception as e:  # noqa: BLE001
        print("과정별 매출 파일 오류:", type(e).__name__)
        return None
    keep = ("n", "cr", "ty", "pass", "rev", "r12", "p12", "paid")
    return {"as_of": d.get("as_of"), "note": d.get("note"), "months": d.get("months"), "window": d.get("window"),
            "courses": [{k: c.get(k) for k in keep if c.get(k) is not None} for c in d.get("courses") or []]}



def _g2b_live_panels(full_live):
    """AI·에듀테크 발주 리스트 탭의 월별 추이·경쟁사 랭킹·반복 발주기관·발주계획 - 매일 수집분으로 다시 계산(예전엔 7월 고정값)."""
    from collections import Counter, defaultdict as dd
    from datetime import date as _d
    A = (full_live or {}).get("analytics") or {}
    bids, specs, wins = A.get("입찰공고") or [], A.get("사전규격") or [], A.get("낙찰정보") or []
    # 월별: 사전규격+입찰공고, 최근 12개월
    mon = Counter((it.get("공고일") or "")[:7] for it in bids + specs if (it.get("공고일") or "")[:7])
    keep = sorted(mon)[-12:]
    monthly = {m: mon[m] for m in keep}
    # 경쟁사: 낙찰 전체 시장
    try:
        wins = an.enrich_win_region(wins, bids)
    except Exception:
        pass
    cnt, amt, regs, rates = Counter(), Counter(), dd(Counter), []
    for w in wins:
        co = w.get("낙찰업체") or ""
        if not co or co == "-":
            continue
        cnt[co] += 1
        amt[co] += w.get("낙찰금액") or 0
        r = w.get("지역") or ""
        if r and r != "전국":
            regs[co][r] += 1
        try:
            v = float(w.get("낙찰율(%)"))
            if 50 <= v <= 110:
                rates.append(v)
        except (TypeError, ValueError):
            pass
    top = [{"company": c, "count": cnt[c], "amount": amt[c], "regions": sorted(regs[c])[:6]} for c in sorted(cnt, key=lambda c: -amt[c])[:15]]
    comp = {"top": top, "total_wins": sum(cnt.values()), "unique_companies": len(cnt),
            "avg_rate": round(sum(rates) / len(rates), 1) if rates else None}
    # 반복 발주기관: 올해 입찰공고 2건 이상
    yr = str(_d.today().year)
    oc, oa = Counter(), Counter()
    for it in bids:
        if (it.get("공고일") or "").startswith(yr):
            o = it.get("발주기관") or ""
            if o:
                oc[o] += 1
                oa[o] += it.get("예산") or 0
    rep = [{"org": o, "count": oc[o], "amount": oa[o]} for o in sorted(oc, key=lambda o: (-oc[o], -oa[o])) if oc[o] >= 2][:20]
    plan = [{k: r.get(k) for k in ("지역", "공고명", "발주기관", "예산", "계약방법", "발주예정월")} for r in (full_live or {}).get("발주계획_오늘스냅샷") or []]
    plan = sorted(plan, key=lambda r: -(r.get("예산") or 0))[:40]
    asof = (full_live or {}).get("generated_at", "")[:10]
    return {"trend": {"monthly": monthly, "repeaters": rep, "asof": asof}, "comp": comp, "plan": plan, "asof": asof}


def _brand_trend():
    """경쟁사 브랜드 검색 관심도 - 주 1회 수집본(history) 우선, 없으면 예전 참고 스냅샷"""
    NOTE = "검색 관심도 상대값(0~100, 4개사 통합 기준). 아이스크림은 브랜드명이 일반명사와 겹쳐 복합 검색어로 재므로 낮게 나올 수 있습니다 — 회사 간 절대값보다 각 사 추이로 해석하세요."
    try:
        b = (load("history/teacher_interest_trends.json") or {}).get("brand") or {}
        if b.get("companies"):
            return {"captured_date": b.get("captured_date"), "companies": b["companies"], "note": NOTE, "weekly": True}
    except Exception:
        pass
    try:
        d = load("static_data/brand_search_2026-08.json")
        return {"captured_date": d.get("captured_date"), "companies": d.get("companies") or {}, "note": NOTE, "weekly": False}
    except Exception:
        return {}


def _ext_links():
    """탭 줄 바깥 링크(별도 페이지) - 비공개 저장소 _private/config/links.json 또는 환경변수에서만 읽는다(공개 저장소에 주소 없음).
    값은 출력하지 않고 설정 여부만 로그에 남긴다."""
    d = {}
    f = __import__("pathlib").Path(__file__).resolve().parent / "_private" / "config" / "links.json"
    if f.exists():
        try:
            d = {k: v for k, v in json.loads(f.read_text(encoding="utf-8")).items() if not k.startswith("_")}
        except Exception as e:  # noqa: BLE001
            print("바깥 링크 파일 오류:", type(e).__name__)
    if os.environ.get("REPORT_AUTO_URL", "").strip():
        d["report_auto"] = os.environ["REPORT_AUTO_URL"].strip()
    d = {k: v.strip() for k, v in d.items() if isinstance(v, str) and v.strip().startswith("https://claude.ai/")}
    print("바깥 링크:", ", ".join(sorted(d)) or "미설정")
    return d


def _eco_courses():
    """교사 생태계 ① 실측: 경쟁사·자사 연수 강좌 목록(공개 수집)에서 학점·가격·분야·연수 주제 분포."""
    import re as _re
    import statistics as st
    import training_topics as tt
    c = load("history/competitor_course_catalog.json")
    out = {"captured": c.get("captured_date"), "companies": {}}
    for co, v in (c.get("companies") or {}).items():
        rows = v.get("courses") or []
        bk, cat, top, per, norm = {}, {}, {}, [], []
        for r in rows:
            if (r.get("title") or "") in ("상세보기", "") and r.get("context"):  # 목록 글자에서 차시·가격·제목 복원(아이스크림 형식)
                cx = r["context"]
                ch = _re.search(r"(\d+)\s?차시", cx)
                won = [int(x.replace(",", "")) for x in _re.findall(r"([\d,]{4,})\s?원", cx)]
                k = int(ch.group(1)) // 15 if ch else 0
                r = dict(r, credit=(f"{k}학점, {ch.group(1)}차시" if k else (f"{ch.group(1)}차시" if ch else "")), price=(won[0] if won else None),
                         title=_re.sub(r"미리보기|상세보기|\d+\s?차시|신규|할인중|마감임박|인기|\d+%|[\d,]{4,}\s?원", " ", cx).strip())
            norm.append(r)
            m = _re.search(r"(\d)\s?학점", r.get("credit") or "")
            b = f"{m.group(1)}학점" if m else ("모듈·15차시 미만" if (r.get("credit") or "").strip() else "표기 없음")
            bk.setdefault(b, []).append(r.get("price") or 0)
            if m and r.get("price"):
                per.append(r["price"] / int(m.group(1)))
            cat[r.get("category") or "기타"] = cat.get(r.get("category") or "기타", 0) + 1
            for t in tt.classify_topics(r.get("title") or ""):
                top[t] = top.get(t, 0) + 1
        pr = [r.get("price") for r in norm if r.get("price")]
        out["companies"][co] = {
            "n": len(rows), "priced": len(pr), "free": sum(1 for r in norm if r.get("price") == 0),
            "med": int(st.median(pr)) if pr else None, "per_credit": int(st.median(per)) if per else None,
            "credit": sorted([[k, len(v), int(st.median([x for x in v if x])) if any(v) else None] for k, v in bk.items()], key=lambda x: -x[1]),
            "cat": sorted(cat.items(), key=lambda x: -x[1])[:8], "topics": top}
    out["topic_names"] = {t[0]: t[1] for t in tt.TOPICS}
    out["strength"] = sorted(tt.STRENGTH)
    return out


def _teacher_eco():
    """교사 생태계 비교: 정리표(static_data) + 주간 수집(공개 집계). 이름 없음."""
    if not os.path.exists("static_data/teacher_ecosystem.json"):
        return None
    d = load("static_data/teacher_ecosystem.json")
    if os.path.exists("history/teacher_ecosystem.json"):
        c = load("history/teacher_ecosystem.json")
        d["crawl"] = {"generated": c.get("generated"), "events": c.get("events") or [], "services": [
            {k: r.get(k) for k in ("co", "svc", "url", "ok", "title", "nav", "features", "n_people", "subs")} for r in c.get("services", [])]}
        import re as _re
        pr = _re.compile(r"쌤|선생|교사|강사|작가|교수|박사|[가-힣]{2,4}\s?(TV|tv)\b|@")
        pub = lambda xs: [x for x in (xs or []) if not pr.search(x)]
        for r in d["crawl"]["services"]:
            r["subs"] = [{"t": x.get("t"), "url": x.get("url"), "heads": pub(x.get("heads"))[:12]} for x in (r.get("subs") or [])]
            r["nav"] = pub(r.get("nav"))[:30]
    d["courses"] = _safe(_eco_courses, "교사 생태계 연수 실측")
    d["scores"] = load("history/teacher_eco_scores.json") if os.path.exists("history/teacher_eco_scores.json") else {}
    d["tasks"] = load("static_data/eco_tasks.json") if os.path.exists("static_data/eco_tasks.json") else []
    if os.path.exists("history/teacher_eco_changes.jsonl"):
        d["changes"] = [json.loads(x) for x in open("history/teacher_eco_changes.jsonl", encoding="utf-8").read().splitlines() if x.strip()][-8:][::-1]
    if os.path.exists("history/opinion_radar.json"):
        o = load("history/opinion_radar.json")
        d["opinion"] = {"generated": o.get("generated"), "mode": o.get("mode"), "platforms": o.get("platforms") or {}, "phrase_kind": o.get("phrase_kind") or {}}
    import training_topics as _tt
    from datetime import date as _date, timedelta as _td
    if os.path.exists("history/teacher_creator_trends.json"):
        y = (load("history/teacher_creator_trends.json").get("youtube") or {})
        cut = ((_date.fromisoformat(y["captured_date"]) if y.get("captured_date") else _date.today()) - _td(30)).isoformat()
        chs = []
        for c in (y.get("channels") or []):
            txt = " ".join([c.get("title") or ""] + [v.get("t") or "" for v in (c.get("recent") or [])])
            chs.append({"title": c.get("title"), "subs": c.get("subs"), "videos": c.get("videos"),
                        "recent30": sum(1 for v in (c.get("recent") or []) if (v.get("d") or "") >= cut), "topics": sorted(set(_tt.classify_topics(txt)))})
        d["creators"] = {"captured": y.get("captured_date"), "channels": chs}
    # B1: 경쟁사 라이브·강연 일정(주간 수집 + 공개 보도 기준 정리분) -> 주제 분류
    evs = list(d.get("events") or []) + list((d.get("crawl") or {}).get("events") or [])
    seen, ev2 = set(), []
    for e in evs:
        k = (e.get("d"), (e.get("t") or "")[:30])
        if k in seen or not e.get("d"):
            continue
        seen.add(k)
        ev2.append({**e, "topics": _tt.classify_topics(e.get("t") or "")})
    d["events"] = sorted(ev2, key=lambda e: e["d"])
    # B5: 한 축의 과제가 모두 '완료'면 비상 그 축을 ◐ -> ● 로 올린다
    us = next((c for c in d.get("companies", []) if c.get("us")), None)
    bumped = []
    if us:
        for ax in {t.get("axis") for t in d.get("tasks") or []}:
            ts = [t for t in d["tasks"] if t.get("axis") == ax]
            if ts and all(t.get("status") == "완료" for t in ts) and us["m"].get(ax) == "△":
                us["m"][ax] = "O"
                bumped.append(ax)
    d["bumped"] = bumped
    print("교사 생태계:", len(d.get("companies", [])), "곳", "· 수집 " + str(d["crawl"]["generated"]) if d.get("crawl") else "· 수집 전")
    return d


def _teacher_eco_people():
    """경쟁사 강사 이름 후보(암호문) 복호화 - 로그인 뒤 화면에만. 이름은 로그에 남기지 않는다."""
    p, key = "history/teacher_ecosystem_people.enc.json", os.environ.get("STRATEGY_KEY", "")
    if not os.path.exists(p) or not key:
        print("경쟁사 강사 이름:", "파일 없음" if not os.path.exists(p) else "STRATEGY_KEY 미설정")
        return None
    try:
        import strategy_crypto
        d = strategy_crypto.decrypt(load(p), key)
        print("경쟁사 강사 이름: 복호화 ·", sum(len(v) for v in (d.get("people") or {}).values()), "건")
        return d
    except Exception as e:
        print(f"경쟁사 강사 이름: 복호화 실패({type(e).__name__})")
        return None


def _pdf_strategy():
    """관리 > PDF 전략: 기준 문서 수치(STRATEGY_KEY 복호화) + 학원·여론 집계 -> 관리 비밀번호로 다시 암호화. 내용은 로그에 남기지 않는다."""
    p, key = "static_data/pdf_strategy.enc.json", os.environ.get("STRATEGY_KEY", "")
    if not os.path.exists(p) or not key:
        print("PDF 전략:", "파일 없음" if not os.path.exists(p) else "STRATEGY_KEY 미설정 - 싣지 않음")
        return None
    try:
        import strategy_crypto
        d = strategy_crypto.decrypt(load(p), key)
    except Exception as e:  # noqa: BLE001
        print(f"PDF 전략: 복호화 실패({type(e).__name__})")
        return None
    for k, f in (("academy", "history/academy_stats.json"), ("opinion", "history/opinion_radar.json")):
        if os.path.exists(f):
            try:
                d[k] = load(f)
            except Exception:  # noqa: BLE001
                d[k] = None
    blob = __import__("admin_structure").encrypted_json(d)
    print("PDF 전략:", "관리 비밀번호로 암호화" if blob else "ADMIN_PASSWORD 미설정 - 싣지 않음")
    return blob


def _strength5():
    """CP 강점 5분야 온도계: 분야별 소식 '건수'만(제목·출처 없음)."""
    try:
        import strategy_intel
        return strategy_intel.strength5()
    except Exception as e:  # noqa: BLE001
        print(f"[경고] 강점 온도계 실패: {type(e).__name__}")
        return None


def _cpx():
    """연동 시각화 데이터(숫자 위주, 시도·기간 필터용)."""
    try:
        import cp_viz_data
        return cp_viz_data.build_data()
    except Exception as e:  # noqa: BLE001
        print(f"[경고] 연동 시각화 데이터 실패: {type(e).__name__}")
        return None


def _cpviz():
    """CP 데이터 시각화 확장 7종(사용자 승인 2026-11-21): 패널별 SVG 묶음."""
    try:
        import cp_viz
        out = cp_viz.build_cp() or {}
        try:
            import sales_analysis  # 공고 예보 달력(사실만) + 관심 기관 즐겨찾기 자리 -> 나라장터 종합
            out.setdefault("g2bfull", []).extend(sales_analysis.build_cp())
            import viz_more  # 트리맵 · 17개 시도 미니 격자 · 사건과 함께 보는 공고 흐름
            out["g2bfull"].extend(viz_more.build_cp())
        except Exception as e:  # noqa: BLE001
            print(f"[경고] 영업 분석(CP) 실패: {type(e).__name__}")
        return out
    except Exception as e:  # noqa: BLE001
        print(f"[경고] CP 시각화 실패: {type(e).__name__}")
        return None


def _sammade():
    """B2S·샘몰 '샘메이드 추천·바이브 코딩' — 교원연수 강좌 제목에서 에듀테크·바이브 코딩 언급 수를 배포 때마다 다시 센다."""
    try:
        import re as _re
        d = load("static_data/sammade.json")
        C = load("history/competitor_course_catalog.json") if os.path.exists("history/competitor_course_catalog.json") else {}
        titles = [(c, str(x.get("title") or x.get("t") or "")) for c, v in (C.get("companies") or {}).items()
                  for x in ((v.get("courses") if isinstance(v, dict) else v) or [])]
        for tl in d.get("tools") or []:
            rx = _re.compile(tl.pop("rx"))
            tl["cnt"] = sum(1 for _, t in titles if rx.search(t))
        d["tools"] = sorted([t for t in d.get("tools") or [] if t["cnt"]], key=lambda t: -t["cnt"])
        vb = [c for c, t in titles if "바이브" in t]
        d["courses"] = {"total": len(titles), "asof": C.get("captured_date"), "vibe": len(vb), "vibe_own": sum(1 for c in vb if c == "비바샘연수원")}
        return d
    except Exception as e:  # noqa: BLE001
        print(f"[경고] 샘메이드 실패: {type(e).__name__}")
        return None


def _keymsg():
    """CP 키메시지 띠·이번 주 스토리 데이터(시장 사실 숫자만)."""
    try:
        return __import__("keymsg").build()
    except Exception as e:  # noqa: BLE001
        print(f"[경고] 키메시지 실패: {type(e).__name__}")
        return None


def _searchx():
    """통합검색 확장(통합-3, 2026-11-28): 교육 뉴스(최근 14일 조간 + 뉴스 수집본)·경쟁사 강좌·교사 커뮤니티 글을 검색용으로 압축.
    모두 이미 CP 화면에 보이는 공개 자료. 링크는 https 만."""
    import glob
    ok = lambda u: u if isinstance(u, str) and u.startswith("https://") else ""
    news, seen = [], set()
    for f in sorted(glob.glob("briefings/20*.json"))[-14:]:
        try:
            d = load(f)
        except Exception:  # noqa: BLE001
            continue
        for s in d.get("sections") or []:
            for it in s.get("items") or []:
                ti = re.sub(r"<[^>]+>", "", str(it.get("title") or ""))
                if ti and ti not in seen:
                    seen.add(ti); news.append({"t": ti, "d": d.get("date", ""), "s": s.get("name", ""), "b": re.sub(r"<[^>]+>", "", str(it.get("body") or ""))[:120], "u": ""})
    try:
        r = load("history/edutech_radar.json")
        for it in (r.get("items") or [])[:200]:
            ti = str(it.get("title") or "")
            if ti and ti not in seen:
                seen.add(ti); news.append({"t": ti, "d": str(it.get("date") or "")[:10], "s": str(it.get("source") or "")[:30], "b": "", "u": ok(it.get("orig")) or ok(it.get("url"))})
    except Exception:  # noqa: BLE001
        pass
    courses = []
    try:
        C = load("history/competitor_course_catalog.json")
        for c, v in (C.get("companies") or {}).items():
            for x in ((v.get("courses") if isinstance(v, dict) else v) or [])[:1500]:
                ti = str(x.get("title") or x.get("t") or "")
                if ti:
                    courses.append({"c": c, "t": ti[:90], "k": str(x.get("category") or "")[:20], "u": ok(x.get("url"))})
    except Exception:  # noqa: BLE001
        pass
    comm = []
    try:
        P = __import__("teacher_pulse_view").cp() or {}
        for o in P.get("orgs") or []:
            if o.get("one"):
                comm.append({"o": o["name"], "t": o["one"], "d": P.get("date", ""), "u": ""})
            for l in o.get("links") or []:
                comm.append({"o": o["name"], "t": l["t"], "d": l.get("d") or "", "u": ok(l.get("u")), "k": l.get("k", "")})
    except Exception:  # noqa: BLE001
        pass
    # 통합-4(2026-11-28): 샘몰 상품 근거 - 주제(training_topics id)별 교사 관심 검색 추세·최근 뉴스·경쟁사 몰 상품·커뮤니티 언급
    evid = {}
    try:
        import training_topics as tt
        dl = (load("history/teacher_interest_trends.json") if os.path.exists("history/teacher_interest_trends.json") else {}).get("datalab", {}).get("topics", {})
        mall = []
        if os.path.exists("history/competitor_mall_catalog.json"):
            for m in (load("history/competitor_mall_catalog.json").get("malls") or {}).values():
                for it in (m.get("best") or [])[:200]:
                    mall.append((m.get("name", ""), str(it.get("name") or "")))
        for tid, name, rx, *_ in tt.TOPICS:
            R = re.compile(rx)
            s = [v for _, v in (dl.get(tid) or [])]
            chg = round((sum(s[-4:]) / 4 - sum(s[-8:-4]) / 4) / (sum(s[-8:-4]) / 4) * 100) if len(s) >= 8 and sum(s[-8:-4]) else None
            nw = [x for x in news[:400] if R.search(x["t"])]
            ml = [x for x in mall if R.search(x[1])]
            cm = [x for x in comm if R.search(x["t"])]
            evid[tid] = {"chg": chg, "news": len(nw), "news1": nw[0]["t"][:60] if nw else "", "mall": len(ml),
                         "mall1": f"{ml[0][0]} · {ml[0][1][:40]}" if ml else "", "comm": len(cm)}
    except Exception as e:  # noqa: BLE001
        print(f"[경고] 샘몰 근거 계산 실패: {type(e).__name__}")
    return {"news": sorted(news, key=lambda x: x["d"], reverse=True), "courses": courses, "comm": comm, "evid": evid}


def _morning():
    """CP 텃밭 소식판·우체부용 오늘의 조간 머리기사(공개 지면 내용만)."""
    try:
        f = sorted(__import__("pathlib").Path("briefings").glob("????-??-??.json"))[-1]
        d = json.loads(f.read_text(encoding="utf-8"))
        L = d.get("lead") or {}
        import re as _r
        txt = lambda s: _r.sub(r"\s+", " ", _r.sub(r"<[^>]+>", "", str(s or ""))).strip()
        # 🎧 듣는 조간(약 30~45초): 날짜 · 머리기사 · 리드 · 시사점 2개 (태그 제거한 공개 지면 문장만)
        y, m, dd = (d.get("date") or "0000-00-00").split("-")
        say = [f"{int(m)}월 {int(dd)}일 {d.get('weekday', '')}요일 조간입니다.", txt(L.get("headline")) + ".", txt(L.get("lede"))[:180]]
        for im in (d.get("implications") or [])[:1]:
            say.append(f"{txt(im.get('news'))}. {txt(im.get('impact'))[:90]}")
        say.append("이상 오늘의 조간이었습니다.")
        return {"date": d.get("date"), "kicker": L.get("kicker", ""), "headline": L.get("headline", ""), "say": " ".join(x for x in say if x)}
    except Exception:
        return None


def _newsstand():
    """텃밭 신문소: 가장 최근 조간(공개 지면) 전체 — 머리기사·섹션·시사점만(내부 전략 없음)."""
    f = sorted(__import__("pathlib").Path("briefings").glob("????-??-??.json"))[-1]
    d = json.loads(f.read_text(encoding="utf-8"))
    return {k: d.get(k) for k in ("date", "weekday", "lead", "sections", "implications")}


def _strategy():
    """에듀테크 전략 브리핑 복호화 - 결과 상태만 로그에 남긴다(내용은 출력하지 않음)."""
    import strategy_crypto
    r = strategy_crypto.load_all()
    print(f"전략 브리핑: 파일 {r.get('n_files', 0)}개 · 복호화 {len(r.get('issues') or [])}개 · 실패 {r.get('undecryptable', 0)}개 · {r.get('reason') or '정상'}")
    return r

def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


# ---------- 1) DATA/TOTALS (시장분석) ----------
def build_data_totals(neis_export, full_live):
    school_counts = {r["region"]: r for r in neis_export["school_counts"]}

    # 지역별 나라장터 활동(g2b_notice=입찰공고, g2b_award=낙찰) - 원본 REGION_MAP 기반 guess_region 재사용
    sys.path.insert(0, ".")
    from fetch_g2b_listings import guess_region
    notice_cnt, award_cnt = defaultdict(int), defaultdict(int)
    for it in full_live["analytics"]["입찰공고"]:
        reg = it.get("지역") or guess_region(it.get("발주기관", ""))
        if reg in REGIONS:
            notice_cnt[reg] += 1
    for it in full_live["analytics"]["낙찰정보"]:
        reg = guess_region(it.get("발주기관", ""))
        if reg in REGIONS:
            award_cnt[reg] += 1

    rows = []
    for region in REGIONS:
        s = school_counts.get(region, {})
        notice, award = notice_cnt.get(region, 0), award_cnt.get(region, 0)
        activity = notice + award
        total = s.get("total", 0)
        penetration = round(activity / total * 100, 2) if total else 0
        rows.append({
            "region": region, "office": s.get("office", region),
            "elem": s.get("elem", 0), "middle": s.get("middle", 0), "total": total,
            "strength": region in STRENGTH,
            "g2b_notice": notice, "g2b_award": award, "g2b_active": 0,
            "activity": activity, "penetration": penetration,
            "public": s.get("public", 0), "private": total - s.get("public", 0),
            "public_ratio": s.get("public_ratio", 0),
        })
    pen_values = sorted(r["penetration"] for r in rows)
    median_pen = pen_values[len(pen_values)//2] if pen_values else 0
    for r in rows:
        r["opportunity"] = r["total"] >= 500 and r["penetration"] <= median_pen

    tot_elem = sum(r["elem"] for r in rows)
    tot_mid = sum(r["middle"] for r in rows)
    tot_all = sum(r["total"] for r in rows)
    strength_total = sum(r["total"] for r in rows if r["strength"])
    tot_public = sum(r["public"] for r in rows)
    totals = {
        "elem": tot_elem, "middle": tot_mid, "all": tot_all,
        "strength_total": strength_total,
        "strength_share": round(strength_total/tot_all*100, 1) if tot_all else 0,
        "notice": sum(r["g2b_notice"] for r in rows), "award": sum(r["g2b_award"] for r in rows),
        "median_penetration": median_pen,
        "public": tot_public, "public_ratio": round(tot_public/tot_all*100, 1) if tot_all else 0,
    }
    return rows, totals


# ---------- 2) AI_ROWS (AI·에듀테크) ----------
def matches_ai(title):
    if any(x in title for x in EXCLUDE_ALWAYS):
        return []
    return [k for k in AI_KEYWORDS if k.upper() in title.upper()]


def classify_biz(title):
    if any(k in title for k in ["콘텐츠 개발","콘텐츠개발","인정도서","교재 개발","교재개발","도서 개발"]):
        return "콘텐츠·인정도서 개발"
    if any(k in title for k in ["플랫폼","포털","시스템 구축","시스템구축","솔루션 구축","ISP","정보화전략","고도화","유지보수"]):
        return "플랫폼·시스템 구축"
    if any(k in title for k in ["연수","교원 역량","역량강화","직무연수","위탁교육","교육 위탁","전문가 양성","양성과정"]):
        return "위탁교육 연수"
    if any(k in title for k in ["행사","박람회","경진대회","콘서트","전시"]):
        return "행사·홍보 운영"
    if any(k in title for k in ["연구용역","연구 용역","학술연구"]):
        return "정책·연구 용역"
    return "기타"


def build_ai_rows(full_live):
    sys.path.insert(0, ".")
    from fetch_g2b_listings import guess_region

    def norm(s):
        return "".join((s or "").replace("[사전규격]", "").split())

    RANK = {"낙찰정보": 3, "입찰공고": 2, "사전규격": 1}
    by_key = {}

    def consider(label, it, amount, date_fields):
        kws = matches_ai(it.get("공고명", ""))
        if not kws:
            return
        org = it.get("발주기관") or it.get("낙찰업체", "")
        if "교육청" not in org and "학교" not in org:
            return
        region = it.get("지역") or guess_region(org, it.get("공고명", ""))
        region = region if region in REGIONS else "기타"
        row = {
            "status": label, "title": it.get("공고명"), "org": org, "region": region,
            "amount": amount, "date": next((it.get(f) for f in date_fields if it.get(f)), None),
            "url": it.get("url"), "keywords": kws, "biztype": classify_biz(it.get("공고명", "")),
            "자격": it.get("자격"),
        }
        dkey = (norm(it.get("공고명", "")), org)
        prev = by_key.get(dkey)
        if prev is None or RANK.get(label, 0) > RANK.get(prev["status"], 0):
            by_key[dkey] = row

    for it in full_live["analytics"]["입찰공고"]:
        consider("입찰공고", it, it.get("예산", 0), ["마감일", "공고일"])
    for it in full_live["analytics"]["사전규격"]:
        consider("사전규격", it, it.get("예산", 0), ["마감일", "공고일"])
    for it in full_live["analytics"]["낙찰정보"]:
        amt = it.get("낙찰금액", 0)
        consider("낙찰정보", it, amt, ["개찰일"])

    rows = list(by_key.values())
    rows.sort(key=lambda r: -r["amount"])
    return rows


# ---------- 3) LEADING_* (AI 선도학교) ----------
def build_leading(neis_export, data_rows):
    # 2026 지정 AI 중점학교·AI·디지털 선도학교(시도교육청 공개 명단, ai_schools_2026.py가 엑셀에서 생성).
    # 없으면 예전 한국과학창의재단 2022 코호트(odcloud)로 돌아간다.
    try:
        leading = load("static_data/ai_schools_2026.json")["schools"]
    except FileNotFoundError:
        leading = neis_export.get("leading_schools", [])
    by_region = defaultdict(lambda: {"count": 0, "초": 0, "중": 0, "고": 0, "ai": 0, "dig": 0})
    for r in leading:
        reg = r.get("소속지역")
        by_region[reg]["count"] += 1
        grade = r.get("학교급")
        if grade in ("초", "중", "고"):
            by_region[reg][grade] += 1
        by_region[reg]["ai"] += "AI 중점" in (r.get("사업") or [])
        by_region[reg]["dig"] += "디지털 선도" in (r.get("사업") or [])
    neis_by_region = {r["region"]: r for r in data_rows}
    leading_by_region = []
    for reg, v in by_region.items():
        neis_total = neis_by_region.get(reg, {}).get("total", 0)
        leading_em = v["초"] + v["중"]
        pen = round(leading_em/neis_total*100, 2) if neis_total else 0
        leading_by_region.append({
            "region": reg, "total": v["count"], "elem": v["초"], "middle": v["중"], "high": v["고"],
            "ai": v["ai"], "dig": v["dig"],
            "neis_total_em": neis_total, "penetration_em_pct": pen,
        })
    # 학교알리미 교원·학생 수(schoolinfo_export.py, SCHOOLINFO_KEY 있을 때만)
    try:
        si = load("live/schoolinfo_export.json").get("schools", {})
        by_name = {}
        for v in si.values():
            by_name.setdefault(v["name"], []).append(v)
        for s in leading:
            hits = by_name.get(s.get("학교명")) or []
            if len(hits) == 1:  # 동명 학교가 여러 시도에 있으면 붙이지 않는다(오매칭 방지)
                s["teachers"], s["students"] = hits[0].get("teachers"), hits[0].get("students")
    except FileNotFoundError:
        pass
    score_schools(leading)
    return leading, leading_by_region, leading  # LEADING_ROWS, LEADING_BY_REGION, LEADING_ENRICHED(같은 데이터)


SIDO_SHORT = {"서울특별시": "서울", "부산광역시": "부산", "대구광역시": "대구", "인천광역시": "인천", "광주광역시": "광주",
              "대전광역시": "대전", "울산광역시": "울산", "세종특별자치시": "세종", "경기도": "경기", "강원특별자치도": "강원",
              "강원도": "강원", "충청북도": "충북", "충청남도": "충남", "전북특별자치도": "전북", "전라북도": "전북",
              "전라남도": "전남", "경상북도": "경북", "경상남도": "경남", "제주특별자치도": "제주"}


def score_schools(schools):
    """B2S 영업 우선순위 점수(100). 공개 데이터만 쓴다(자사 영업 기록은 넣지 않음).
      사업 30: 두 사업 겸임 30 / AI 중점 20 / 디지털 선도 15  (AI 예산이 학교로 내려가는 사업일수록 높게)
      AI 중점 유형 15: 선도형 15 / 중심형 10 / 문화확산형·기타 5
      강점 권역 20: 자사 강점 10개 시도
      학교장터 구매력 20: 2025 시도별 학교 1곳당 학교장터 구매액(최대 시도 대비)
      연락 가능 10: 대표전화 확보 / 고교 5: 고교학점제·AI 선택과목으로 교원 연수 수요가 큰 학교급"""
    try:
        sc = load("static_data/school_contract_national_2025.json")
        per = {SIDO_SHORT.get(r["sido"], r["sido"]): r["amt"] / r["n"] for r in sc.get("by_sido", []) if r.get("n")}
    except FileNotFoundError:
        per = {}
    top = max(per.values() or [1])
    for s in schools:
        progs = s.get("사업") or []
        parts = {}
        parts["사업"] = 30 if s.get("겸임") else (20 if "AI 중점" in progs else 15)
        t = s.get("ai_type") or ""
        parts["유형"] = 15 if t.startswith("선도형") else 10 if t.startswith("중심형") else 5 if "AI 중점" in progs else 0
        parts["강점권역"] = 20 if s.get("소속지역") in STRENGTH else 0
        parts["구매력"] = round(20 * per.get(s.get("소속지역"), 0) / top)
        parts["연락"] = 10 if s.get("tel") else 0
        parts["학교급"] = 5 if s.get("학교급") == "고" else 0
        s["score"] = sum(parts.values())
        s["score_parts"] = parts


# ---------- 4) PIPE (영업파이프라인, 기회점수 포함) ----------
def build_pipe(pipeline_export, g2b_full, data_rows):
    market_by_region = {r["지역"]: r for r in g2b_full["region"]}
    neis_by_region = {r["region"]: r for r in data_rows}
    own_by_region = pipeline_export.get("byRegion", {})

    combined = []
    for region in REGIONS:
        own = own_by_region.get(region, {"count": 0, "amount": 0})
        mkt = market_by_region.get(region, {"건수": 0, "예산": 0})
        school = neis_by_region.get(region, {"total": 0})
        no_market = mkt.get("건수", 0) == 0
        share = round(own["count"]/mkt["건수"]*100, 1) if mkt.get("건수") else None
        combined.append({
            "region": region, "own_count": own["count"], "own_amount": own["amount"],
            "market_count": mkt.get("건수", 0), "market_amount": mkt.get("예산", 0),
            "school_total": school.get("total", 0), "share_pct": share, "no_market_data": no_market,
            "strength": region in STRENGTH,
        })
    max_school = max((c["school_total"] for c in combined), default=1) or 1
    max_market = max((c["market_amount"] for c in combined), default=1) or 1
    for c in combined:
        school_norm = c["school_total"]/max_school*100
        market_norm = c["market_amount"]/max_market*100
        pen_norm = min(c["share_pct"], 100) if c["share_pct"] is not None else 0
        c["opportunity_score"] = round(school_norm*0.35 + market_norm*0.35 + (100-pen_norm)*0.30, 1)

    return {
        "records": pipeline_export.get("records", []),
        "kpi": {
            "total": pipeline_export.get("kpi", {}).get("total", 0),
            "totalTarget": pipeline_export.get("kpi", {}).get("totalTarget", 0),
            "totalBilled": 0, "avgRate": 0,
            "byStatus": pipeline_export.get("kpi", {}).get("byStatus", {}),
            "byContract": pipeline_export.get("kpi", {}).get("byContract", {}),
        },
        "byRegion": combined,
        "byRep": pipeline_export.get("byRep", {}),
        "byField": pipeline_export.get("byField", {}),
        "byMonth": pipeline_export.get("byMonth", {}),
        "source": pipeline_export.get("source", {}),
    }


def build_missed_opportunities(ai_rows, pipeline_records, top_n=30):
    """AI·에듀테크 관련 낙찰 건 중 발주기관이 자사 파이프라인에 전혀 없는 건.
    기관명 문자열 매칭만 쓴다(공고명은 우리 내부 파이프라인 명명과 달라 매칭 불가) -
    "그 기관과의 접점이 시트에 전혀 없다"는 약한 신호일 뿐, 확정적 판단이 아니다."""
    known_orgs = {r.get("org", "").strip() for r in pipeline_records if r.get("org")}
    missed = [
        r for r in ai_rows
        if r.get("status") == "낙찰정보" and r.get("org", "").strip() and r["org"].strip() not in known_orgs
    ]
    missed.sort(key=lambda r: r.get("date") or "", reverse=True)
    return [
        {"title": r.get("title"), "org": r.get("org"), "region": r.get("region"),
         "amount": r.get("amount"), "date": r.get("date"), "url": r.get("url")}
        for r in missed[:top_n]
    ]


def build_new_courses(days=180):
    """경쟁사 연수원 신규 강좌(competitor_course_catalog_scrape.py가 주 1회 누적).
    이벤트가 아니라 강좌 카탈로그에 새로 올라온 연수과정만 담는다."""
    from datetime import date, timedelta
    try:
        catalog = load("history/competitor_course_catalog.json")
    except FileNotFoundError:
        catalog = {"captured_date": "", "companies": {}}
    rows = []
    try:
        with open("history/competitor_new_courses.jsonl", encoding="utf-8") as f:
            rows = [json.loads(l) for l in f if l.strip()]
    except FileNotFoundError:
        pass
    cutoff = (date.today() - timedelta(days=days)).isoformat()
    rows = sorted((r for r in rows if (r.get("first_seen") or "") >= cutoff),
                  key=lambda r: (r.get("first_seen") or "", r.get("company") or ""), reverse=True)

    # 전체 강좌 목록(현재 카탈로그). 저장된 title이 옛 파서 결과일 수 있어 원문(context)으로
    # 다시 파싱한다. 대시보드 용량을 위해 context 자체는 싣지 않는다.
    from catalog_field_parser import parse_fields
    courses = {}
    for name, c in catalog.get("companies", {}).items():
        out, seen = [], set()
        for it in c.get("courses", []):
            if not it.get("url") or it["url"] in seen:
                continue
            seen.add(it["url"])
            f = parse_fields(name, it.get("title") or "", it.get("context") or "")
            if f.get("title") == (it.get("title") or ""):  # 파싱 실패 시 저장값 유지
                f = {k: it.get(k) for k in ("title", "category", "credit", "price", "orig_price")}
            if (f.get("title") or "").strip() in ("", "상세보기", "미리보기"):
                continue  # 버튼 문구가 제목으로 잡힌 카드(파싱 실패) - 목록에서 제외
            out.append({**f, "url": it["url"]})
        courses[name] = out
    return {
        "captured_date": catalog.get("captured_date"),
        "window_days": days,
        "catalog_counts": {n: len(v) for n, v in courses.items()},
        "courses": courses,
        "rows": rows,
    }


def _daily(n=45):
    """경영 종합 KPI 추이용 history/daily_stats.jsonl 최근 n일(숫자 지표만)"""
    keys = ("date", "g2b_total_detail", "ai_rows_count", "ai_rows_amount_sum", "own_pipeline_total", "own_pipeline_target")
    try:
        rows = [json.loads(l) for l in open("history/daily_stats.jsonl", encoding="utf-8") if l.strip()]
    except FileNotFoundError:
        return []
    return [{k: r.get(k) for k in keys} for r in rows[-n:]]


def _rev26():
    """콘텐츠·매출 탭용 2026 연간 예상(채널 4개 합계만). 경영계획 시크릿이 없으면 None — '27 계획은 싣지 않는다(관리 탭 전용)."""
    try:
        import plan2027
        plan = plan2027.load_plan()
        if not plan:
            return None
        return {k: v["prev"] for k, v in plan2027.chan(plan).items()}
    except Exception as e:
        print(f"[경고] REV26 실패: {str(e)[:100]}")
        return None


def _sheets_ops():
    """sheets_ops.py 결과 + 결과보고 초안(report_drafts.py)"""
    try:
        d = load("live/sheets_ops.json")
    except FileNotFoundError:
        d = {"available": False}
    try:
        d["reports"] = load("live/report_drafts.json")
    except FileNotFoundError:
        d["reports"] = None
    return d



def _ph_key():
    """대시보드 사용 분석 키(POSTHOG_KEY, 공개 쓰기 전용 프로젝트 키) - 형식 검사 후에만 화면에 넣는다. 로그에는 설정 여부만."""
    import os
    import re as _re
    k = os.environ.get("POSTHOG_KEY", "").strip()
    ok = bool(_re.fullmatch(r"phc_[A-Za-z0-9]{20,}", k))
    print("사용 분석(PostHog):", "설정됨" if ok else ("형식 오류" if k else "미설정"))
    return k if ok else None

def strip_dev_comments(html):
    """배포본에서 개발 주석을 걷어낸다(제작·수집 방식 비노출, CLAUDE.md '방법론 비노출').
    데이터 치환 전 템플릿에만 적용. 안전하게 '줄 전체가 주석'인 경우만 지운다:
    HTML <!-- --> (조건부 주석 제외), 줄 첫머리에서 시작하는 /* ... */ 블록, 줄 전체 // 주석."""
    import re as _re
    html = _re.sub(r"<!--(?!\[)(?!__)(?:(?!-->).)*-->", "", html, flags=_re.S)
    html = _re.sub(r"(?m)^[ \t]*/\*(?:(?!\*/).)*\*/[ \t]*$\n?", "", html, flags=_re.S)
    html = _re.sub(r"(?m)^[ \t]*//(?!/).*$\n?", "", html)
    html = _re.sub(r"""(?m)([;,{}\)\]])[ \t]+// [^\n`'"]*$""", r"\1", html)   # 코드 뒤 꼬리 주석(따옴표 없는 것만)
    return html


def main():
    template_path = sys.argv[1] if len(sys.argv) > 1 else "dashboard_template.html"
    out_path = sys.argv[2] if len(sys.argv) > 2 else "live/neis_dashboard_full.html"

    full_live = load("live/full_live.json")
    neis_export = load("live/neis_full_export.json")
    g2b_full = load("live/g2b_full_export.json")
    pipeline_export = load("live/own_pipeline_export.json")
    try:
        kosis_finance = load("live/kosis_edu_finance.json")
    except FileNotFoundError:
        kosis_finance = {"regions": [], "note": ""}
    try:
        competitor_g2b = load("live/competitor_g2b_export.json")
    except FileNotFoundError:
        competitor_g2b = {"competitor_totals": {}, "all_competitors": [], "region_matrix": [], "theme_matrix": [], "records": []}
    try:
        competitor_content = load("live/competitor_content_export.json")
    except FileNotFoundError:
        competitor_content = {"captured_date": "", "companies": {}}
    try:
        competitor_finance = load("live/competitor_finance_export.json")
    except FileNotFoundError:
        competitor_finance = {"data_source": "", "note": "", "companies": {}}
    new_courses = build_new_courses()
    import content_gap
    competitor_training = {
        "g2b": competitor_g2b, "content": competitor_content, "finance": competitor_finance,
        "new_courses": new_courses,
        # 3사 공통 분류 갭·주제 공백 백로그·신규 출시 추이(강좌 행에 'std' 분류도 채워 넣는다)
        "content_gap": content_gap.build(new_courses["courses"], new_courses["rows"], "비바샘연수원"),
        # 아이스크림·티처빌 결합상품(연수+도서·교구·이용권·상품)
        "bundles": __import__("bundle_products").build(),
        # 교사몰(티처몰) 카테고리·베스트·신상품·세트 + 자사 과정 ↔ 인기 상품 짝짓기
        "mall": __import__("mall_trends").build(new_courses["courses"].get("비바샘연수원", [])),
        # 유튜브 교사 크리에이터 트렌드(주제 열기 vs 자사 과정 수)
        "teacher_trends": __import__("teacher_trends_view").build(new_courses["courses"].get("비바샘연수원", [])),
    }

    # 3사 가격·할인·연수+상품 SET 현황(CP '경쟁사' 탭 원자료 - 해석은 관리 탭)
    try:
        competitor_training["pricing"] = __import__("growth_alerts").price_raw()
    except Exception as e:  # noqa: BLE001
        print(f"[경고] 가격 현황 실패: {type(e).__name__}")
    # 테마별 교사몰 상품 지도(CP 원자료 - 점수·추천 없음. 해석은 관리 탭 '샘몰 SET 후보')
    try:
        competitor_training["mall"]["themes"] = __import__("samall_set").theme_map()
    except Exception as e:  # noqa: BLE001 - 한 칸 오류가 전체를 막지 않게
        print(f"[경고] 테마별 상품 지도 실패: {type(e).__name__}")
    # 샘몰 협력사 우선 협의 리스트(티처몰 입점사 × 인기 상품 판매자/제조자, B2S·샘몰 기획 탭)
    competitor_training["partners"] = __import__("samall_partners").build(
        new_courses["courses"].get("비바샘연수원", []), trends=competitor_training.get("teacher_trends"))
    # 3사 개인정보처리방침 속 협력사(처리위탁 수탁사·제3자 제공처, 경쟁사 탭 '3사 전체 강좌' 아래)
    competitor_training["policy_partners"] = __import__("policy_partners_view").build()

    # 입찰공고 최근 12개월 -> 초·중·고 연수 주제 수요와 2027 개발 추천(나라장터 종합 탭)
    import training_topics
    training_topic_data = training_topics.build_from_files(new_courses["courses"], "비바샘연수원", full_live)
    # 교사 트렌드 2027: 위 신호들을 연수 주제 단위로 합친 점수·성숙도·키워드(AI 작명은 캐시)
    trend2027 = __import__("teacher_trend2027").build(training_topic_data, competitor_training.get("teacher_trends"),
                                                       competitor_training.get("mall"))

    # 비상 강점 분야(진로진학·인문독서·한국사·과학·수학): 샘몰 상품화 우선순위 + 채택 학교 전환 규칙
    strength = _safe(lambda: __import__("strength_view").build(training_topic_data, competitor_training.get("mall")), "비상 강점 분야")
    # B2S 학교 타깃 레이더 + 샘몰 상품 기획 보드(B2S·샘몰 기획 탭) - 위 데이터 재조합, API 호출 없음
    import b2s_board
    b2s = b2s_board.build(full_live, new_courses["courses"], new_courses["rows"], training_topic_data, "비바샘연수원")

    data_rows, totals = build_data_totals(neis_export, full_live)
    ai_rows = build_ai_rows(full_live)
    leading_rows, leading_by_region, leading_enriched = build_leading(neis_export, data_rows)
    try:
        ai_brief = load("live/ai_insights.json")
    except FileNotFoundError:
        ai_brief = None
    try:
        ai_drafts = load("live/ai_drafts.json")
    except FileNotFoundError:
        ai_drafts = {}
    rfp = {"items": [], "total": 0, "skipped": 0}
    if os.path.exists("history/rfp_analysis.jsonl"):
        _rows = [json.loads(l) for l in open("history/rfp_analysis.jsonl", encoding="utf-8") if l.strip()]
        import bid_fit, rfp_analysis
        _ok, _seen = [], set()
        try:  # 예전 분석 결과에는 마감일이 없으니 입찰 누적 기록에서 채운다
            _bids = __import__("training_topics").load_history()
            for r in _rows:
                if not r.get("c") and (_bids.get(r["k"]) or {}).get("c"):
                    r["c"] = _bids[r["k"]]["c"]
        except Exception as e:  # noqa: BLE001
            print(f"[경고] 입찰 마감일 보강 실패: {type(e).__name__}")
        _closed = 0
        for r in sorted([r for r in _rows if r.get("ai") and rfp_analysis.relevant(r)], key=lambda r: r["d"], reverse=True):
            r["close"], r["close_est"] = rfp_analysis.close_date(r)
            if not rfp_analysis.is_open(r):  # 마감 지난 공고는 목록에서 뺀다(같은 내용이 계속 남지 않게)
                _closed += 1
                continue
            nt = rfp_analysis.norm_title(r["t"])
            if nt in _seen:  # 재공고는 최신 한 건만
                continue
            _seen.add(nt)
            _ok.append({**r, "fit": bid_fit.judge(r["ai"])})
        try:
            _ctx = bid_fit.go_context()
            for r in _ok:
                r["go"] = bid_fit.go_score(r, r["fit"], _ctx)
        except Exception as e:
            print(f"[경고] 참여 권장 점수 실패: {type(e).__name__}: {str(e)[:100]}")
        _prof = bid_fit.load_profile()
        _ok.sort(key=lambda r: r["close"])  # 마감 임박 순
        rfp = {"items": _ok[:30], "total": len(_ok), "closed": _closed, "skipped": sum(1 for r in _rows if not r.get("ai")),
               "profile": {k: _prof[k] for k in ("name", "hq_region", "company_size", "industry_codes")}}
    import b2s_demand
    b2s_market = b2s_demand.build()
    if b2s_market.get("available"):
        b2s_demand.write_csv("live/b2s_schools.csv")
    try:
        banner_market = load("live/banner_market.json")
    except FileNotFoundError:
        banner_market = {"available": False}
    try:
        pipe_comms = load("live/pipeline_comms.json")
    except FileNotFoundError:
        pipe_comms = {"available": False}
    try:
        tour = load("live/tour_venues.json")
    except FileNotFoundError:
        tour = {"regions": {}}
    try:
        weather = load("live/weather.json")
    except FileNotFoundError:
        weather = {"cities": []}
    import early_warning
    cov = {t["id"]: t["coverage"] for t in training_topic_data.get("topics", [])}
    early = early_warning.build(full_live, cov)
    try:
        contracts = load("live/competitor_contract_export.json")
    except FileNotFoundError:
        contracts = {"status": "아직 수집 전", "competitors": [], "records": []}
    try:
        _ai = load("static_data/ai_schools_2026.json")
        ai_school_status = {k: _ai[k] for k in ("source", "captured", "xlsx", "status")}
    except FileNotFoundError:
        ai_school_status = {"status": []}
    pipe = build_pipe(pipeline_export, g2b_full, data_rows)
    import exec_summary
    exec_data = exec_summary.build(full_live=full_live, topics=training_topic_data, contracts=contracts, banner=banner_market,
                                   pipe=pipe, comms=pipe_comms, b2s_market=b2s_market, rfp=rfp, early=early,
                                   leading_n=len(leading_rows), new_courses=new_courses.get("rows"), tour=tour,
                                   weather=weather, ai_brief=ai_brief)
    with open("live/_exec_inputs.json", "w", encoding="utf-8") as f:
        json.dump(exec_data, f, ensure_ascii=False)
    try:
        exec_data["story"] = load("live/exec_story.json")
    except FileNotFoundError:
        exec_data["story"] = None
    # B2G영업 고도화: 예산 여력(A)·모집 경보(C)·재계약 캘린더(E)·집합연수 운영 지원(F) - ops_insights.py
    import ops_insights
    _c, _fin, _sch, _ven, _wx = ops_insights.load_inputs()
    ops = ops_insights.build(pipeline_export.get("records", []), _c, _fin, _sch, tour if tour.get("regions") else _ven, weather)
    try:
        _copy = load("live/recruit_copy.json")
        for it in (ops.get("recruit") or {}).get("items", []):
            if it["course"] in _copy.get("items", {}):
                it["copy"] = _copy["items"][it["course"]]
        ops["recruit"]["copy_date"] = _copy.get("date")
    except (FileNotFoundError, KeyError, TypeError):
        pass
    pipe["missed_opportunities"] = build_missed_opportunities(ai_rows, pipeline_export.get("records", []))

    # ---------- 5) BETA (경쟁사 트렌드 + 파이프라인 모멘텀 + 낙찰가 추정 + 추세 예측, 전부 "베타" 표시) ----------
    win_a = an.enrich_win_region(full_live["analytics"]["낙찰정보"], full_live["analytics"]["입찰공고"])
    beta = bf.build_beta(win_a, pipeline_export.get("records", []), open_bids=full_live["analytics"]["입찰공고"])

    # ---------- 대표 전용(관리 비밀번호 암호문 안에만): 경영 종합 · AI 해석·초안 · 경쟁사 변화 감지 ----------
    # 직원 화면(대시보드 비밀번호)에는 싣지 않는다 - 화면만 숨기면 페이지 소스로 보이므로 데이터 자체를 뺀다.
    sheets_ops = _sheets_ops()
    recruit_copy = {}
    for it in (ops.get("recruit") or {}).get("items", []):
        if it.get("copy"):
            recruit_copy[it["course"]] = it.pop("copy")
    copy_date = (ops.get("recruit") or {}).pop("copy_date", None)
    try:
        comp_watch = __import__("competitor_watch").build()
    except Exception as e:
        print(f"[경고] 경쟁사 변화 감지 실패: {str(e)[:120]}")
        comp_watch = None
    owner = {"exec": exec_data, "daily": _daily(), "ai_brief": ai_brief, "ai_drafts": ai_drafts,
             "reports": sheets_ops.pop("reports", None), "recruit_copy": recruit_copy, "copy_date": copy_date,
             "comp": comp_watch}
    owner_blob = __import__("admin_structure").encrypted_json(owner)
    # 경영 브리프 팩(exec_pack.py → 비공개 저장소)용 원본. live/ 는 gitignore 이고 사이트에는 복사하지 않는다.
    try:
        os.makedirs("live", exist_ok=True)
        with open("live/owner_pack.json", "w", encoding="utf-8") as f:
            json.dump(owner, f, ensure_ascii=False, default=str)
    except Exception as e:
        print(f"[경고] owner_pack 저장 실패: {str(e)[:120]}")

    html = strip_dev_comments(open(template_path, encoding="utf-8").read())
    html = html.replace("__URL_GUARD__", open("static_data/url_guard.js", encoding="utf-8").read(), 1)
    subs = {
        "__DATA_JSON__": data_rows, "__TOTALS_JSON__": totals, "__AI_ROWS_JSON__": ai_rows,
        "__LEADING_ROWS_JSON__": leading_rows, "__LEADING_BY_REGION_JSON__": leading_by_region,
"__G2B_FULL_JSON__": g2b_full, "__PIPE_JSON__": pipe,
        "__BETA_JSON__": beta, "__KOSIS_FINANCE_JSON__": kosis_finance,
        "__COMPETITOR_TRAINING_JSON__": competitor_training,
        "__TRAINING_TOPICS_JSON__": training_topic_data,
        "__OPEN_BIDS_JSON__": _safe(lambda: [{k: b.get(k, "") for k in ("t", "o", "r", "c", "a", "u")} for b in __import__("flow_view").open_bids(__import__("flow_view").kst_today())], "마감 전 공고") or [],
        "__TREND2027_JSON__": json.loads(json.dumps(trend2027, ensure_ascii=False).replace('"http://', '"https://')),  # 바깥 링크는 https 만
        # 07:00 에듀테크 전략 브리핑(저장소에는 암호문만, STRATEGY_KEY 로 여기서만 복호화)
        "__STRATEGY_JSON__": _strategy(),
        "__STRENGTH5_JSON__": _strength5(), "__CPX_JSON__": _cpx(), "__KEYMSG_JSON__": _keymsg(), "__SAMMADE_JSON__": _sammade(), "__MEMBER_JSON__": _safe(lambda: __import__("member_view").cp(), "회원 분석"), "__BUDGET27_JSON__": _safe(lambda: __import__("budget_view").cp(), "2027 교육부 예산"), "__ORGWATCH_JSON__": _safe(lambda: __import__("teacher_org_view").cp(), "교사단체 분석"), "__PULSE_JSON__": _safe(lambda: __import__("teacher_pulse_view").cp(), "교사 커뮤니티 동향"), "__SAMALL_TREND_JSON__": load("static_data/samall_trend.json") if os.path.exists("static_data/samall_trend.json") else None, "__MORNING_JSON__": _morning(), "__NEWSSTAND_JSON__": _safe(_newsstand, "텃밭 신문소"), "__SEARCHX_JSON__": _safe(_searchx, "통합검색 확장"),
        "__GG_B2S_JSON__": load("history/gg_b2s.json") if os.path.exists("history/gg_b2s.json") else None,  # B2S 경기 시군
        "__NEIS_SCHED_JSON__": load("history/neis_schedule.json") if os.path.exists("history/neis_schedule.json") else None,  # B2S 학사일정
        "__POOL_URL_JSON__": _pool_url(),  # 강사풀 링크(시크릿)
        "__STRENGTH_JSON__": strength,  # 비상 강점 분야(분야 단위 집계만 - 학교 정보 없음)
        "__BUDGET_CAL_JSON__": _safe(lambda: __import__("budget_calendar").build(), "교육청 예산 캘린더"),  # 공개 기사 제목·발주 집계
        "__BUNDLE_SIM_JSON__": _safe(lambda: __import__("bundle_sim").build(strength), "묶음 가격 시뮬레이터"),  # 공개 강좌 가격
        "__PDF_JSON__": _pdf_strategy(),  # 관리 > PDF 전략(관리 비밀번호 암호문)
        "__EXT_LINKS_JSON__": _ext_links(),  # 결과보고 등 바깥 링크(비공개 저장소)
        "__BOOT_LOGO_JSON__": ("data:image/png;base64," + __import__("base64").b64encode(open("static_data/brand/visang_logo.png", "rb").read()).decode()
                               if os.path.exists("static_data/brand/visang_logo.png") else ""),  # 여는 중 화면(비상 로고)
        "__TEACHER_GROUPS_JSON__": load("static_data/teacher_groups.json") if os.path.exists("static_data/teacher_groups.json") else None,  # 교사단체(공개 집계)
        "__GROUP_NEWS_JSON__": json.loads(json.dumps(load("history/teacher_group_news.json"), ensure_ascii=False).replace('"http://', '"https://')) if os.path.exists("history/teacher_group_news.json") else None,  # 교사단체 소식
        "__POOL_PEOPLE_JSON__": _pool_people(),
        "__TEACHER_ECO_JSON__": _teacher_eco(),  # 교사 생태계 비교(공개 정리표·집계)
        "__TEACHER_ECO_PEOPLE_JSON__": _teacher_eco_people(),  # 경쟁사 강사 이름(암호문 -> 로그인 뒤 화면만)
        "__MATCH_BIDS_JSON__": _match_bids(),  # 공고-강사 매칭 대상
        "__OPPORTUNITY_JSON__": _safe(lambda: __import__("opportunity").build(trend2027, data_rows, pipeline=pipeline_export), "통합 기회점수"),  # 통합 기회점수(시도×주제)
        "__BRANCH_JSON__": None,  # 아래에서 기회점수 계산 뒤 채움(총판 연계)
        "__BRANCH_SUMMARY_JSON__": load("static_data/branch_summary.json") if os.path.exists("static_data/branch_summary.json") else None,
        "__INDUSTRY_JSON__": _safe(lambda: __import__("industry_view").build(), "기업·대학 트렌드"),  # 비공개 메모는 키로
        "__SCHOOL_GOODS_JSON__": (load("history/school_goods.json") if os.path.exists("history/school_goods.json") else {}).get("rows", []),  # 학교단위 발주(주 1회 수집)
        "__SCHOOL_GOODS_META_JSON__": {k: v for k, v in (load("history/school_goods.json") if os.path.exists("history/school_goods.json") else {}).items() if k != "rows"},
        "__BRAND_LOGOS_JSON__": {k: "data:image/png;base64," + __import__("base64").b64encode(open(f"static_data/brand/{k}_logo.png", "rb").read()).decode()
                                 for k in ("visang", "vivasam") if os.path.exists(f"static_data/brand/{k}_logo.png")}
                               | {k: "data:image/jpeg;base64," + __import__("base64").b64encode(open(f"static_data/brand/space_{k}.jpg", "rb").read()).decode()
                                  for k in ("hero1", "hero2", "hero3") if os.path.exists(f"static_data/brand/space_{k}.jpg")},  # 비상 디자인 보기 로고 + 사옥 공간 사진(머리글 배경)
        "__OFFICE_APPS_JSON__": _safe(_office_apps, "오피스 앱"),  # 휴게실·회의실 앱 카드(비공개 앱 목록에서 두 개만, https·허용 도메인 검증은 app_home 에서)
        "__REGION_PROGRAMS_JSON__": _safe(_region_programs, "지역 연계 사업"),
        "__AIEP_JSON__": _safe(lambda: __import__("aiep_view").build(), "시도 AIEP"),  # 17개 시도 AIEP·조달·제휴 메모(비공개는 키로)
        "__ADOPTION_JSON__": _adoption(),  # 비상 교과서 채택(암호문 -> 로그인 뒤 화면)
        "__BRANCH_GEO_JSON__": _safe(lambda: __import__("branch_network").geo_pack(), "총판 지도"),  # 공개 시군구 경계 + AI·선도학교 수
        "__FORECAST_JSON__": _safe(lambda: __import__("bid_forecast").build(), "발주 예측"),  # 발주 예측 캘린더
        "__FRESHNESS_JSON__": __import__("freshness").build(full_live),  # 데이터 신선도(상단 배지)
        "__AI_SCHOOL_UPDATES_JSON__": load("static_data/ai_school_updates.json") if os.path.exists("static_data/ai_school_updates.json") else None,  # AI 중점학교 최신 동향
        "__AI_SCHOOL_STATUS_JSON__": ai_school_status,
        "__EARLY_WARNING_JSON__": early, "__CONTRACTS_JSON__": contracts, "__COURSE_PL_JSON__": _course_pl_public(),
        "__WEATHER_JSON__": weather, "__AI_BRIEF_JSON__": None,
        "__RFP_JSON__": rfp, "__G2B_PANELS_JSON__": _g2b_live_panels(full_live), "__BRAND_TREND_JSON__": _brand_trend(), "__AI_DRAFTS_JSON__": {}, "__TOUR_JSON__": tour, "__PIPE_COMMS_JSON__": pipe_comms, "__BANNER_JSON__": banner_market, "__EXEC_JSON__": None, "__B2S_MARKET_JSON__": b2s_market,
        "__B2S_BOARD_JSON__": b2s, "__OPS_JSON__": ops, "__VIZ_JSON__": __import__("viz_data").build(pipeline_export.get("records", [])),
        "__SHEETS_OPS_JSON__": sheets_ops,
        "__REV26_JSON__": _rev26(),
        "__DAILY_JSON__": [],
        "__OWNER_JSON__": owner_blob,
        "__WF_BADGES_JSON__": __import__("workflows").badge_map(),
        "__ADMIN_JSON__": __import__("admin_structure").encrypted_blob((exec_data or {}).get("sources")),
        "__PH_KEY_JSON__": json.dumps(_ph_key()),
        "__EDU_CNTR_JSON__": __import__("edu_contracts").build(),
        "__NETI_JSON__": __import__("neti_view").build(),
        "__KERIS_JSON__": __import__("keris_view").build(),
        # 나라장터 API 장애로 마지막 정상 수집분을 대신 쓴 날: {"date": "YYYY-MM-DD"}, 평소엔 null
        "__G2B_STALE_JSON__": load("live/g2b_stale.json") if os.path.exists("live/g2b_stale.json") else None,
    }
    subs["__BRANCH_JSON__"] = _branch(subs.get("__OPPORTUNITY_JSON__"))  # 총판 연계(기회점수 상위 주제 연결)
    # 생태계 연결 층(관계망 탭): 이미 계산된 묶음들을 공통 키로 잇고 연결 인사이트를 뽑는다
    subs["__ECOSYSTEM_JSON__"] = _safe(lambda: __import__("ecosystem").build(
        branch=subs.get("__BRANCH_JSON__"), adoption=subs.get("__ADOPTION_JSON__"), aiep=subs.get("__AIEP_JSON__"),
        programs=subs.get("__REGION_PROGRAMS_JSON__"), industry=subs.get("__INDUSTRY_JSON__"), opp=subs.get("__OPPORTUNITY_JSON__"),
        geo=subs.get("__BRANCH_GEO_JSON__")), "생태계 연결")
    if subs["__ECOSYSTEM_JSON__"]:
        E = subs["__ECOSYSTEM_JSON__"]
        print(f"생태계 연결: 노드 {len(E['nodes'])} · 연결 {len(E['edges'])} · 인사이트 {len(E['insights'])} · 출처 {len(E['sources'])}")
    html = html.replace("<!--__FLOW0__-->", _safe(lambda: __import__("flow_view").build(), "전체흐름") or "<p>데이터 준비 중</p>", 1)   # HTML 그대로(flow_view 가 이스케이프)
    for token, value in subs.items():
        if token not in html:
            print(f"WARNING: 템플릿에 {token} 없음", file=sys.stderr)
            continue
        cnt = [0]
        value = _neutral(value, cnt)
        if cnt[0]:
            print(f"보안 정리: {token} 에서 {cnt[0]}곳 무력화")
        # </script> 로 스크립트 밖으로 빠져나가는 것을 막는다(JS 문자열에서 <\/ 는 </ 와 같다)
        html = html.replace(token, json.dumps(value, ensure_ascii=False).replace("</", "<\\/"))

    # 데이터 시각화 확장: 서버에서 만든 SVG(문자는 모두 html.escape 처리)를 비활성 <template> 로 넣는다.
    # JSON 경로는 '<' 를 무력화하므로 쓰지 않고, 이 묶음은 cp_viz 가 만든 마크업만 담는다.
    cpv = _cpviz() or {}
    raw = "".join(f'<template data-cpv="{k}">' + ("".join(v) if isinstance(v, list) else (v or "")) + "</template>"
                  for k, v in cpv.items() if k.isalnum())
    html = html.replace("<!--__CPVIZ_RAW__-->", raw.replace("</script", "<\\/script"), 1)
    # 오피스 3D 번들(three.js 포함 한 파일, office3d/build.sh 로 만든 static_data/office3d.bundle.js). 없으면 평면 오피스로 대체된다.
    try:
        _b = open("static_data/office3d.bundle.js", encoding="utf-8").read().replace("</script", "<\\/script")
        # 지연 로딩: 번들은 오피스를 처음 그릴 때만 받아 실행한다. 기본은 실행하지 않는 상자(text/plain)에 담아 두고,
        # SPLIT_ASSETS=1(배포)이면 출력 폴더의 assets/o3.js 로 따로 뺀다(배포 때 암호화되어 assets/o3.bin 으로 나간다).
        _split = os.environ.get("SPLIT_ASSETS") == "1" and out_path
        if _split:
            _ad = os.path.join(os.path.dirname(os.path.abspath(out_path)), "assets")
            os.makedirs(_ad, exist_ok=True)
            with open(os.path.join(_ad, "o3.js"), "w", encoding="utf-8") as _f:
                _f.write(open("static_data/office3d.bundle.js", encoding="utf-8").read())
        # 3D 번들은 누를 때가 아니라 PC 에서 화면이 열리자마자 받아 둔다(2026-12-26): 탭을 열어 둔 사이 새 배포가 나가면
        # 열쇠가 바뀌어 못 여는 일이 잦았다. 휴대폰은 받지 않는다. 실패하면 한 번 더, 그래도 안 되면 새로고침을 안내한다.
        _stub = r"""(function(){
var pre=null;
function fetchText(){if(window.__vsAsset)return window.__vsAsset('/assets/o3.bin');
  return fetch('/assets/o3.js',{credentials:'same-origin',cache:'no-store'}).then(function(r){if(!r.ok)throw new Error('http '+r.status);return r.text();});}
function text(){var b=document.getElementById('o3src');if(b){var t=b.textContent;b.remove();return Promise.resolve(t);}
  var p=pre||fetchText();pre=null;return p.catch(function(){return new Promise(function(ok){setTimeout(ok,900);}).then(fetchText);});}
function load(){if(window.__o3p)return window.__o3p;window.__o3p=text().then(function(t){var s=document.createElement('script');s.textContent=t;document.head.appendChild(s);
  if(!window.office3d||window.office3d.__stub)throw new Error('script');});
  window.__o3p.catch(function(){window.__o3p=null;});return window.__o3p;}
try{if(window.__vsAsset&&window.innerWidth>760&&!matchMedia('(pointer:coarse)').matches)setTimeout(function(){if(!window.__o3p&&!pre){pre=fetchText();pre.catch(function(){pre=null;});}},600);}catch(e){}
window.office3d=function(h,o){var hd={dead:false,real:null,dispose:function(){hd.dead=true;try{hd.real&&hd.real.dispose&&hd.real.dispose();}catch(e){}}};
  var ph=document.createElement('div');ph.setAttribute('data-o3ld','1');ph.style.cssText='padding:28px;text-align:center;color:#94a3b8;font:600 14px system-ui,sans-serif';ph.textContent='오피스를 불러오는 중…';h.appendChild(ph);
  function fail(why){try{console.warn('office3d',why);
      var gl=why==='draw';if(!gl&&window.__vsKept&&window.__vsKept()&&Date.now()-(+sessionStorage.getItem('o3.reload')||0)>120000){sessionStorage.setItem('o3.reload',Date.now());location.reload();return;}
      if(!ph.parentNode)h.appendChild(ph);ph.textContent=gl?'이 기기에서 3D를 그리지 못했습니다. 다시 눌러 보세요. ':'새 화면이 올라와 다시 불러와야 합니다. ';
      var btn=document.createElement('button');btn.type='button';btn.textContent='다시 불러오기';btn.style.cssText='min-height:40px;padding:0 16px;border-radius:999px;border:0;background:#a3e635;color:#14151a;font:800 14px system-ui,sans-serif;cursor:pointer';
      btn.onclick=function(){if(gl){ph.textContent='오피스를 불러오는 중…';start();}else location.reload();};ph.appendChild(btn);}catch(e){}}
  function start(){load().then(function(){if(hd.dead)return;try{ph.remove();}catch(e){}try{hd.real=window.office3d(h,o);}catch(e){fail('draw');}},function(){if(!hd.dead)fail('load');});}
  start();return hd;};window.office3d.__stub=1;})();"""
        html = html.replace("<!--__OFFICE3D__-->",
                            ("" if _split else '<script type="text/plain" id="o3src">' + _b + "</script>") + "<script>" + _stub + "</script>", 1)
    except OSError:
        html = html.replace("<!--__OFFICE3D__-->", "", 1)
    # 아이폰 앱 홈(모바일 기본, static_data/phone_home.html)
    try:
        _p = open("static_data/phone_home.html", encoding="utf-8").read()
        html = html.replace("<!--__PHONEHOME__-->", _p, 1)
    except OSError:
        html = html.replace("<!--__PHONEHOME__-->", "", 1)
    # 화면 찾기(Ctrl+K)·즐겨찾기·모바일 바닥 탭·접근성 이름 채우기(static_data/ux_boost.html)
    try:
        _u = open("static_data/ux_boost.html", encoding="utf-8").read()
        try:
            _u += open("static_data/ux_work.html", encoding="utf-8").read()
        except OSError:
            pass
        html = html.replace("<!--__UXBOOST__-->", _u, 1)
    except OSError:
        html = html.replace("<!--__UXBOOST__-->", "", 1)
    # 오늘의 키워드(CP '오늘의 소식', 공개 자료·규칙 기반, 실패해도 배포는 계속)
    try:
        import daily_keywords as _dk
        _kw = json.dumps(_dk.build(), ensure_ascii=False).replace("</", "<\\/")
        _kv = open("static_data/keyword_view.html", encoding="utf-8").read().replace("__KEYWORDS_JSON__", _kw)
        html = html.replace("<!--__KEYWORDS__-->", _kv, 1)
    except Exception as _e:
        print("[오늘의 키워드 건너뜀]", type(_e).__name__)
        html = html.replace("<!--__KEYWORDS__-->", "", 1)
    # 📖 3D 책 보기(static_data/book_view.html, 화면 맨 끝에서 책장 보기를 교체)
    try:
        _bk = open("static_data/book_view.html", encoding="utf-8").read()
        html = html.replace("<!--__BOOKVIEW__-->", _bk, 1)
    except OSError:
        html = html.replace("<!--__BOOKVIEW__-->", "", 1)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(html)

    # 월요 '이번 주 실행 1장'(exec_pack.py → 비공개 저장소)용: 기회 Top·신선도·최신 전략 브리핑 요약
    try:
        st = subs.get("__STRATEGY_JSON__") or {}
        iss = (st.get("issues") or [{}])[0] if st.get("available") else {}
        with open("live/_ops_pack.json", "w", encoding="utf-8") as f:
            json.dump({"opp": subs.get("__OPPORTUNITY_JSON__"), "fresh": subs.get("__FRESHNESS_JSON__"),
                       "strategy": {k: iss.get(k) for k in ("date", "summary", "opportunities", "watch")} if iss else None},
                      f, ensure_ascii=False, default=str)
    except Exception as e:
        print(f"[경고] _ops_pack 저장 실패: {str(e)[:120]}")

    # 데이터 팩(data_pack.py → 비공개 저장소)용: 화면에 넣은 데이터 그대로. 암호문·배지는 제외. live/ 는 gitignore·사이트 미복사
    try:
        skip = {"__PH_KEY_JSON__", "__TEACHER_ECO_PEOPLE_JSON__", "__PDF_JSON__", "__POOL_URL_JSON__", "__EXT_LINKS_JSON__", "__BOOT_LOGO_JSON__", "__POOL_PEOPLE_JSON__", "__BRANCH_JSON__", "__BRANCH_GEO_JSON__", "__ADOPTION_JSON__", "__AIEP_JSON__", "__INDUSTRY_JSON__", "__ECOSYSTEM_JSON__", "__BRAND_LOGOS_JSON__", "__OFFICE_APPS_JSON__", "__OWNER_JSON__", "__ADMIN_JSON__", "__WF_BADGES_JSON__", "__AI_DRAFTS_JSON__", "__DAILY_JSON__"}
        with open("live/data_pack_raw.json", "w", encoding="utf-8") as f:
            json.dump({k: v for k, v in subs.items() if k not in skip}, f, ensure_ascii=False, default=str)
    except Exception as e:
        print(f"[경고] data_pack_raw 저장 실패: {str(e)[:120]}")

    # 주간 보고(weekly_digest.py)가 쓰는 입력 묶음 - 대시보드와 같은 계산 결과를 그대로 넘긴다
    with open("live/_weekly_inputs.json", "w", encoding="utf-8") as f:
        json.dump({"bids": full_live["analytics"]["입찰공고"], "early": early,
                   "topics": training_topic_data.get("topics", [])[:8], "new_courses": new_courses["rows"],
                   "contracts": contracts.get("competitors", [])}, f, ensure_ascii=False)

    # history_tracker.py가 참고할 요약(전체 AI_ROWS를 또 커밋하지 않기 위해 최소 정보만)
    with open("live/_ai_rows_count.json", "w", encoding="utf-8") as f:
        json.dump(ai_rows, f, ensure_ascii=False)

    print(f"saved {out_path}: 학교데이터 {len(data_rows)}지역, AI건 {len(ai_rows)}, 선도학교 {len(leading_rows)}, "
          f"G2B상세 {len(g2b_full.get('detail', []))}, 자사파이프라인 {len(pipe['records'])}, "
          f"베타-경쟁사트렌드 {len(beta['competitor_trend'])}, 베타-모멘텀 {len(beta['pipeline_momentum'])}, "
          f"경쟁사연수-낙찰 {len(competitor_g2b.get('records', []))}, "
          f"경쟁사연수-콘텐츠 {len(competitor_content.get('companies', {}))}개사, "
          f"경쟁사연수-재무 {sum(1 for c in competitor_finance.get('companies', {}).values() if c.get('available'))}개사, "
          f"경쟁사연수-신규콘텐츠 {len(competitor_training['new_courses']['rows'])}건, "
          f"경쟁사연수-전체강좌 {sum(competitor_training['new_courses']['catalog_counts'].values())}건")


if __name__ == "__main__":
    main()
