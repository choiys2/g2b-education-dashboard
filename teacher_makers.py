#!/usr/bin/env python3
"""
교사 메이커 플랫폼 감시(주 1회, teacher_ecosystem.yml) — 도름스·티픽스·틸더스 공개 첫 화면의 규모·인기 앱·연수 신호

  - 출력 history/teacher_makers.json : 사이트별 현재 수치(가입 교사·앱 수·개발자 등), 인기 앱 제목·분류, 연수·강사 신호 문장,
    주별 추세(series, 최대 104주). 관리 탭 '📡 커뮤니티 동향' 아래 '교사 메이커 플랫폼' 칸과 결정 후보에 쓴다.
  - 로그인 없이 보이는 공개 페이지만. 개인 아이디(@…)·연락처는 저장하지 않는다.
  - 접속: Firecrawl(한국 경유, robots 준수, 실행당 상한) → 실패 시 직접 접속. 받은 내용은 데이터로만 쓴다.
  python teacher_makers.py
"""
import html
import json
import re
import urllib.request
from datetime import date
from pathlib import Path

HERE = Path(__file__).parent
OUT = HERE / "history" / "teacher_makers.json"
SITES = [
    ("dorms", "도름스", "중등 교사 메이커", "https://dorms.school/"),
    ("tuilders", "틸더스", "교육 서비스 빌더", "https://tuilders.com/"),
    ("tpicks", "티픽스", "초등 교실 도구", "https://tpicks.kr/"),
]
EXTRA = {"tuilders": ["https://tuilders.com/trainings"], "tpicks": ["https://tpicks.kr/classroom-games"]}
# 각 사이트 공개 화면에서 조회된 날짜별 수치 — 추세의 출발점
BASE = [
    {"d": "2026-06-01", "dorms_apps": 911, "dorms_teachers": 8302},
    {"d": "2026-09-17", "tpicks_tools": 356},
    {"d": "2026-11-16", "tuilders_members": 179, "tuilders_apps": 162},
]
SIGNAL = re.compile(r"원격\s?연수|직무\s?연수|연수|강사|강좌|강의|부트캠프|클래스 모집|수강")
CATS = r"(학급경영|게임·놀이|계기교육|업무 자동화|창의적 체험활동|국어|수학|사회|과학|영어|미술|음악|체육|역사|정보|도덕|실과|기술·가정|진로|특수교육|유아)"
COMP = re.compile(r"티처빌|teacherville|아이스크림|i-scream|에듀니티|비상|비바샘|vivasam|천재|미래엔|지학사|KERIS|케리스")


def _num(s):
    try:
        return int(str(s).replace(",", ""))
    except (TypeError, ValueError):
        return None


def _get(url):
    """(markdown 비슷한 원문, 방식). Firecrawl 우선(자바스크립트 화면), 실패하면 직접 접속."""
    try:
        import firecrawl_kr as fc
        if fc.enabled():
            d = fc.scrape(url, ("markdown",), False, 3500)
            if d and d.get("markdown"):
                return d["markdown"], "fc"
    except Exception as e:  # noqa: BLE001
        print(f"  [경고] 한국 경유 실패 {url}: {type(e).__name__}")
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; edu-market-monitor)"})
        with urllib.request.urlopen(req, timeout=25) as r:
            t = r.read(3_000_000).decode("utf-8", "ignore")
        t = re.sub(r"<script.*?</script>|<style.*?</style>", " ", t, flags=re.S)
        t = re.sub(r"<(strong|b)>", "**", t)
        t = re.sub(r"</(strong|b)>", "**", t)
        t = re.sub(r"<[^>]+>", " ", t)
        return html.unescape(t), "direct"
    except Exception as e:  # noqa: BLE001
        print(f"  [경고] 직접 접속 실패 {url}: {type(e).__name__}")
        return "", "fail"


def _plain(md):
    t = re.sub(r"!\[([^\]]*)\]\([^)]*\)", r" \1 ", md)           # 이미지 대체 글(팝업 안내문)도 남긴다
    t = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", t)
    t = re.sub(r"@[\w.\-가-힣]+", "", t)                           # 개인 아이디 제거
    t = re.sub(r"[*_#`>\\|]", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def _signals(txt):
    out = []
    for s in re.split(r"(?<=[.!?。])\s+| · | - ", txt):
        s = s.strip()
        for mm in SIGNAL.finditer(s):
            w = s if len(s) <= 140 else s[max(0, mm.start() - 70):mm.end() + 60].strip()
            if len(w) >= 8 and w not in out and not any(w in o for o in out):
                out.append(w)
            break
    return out[:8]


def _link_hints(md):
    """연수·강의로 보이는 바깥 링크의 도메인(경쟁사 연계 확인용)"""
    hs = []
    for t, u in re.findall(r"\[([^\]]*)\]\((https?://[^)\s]+)", md):
        if SIGNAL.search(t) or re.search(r"train|course|lecture|class", u):
            d = re.sub(r"^https?://(www\.)?", "", u).split("/")[0]
            if d not in hs:
                hs.append(d)
    return hs[:10]


def parse(k, md, extra):
    m, hot = {}, []
    if k == "dorms":
        m["teachers"] = _num((re.search(r"가입 교사\W*([\d,]+)", md) or [None, None])[1])
        m["visitors24"] = _num((re.search(r"24시간 방문자\W*([\d,]+)", md) or [None, None])[1])
        m["apps"] = _num((re.search(r"앱·자료.{0,80}?전체\W*([\d,]+)", md, re.S) or [None, None])[1])
        hot = [x.strip() for x in re.findall(r"\[\d+위, ([^,\]]{2,60}), 앱,", md)][:10]
    elif k == "tuilders":
        for key, lab in (("apps", r"앱"), ("members", r"틸더스"), ("devs", r"개발자"), ("curators", r"큐레이터")):
            mm = re.search(r"(?:^|[\s\[-])" + lab + r"\s*\*\*([\d,]+)\*\*", md, re.M) or re.search(r"(?:^|\s)" + lab + r"\s+([\d,]+)\s", md)
            m[key] = _num(mm[1]) if mm else None
        sec = md.split("실시간 인기", 1)[-1][:8000]
        for t, d in re.findall(r"\[([^\]\[]{2,60})\]\(https://tuilders\.com/apps/[\w-]+\)([^\[\n]{0,160})", sec):
            cat = (re.search(CATS + r" · 하이프", d) or [None, ""])[1]
            if t.strip() != "보기" and t not in [h["t"] for h in hot]:
                hot.append({"t": t.strip(), "c": cat})
        hot = hot[:10]
        tr = extra.get("https://tuilders.com/trainings", "")
        m["trainings"] = len(set(re.findall(r"https://tuilders\.com/trainings/[\w-]+", tr))) or None
    elif k == "tpicks":
        m["sites"] = _num((re.search(r"(\d+)\s*CURATED SITES", md) or [None, None])[1])
        tools = extra.get("https://tpicks.kr/classroom-games", "")
        mm = re.search(r"(?:전체|총)\s*\**\s*([\d,]{2,6})\s*\**\s*개", tools) or re.search(r"교실 도구\s*\**\s*([\d,]{2,6})\s*\**\s*개", md)
        m["tools"] = _num(mm[1]) if mm else None
        hot = [x.strip() for x in re.findall(r"\*\*([^*]{2,20})\*\*[^*]{0,120}?\*\*메이커 라운지에서 보기", md)]
        hot = list(dict.fromkeys(hot))[:13]
    txt = _plain(md + " " + " ".join(extra.values()))
    sig = _signals(txt)
    links = _link_hints(md)
    comp = sorted(set(x.lower() if x.isascii() else x for x in COMP.findall(" ".join(sig + links))))
    return m, hot, sig, comp, links


def main():
    old = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    today = date.today().isoformat()
    sites, row = {}, {"d": today}
    for k, name, kind, url in SITES:
        md, how = _get(url)
        extra = {u: _get(u)[0] for u in EXTRA.get(k, [])} if md else {}
        rec = {"name": name, "kind": kind, "url": url, "ok": bool(md), "via": how}
        if md:
            m, hot, sig, comp, links = parse(k, md, extra)
            if not any(v is not None for v in m.values()) and not hot:   # 화면이 안 그려진 경우 - 지난 값 유지
                rec.update((old.get("sites") or {}).get(k, {}), ok=False, via=how + "·해석 실패")
                sites[k] = rec
                print(f"{name}: 해석 실패({how}) - 지난 값 유지")
                continue
            rec.update(m=m, hot=hot, signals=sig, comp=comp, links=links)
            for mk, v in m.items():
                if v is not None:
                    row[f"{k}_{mk}"] = v
        else:
            rec.update((old.get("sites") or {}).get(k, {}), ok=False, via=how)
        sites[k] = rec
        print(f"{name}: {'성공' if md else '실패'}({how}) · {rec.get('m')}")
    series = [r for r in (old.get("series") or BASE) if r.get("d") != today]
    if len(row) > 1:
        series.append(row)
    series = sorted(series, key=lambda r: r["d"])[-104:]
    OUT.write_text(json.dumps({"generated": today, "sites": sites, "series": series}, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
