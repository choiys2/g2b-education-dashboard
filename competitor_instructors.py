"""경쟁 연수원 출강 기록(사용자 지시 2026-12-14): 티처빌·아이스크림 공개 과정 화면의 강사 이름과
실시간 원격(라이브) 연수의 진행자를 주 1회 모아, 우리 강사풀·수상 교사·교사 블로거와 대조한다.

- 공개 화면만(로그인 없음), 요청 사이 1초 쉬기, 실행당 상세 화면 상한 MAX_DETAIL(기본 400, 새 과정 우선).
- 수집: ① 아이스크림 과정 상세 '강사안내' 이름·경력 한 줄 ② 티처빌 과정 상세 강사 목록(가능할 때)
        ③ 티처빌 실시간 연수·모임 목록(제목·날짜·진행자) ④ 아이스크림 쌤라이브 목록(가능할 때).
- 결과는 이름이 들어가므로 공개키 암호화: history/competitor_instructors.enc.json. 화면은 관리 페이지(강사 지도)에서만.
"""
import html
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
import http.cookiejar
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "history" / "competitor_instructors.enc.json"
CAT = HERE / "history" / "competitor_course_catalog.json"
KST = timezone(timedelta(hours=9))
UA = "Mozilla/5.0 (compatible; vs-insight-dashboard/1.0)"
MAX_DETAIL = int(os.environ.get("MAX_DETAIL", "400") or 400)
_cj = http.cookiejar.CookieJar()
_op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(_cj))


def get(url, data=None, xhr=False):
    h = {"User-Agent": UA}
    if xhr:
        h.update({"X-Requested-With": "XMLHttpRequest", "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"})
    r = urllib.request.Request(url, data=urllib.parse.urlencode(data).encode() if data is not None else None, headers=h)
    time.sleep(1.0)
    return _op.open(r, timeout=25).read().decode("utf-8", "ignore")


def text(s):
    s = re.sub(r"<script.*?</script>|<style.*?</style>", " ", s, flags=re.S)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


def _load():
    key = os.environ.get("STRATEGY_KEY", "")
    if not key or not OUT.exists():
        return {}
    try:
        import strategy_crypto
        return strategy_crypto.decrypt(json.loads(OUT.read_text(encoding="utf-8")), key)
    except Exception:  # noqa: BLE001
        return {}


def iscream_detail(url):
    t = text(get(url))
    m = re.search(r"강사안내\s+([가-힣A-Za-z·\s]{2,30}?)\s+(?:학력|경력|약력|강사안내|자격|저서|소속)", t)
    names = []
    if m:
        names = [n.strip() for n in re.split(r"[,·/]|\s{2,}", m.group(1)) if 2 <= len(n.strip()) <= 12]
    car = ""
    c = re.search(r"강사안내\s+[^\s]+\s+((?:학력|경력|약력|소속).{0,160})", t)
    if c:
        car = c.group(1)[:160]
    return names[:3], car


def tv_detail(code):
    s = get(f"https://www.teacherville.co.kr/trainapply/courseDetail.edu?division=T&courseSeq={code}")
    seg = s[s.find("pageData"):s.find("pageData") + 5000]
    pd = dict(re.findall(r"(\w+)\s*:\s*'([^']*)'", seg))
    keys = ("trainingCourseGetSeq trainingGradePointCode Credit semesterCode trainingTypeCode contentsSellYesNo "
            "srchCourseRealm packageTrainingUseYn").split()
    f = {k: pd.get(k, "") for k in keys}
    f.update(operationCourseGetSeq=code, division="T", pageDetail="Y", pageLocation="courseDetail", paymentProgressYesNo="N")
    d = json.loads(get("https://www.teacherville.co.kr/trainapply/courseDataSearch.edu", f, xhr=True))
    x = d[0] if isinstance(d, list) else d
    names, car = [], ""
    for tu in x.get("tutorList") or []:
        n = str(tu.get("tutorName") or "").strip()
        if n and n not in names:
            names.append(n)
            car = car or re.sub(r"\s+", " ", text(str(tu.get("instructorHistory") or "")))[:160]
    live = (x.get("liveTrainingYesNo") or pd.get("liveTrainingYesNo") or "") == "Y"
    return names[:3], car, live


def tv_live():
    s = get("https://www.teacherville.co.kr/trainapply/liveIntegratedPage.edu")
    out = []
    for blk in re.split(r"<a [^>]*href=", s)[1:]:
        tit = re.search(r'<p class="tit">(.*?)</p>', blk, re.S)
        nm = re.search(r'<p class="name[^"]*"[^>]*>(.*?)</p>', blk, re.S)
        if not (tit and nm):
            continue
        lab = re.search(r'class="live_blt[^"]*">(.*?)</label>', blk, re.S)
        dt = re.search(r'class="date2">(.*?)</span>', blk, re.S)
        href = re.match(r'"([^"]+)"', blk)
        out.append({"site": "티처빌", "kind": "실시간·" + (text(lab.group(1)) if lab else "연수"), "title": text(tit.group(1))[:90],
                    "names": [text(nm.group(1))[:30]], "date": text(dt.group(1)) if dt else "",
                    "url": href.group(1) if href and href.group(1).startswith("https://") else ""})
    return out


def is_live():
    try:
        s = get("https://ssemclass.i-scream.co.kr/ssemLive")
    except Exception as e:  # noqa: BLE001
        print(f"[출강] 아이스크림 쌤라이브 열기 실패: {getattr(e, 'code', type(e).__name__)}")
        return []
    out = []
    for m in re.finditer(r'<(?:li|div|a)[^>]*class="[^"]*(?:item|card|list)[^"]*"[^>]*>(.*?)</(?:li|div|a)>', s, re.S):
        t = text(m.group(1))
        nm = re.search(r"([가-힣]{2,4})\s*(?:선생님|쌤|강사|교사)", t)
        if nm and len(t) > 10:
            out.append({"site": "아이스크림", "kind": "실시간·쌤라이브", "title": t[:90], "names": [nm.group(1)], "date": "", "url": ""})
    print(f"[출강] 쌤라이브 화면 {len(s):,}자 · 진행자 {len(out)}건")
    return out[:200]


def main():
    if not os.environ.get("STRATEGY_KEY") and OUT.exists():
        print("[출강] 복호화 키 미설정 — 기존 기록 보호를 위해 건너뜀")
        return 0
    st = _load()
    C = st.setdefault("courses", {})  # 키: 사이트:코드
    today = datetime.now(KST).date().isoformat()
    cat = json.loads(CAT.read_text(encoding="utf-8")) if CAT.exists() else {"companies": {}}
    todo = []
    for site in ("아이스크림", "티처빌"):
        for c in (cat["companies"].get(site) or {}).get("courses") or []:
            u = c.get("url") or ""
            code = (re.search(r"crsCode=(\d+)", u) or re.search(r"#(O\d+)", u) or [None, None])[1]
            if not code:
                continue
            k = f"{site}:{code}"
            old = C.get(k)
            if old and old.get("checked", "") >= (datetime.now(KST).date() - timedelta(days=60)).isoformat():
                continue  # 60일 안에 본 과정은 다시 안 봄(새 과정 우선)
            todo.append((0 if not old else 1, site, code, u, c.get("title") or ""))
    todo.sort()
    # 두 사이트를 번갈아(한쪽만 상한을 다 쓰지 않게)
    a = [t for t in todo if t[1] == "아이스크림"]
    b = [t for t in todo if t[1] == "티처빌"]
    todo = [x for pair in zip(a, b) for x in pair] + a[len(b):] + b[len(a):]
    ok = fail = 0
    tv_ok = tv_named = 0
    for _, site, code, u, title in todo[:MAX_DETAIL]:
        try:
            if site == "아이스크림":
                names, car = iscream_detail(u)
                live = False
            else:
                names, car, live = tv_detail(code)
                tv_ok += 1
                tv_named += bool(names)
            C[f"{site}:{code}"] = {"site": site, "kind": "실시간" if live else "원격", "title": title[:90], "names": names, "career": car,
                                   "url": u if u.startswith("https://") else "", "checked": today, "first": (C.get(f"{site}:{code}") or {}).get("first", today)}
            ok += 1
        except Exception as e:  # noqa: BLE001
            fail += 1
            if fail <= 3:
                print(f"[출강] {site} {code} 실패: {getattr(e, 'code', type(e).__name__)}")
    lives = []
    try:
        lives = tv_live()
    except Exception as e:  # noqa: BLE001
        print(f"[출강] 티처빌 실시간 목록 실패: {getattr(e, 'code', type(e).__name__)}")
    lives += is_live()
    L = st.setdefault("live", {})
    for x in lives:
        L.setdefault(f"{x['site']}|{x['title']}|{x['date']}", dict(x, seen=today))
    st["live"] = dict(sorted(L.items(), key=lambda kv: kv[1].get("seen", ""))[-1500:])
    st["date"] = today
    import strategy_crypto
    OUT.write_text(json.dumps(strategy_crypto.encrypt(st), ensure_ascii=False), encoding="utf-8")
    named = sum(1 for v in C.values() if v.get("names"))
    print(f"[출강] 티처빌 상세 {tv_ok}건 중 강사 이름 {tv_named}건")
    print(f"[출강] 상세 {ok}건 확인(실패 {fail}) · 강사 이름 있는 과정 {named}/{len(C)} · 실시간 기록 {len(st['live'])}건")
    return 0


def by_name():
    """이름 → [(사이트, 종류, 제목, 경력)] — 강사 지도 대조용."""
    st = _load()
    idx = {}
    for v in (st.get("courses") or {}).values():
        for n in v.get("names") or []:
            idx.setdefault(n, []).append((v["site"], v.get("kind", "원격"), v.get("title", ""), v.get("career", "")))
    for v in (st.get("live") or {}).values():
        for n in v.get("names") or []:
            idx.setdefault(n, []).append((v["site"], v.get("kind", "실시간"), v.get("title", ""), v.get("date", "")))
    return idx, st.get("date", "")


if __name__ == "__main__":
    sys.exit(main())
