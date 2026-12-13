#!/usr/bin/env python3
"""네이버 신호 4종(사용자 승인 2026-12-13) — 매일 수집, 관리 페이지에만 표시.

  ① 🔊 검색 점유율   : 우리·경쟁 연수원 브랜드 검색지수(일 단위 90일, 데이터랩 1회) → 관리 › 경쟁사 변화 맨 위
  ② 📈 관심 급상승    : 교사 주제 18개 일 단위 35일(데이터랩 4회) → 최근 7일 평균 ÷ 앞 28일 평균 ≥ 1.5 → 판세 '오늘 볼 것'
  ③ 🎯 프로모션 감지  : 경쟁 3사 × (이벤트·할인·무료연수·쿠폰·환급) × (뉴스·블로그) 30회 → 새로 보인 글만 → 관리 › 경쟁사 변화
  ④ 🧭 샘메이드 반응  : 뉴스·블로그·카페 '샘메이드' 3회 → 누적 건수 차이(하루 새 글)·최근 제목 → 관리 › 2027 계획·예산 크리에이터 기획 아래

호출량(하루): 검색 33회 + 데이터랩 5회(2026-12-13 확대). 무료 한도(검색 25,000/일·775,000/월, 데이터랩 50,000/월)의 0.1% 안팎.
AI 는 쓰지 않는다(규칙 계산만). 본문은 저장하지 않고 제목·날짜·https 링크만. 결과 history/naver_signals.json(공개 자료).
python naver_signals.py → 수집(키 없으면 건너뜀). 화면은 build_share/build_promo/build_sammade(sec), rising_todo().
"""
import hashlib
import html
import json
import re
import sys
import urllib.parse
from datetime import date, datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

HERE = Path(__file__).parent
OUT = HERE / "history/naver_signals.json"
E = lambda s: html.escape(str(s if s is not None else ""))
TAG = re.compile(r"<[^>]+>")
KST = timezone(timedelta(hours=9))

BRANDS = {"비바샘연수원": ["비바샘연수원", "비바샘원격교육연수원", "비바샘 연수"], "티처빌": ["티처빌", "티처빌원격교육연수원", "티처빌 연수"],
          "아이스크림": ["아이스크림원격교육연수원", "아이스크림연수원", "아이스크림 연수원"], "한교원": ["한국교원연수원", "한교원", "한교원 연수"]}  # 2026-12-13 '○○ 연수' 보강
OWN = "비바샘연수원"
RIVAL_Q = {"티처빌": "티처빌", "아이스크림": "아이스크림연수원", "한교원": "한국교원연수원"}
RIVAL_RX = {"티처빌": re.compile(r"티처빌"), "아이스크림": re.compile(r"아이스크림(원격교육)?연수원|아이스크림에듀|i-?scream", re.I),
            "한교원": re.compile(r"한국교원연수원|한교원")}  # 일반명사(아이스크림 등)와 섞이지 않게 정식 이름만
PROMO_KW = ("이벤트", "할인", "무료연수", "쿠폰", "환급")  # 2026-12-13 2→5개(하루 검색 30회)
PROMO_RX = re.compile(r"이벤트|할인|무료|쿠폰|경품|프로모션|특가|0원|페이백|선착순")
TOPIC_NAME = {"ai": "AI·에듀테크", "credit": "고교학점제", "career": "진로", "humanities": "독서·인문", "history": "역사",
              "science": "과학", "math": "수학", "rights": "교권", "care": "생활지도·상담", "basic": "기초학력·문해력",
              "lesson": "수업·평가", "neulbom": "늘봄", "inclusive": "통합·다문화", "safety": "안전·보건",
              "citizen": "생태·시민", "leader": "학급경영·성장", "subject": "교과 수업", "parent": "학부모"}
RISE_TH, RISE_MIN = 1.5, 5.0


def today():
    return datetime.now(KST).date()


def _load():
    try:
        return json.loads(OUT.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return {}


def _url_ok(u):
    return isinstance(u, str) and u.startswith("https://") and len(u) < 400


def _clean(t):
    return html.unescape(TAG.sub("", t or "")).strip()


# ───────── 수집 ─────────
def _datalab(api, body):
    return api.fetch_json("https://openapi.naver.com/v1/datalab/search", body)


def _search(api, kind, q, n=20):
    u = f"https://openapi.naver.com/v1/search/{kind}.json?" + urllib.parse.urlencode({"query": q, "display": n, "sort": "date"})
    return api.fetch_json(u)


def _date_of(it, kind):
    try:
        if kind == "news":
            return parsedate_to_datetime(it["pubDate"]).astimezone(KST).date().isoformat()
        d = it.get("postdate") or ""
        return f"{d[:4]}-{d[4:6]}-{d[6:8]}" if len(d) == 8 else ""
    except Exception:  # noqa: BLE001
        return ""


def collect_share(api, td):
    s = (td - timedelta(days=90)).isoformat()
    d = _datalab(api, {"startDate": s, "endDate": td.isoformat(), "timeUnit": "date",
                       "keywordGroups": [{"groupName": k, "keywords": v} for k, v in BRANDS.items()]})
    return {r["title"]: {p["period"]: round(p["ratio"], 3) for p in r.get("data", [])} for r in d.get("results", [])}


def collect_topics(api, td):
    import teacher_interest_trends as tit
    ids, out = list(tit.TOPIC_KEYWORDS), {}
    s = (td - timedelta(days=35)).isoformat()
    for i in range(0, len(ids), 5):  # 요청당 묶음 5개
        ch = ids[i:i + 5]
        try:
            d = _datalab(api, {"startDate": s, "endDate": td.isoformat(), "timeUnit": "date", "ages": tit.AGES,
                               "keywordGroups": [{"groupName": t, "keywords": tit.TOPIC_KEYWORDS[t]} for t in ch]})
        except Exception as e:  # noqa: BLE001
            print(f"  [급상승] {ch} 실패: {getattr(e, 'code', type(e).__name__)}", file=sys.stderr)
            continue
        for r in d.get("results", []):
            out[r["title"]] = [[p["period"], round(p["ratio"], 3)] for p in r.get("data", [])]
    return out


def collect_promo(api, td, prev):
    v2 = prev.get("promo_v") == 2  # v2: 정식 이름 기준(첫날 섞인 글 버림)
    seen = set(prev.get("promo_seen") or []) if v2 else set()
    keep = [x for x in (prev.get("promo") or []) if v2 and x.get("d", "") >= (td - timedelta(days=60)).isoformat()]
    since = (td - timedelta(days=14)).isoformat()
    new = 0
    for b, q in RIVAL_Q.items():
        for kw in PROMO_KW:
            for kind in ("news", "blog"):
                try:
                    items = _search(api, kind, f"{q} {kw}").get("items", [])
                except Exception as e:  # noqa: BLE001
                    print(f"  [프로모션] {b}/{kw}/{kind} 실패: {getattr(e, 'code', type(e).__name__)}", file=sys.stderr)
                    continue
                for it in items:
                    t, u, d = _clean(it.get("title")), it.get("originallink") or it.get("link") or "", _date_of(it, kind)
                    tx = t + " " + _clean(it.get("description"))  # 제목+요약에 연수원 이름과 판촉어가 함께 있어야
                    if not (d and d >= since and _url_ok(u) and RIVAL_RX[b].search(tx.replace(" ", "")) and PROMO_RX.search(tx)):
                        continue
                    h = hashlib.sha1(u.encode()).hexdigest()[:12]
                    if h in seen:
                        continue
                    seen.add(h)
                    new += 1
                    keep.append({"b": b, "t": t[:90], "d": d, "u": u, "k": kind, "first": td.isoformat()})
    keep.sort(key=lambda x: x["d"], reverse=True)
    return keep[:150], sorted(seen)[-3000:], new


def collect_sammade(api, td, prev):
    """최근 글 100건씩(뉴스·블로그·카페) 중 제목·요약에 '샘메이드'가 실제로 있는 글만 날짜별로 센다.
    (검색 결과 총건수는 비슷한 말까지 섞여 쓸 수 없음 — 2026-12-13 첫 수집에서 확인)"""
    days, titles = {}, []
    for kind in ("news", "blog", "cafearticle"):
        try:
            d = _search(api, kind, "샘메이드", 100)
        except Exception as e:  # noqa: BLE001
            print(f"  [샘메이드] {kind} 실패: {getattr(e, 'code', type(e).__name__)}", file=sys.stderr)
            continue
        for it in d.get("items", []):
            u = it.get("originallink") or it.get("link") or ""
            tx = (_clean(it.get("title")) + _clean(it.get("description"))).replace(" ", "")
            dt = _date_of(it, kind)
            if _url_ok(u) and dt and re.search("샘메이드|쌤메이드", tx):
                days.setdefault(dt, {}).setdefault(kind, set()).add(hashlib.sha1(u.encode()).hexdigest()[:10])
                titles.append({"k": kind, "t": _clean(it.get("title"))[:90], "d": dt, "u": u})
    hist = {k: dict(v) for k, v in (prev.get("sam_days") or {}).items()} if prev.get("sam_v") == 3 else {}
    for dt, kinds in days.items():  # 같은 날은 큰 값 유지(최근 100건 창이 날마다 밀리므로)
        row = hist.setdefault(dt, {})
        for k, hs in kinds.items():
            row[k] = max(row.get(k, 0), len(hs))
    hist = dict(sorted(hist.items())[-180:])
    seen, uniq = set(), []
    for x in sorted(titles, key=lambda x: x["d"], reverse=True):
        if x["u"] not in seen:
            seen.add(x["u"]); uniq.append(x)
    return hist, uniq[:10]


def main():
    import naver_api as api
    if not api.has_key():
        print("NAVER 키 없음 — 네이버 신호 건너뜀")
        return
    td, prev = today(), _load()
    out = {"generated": datetime.now(KST).strftime("%Y-%m-%d %H:%M"), "date": td.isoformat()}
    c0 = api._calls[0]
    for name, fn in (("share", lambda: collect_share(api, td)), ("topics", lambda: collect_topics(api, td))):
        try:
            out[name] = fn()
        except Exception as e:  # noqa: BLE001
            print(f"  [{name}] 실패: {getattr(e, 'code', type(e).__name__)}", file=sys.stderr)
            out[name] = prev.get(name) or {}
    dl = api._calls[0] - c0
    out["promo"], out["promo_seen"], new = collect_promo(api, td, prev)
    out["promo_v"] = 2
    out["sam_days"], out["sam_titles"] = collect_sammade(api, td, prev)
    out["sam_v"] = 3
    calls = api._calls[0] - c0
    use = dict(prev.get("usage") or {})
    use[td.isoformat()] = {"datalab": dl, "search": calls - dl}
    out["usage"] = dict(sorted(use.items())[-62:])
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"[네이버 신호] 점유율 {len(out['share'])}사 · 주제 {len(out['topics'])}개 · 프로모션 새 글 {new}건(보관 {len(out['promo'])}) · "
          f"샘메이드 최근 7일 {sum(sum(v.values()) for k, v in out['sam_days'].items() if k >= (td - timedelta(days=7)).isoformat())}건 · 호출 데이터랩 {dl}·검색 {calls - dl}")


# ───────── 계산 ─────────
def _mean(v):
    return sum(v) / len(v) if v else 0.0


def share_table(d):
    """최근 28일·앞 28일 점유율(%)."""
    sh = d.get("share") or {}
    if not sh:
        return []
    days = sorted({p for s in sh.values() for p in s})
    last, prev = days[-28:], days[-56:-28]
    tot_l = sum(sum(sh[b].get(p, 0) for p in last) for b in sh) or 1
    tot_p = sum(sum(sh[b].get(p, 0) for p in prev) for b in sh) or 1
    rows = []
    for b in BRANDS:
        if b not in sh:
            continue
        l = sum(sh[b].get(p, 0) for p in last) / tot_l * 100
        p = sum(sh[b].get(p, 0) for p in prev) / tot_p * 100
        wk = [round(_mean([sh[b].get(x, 0) for x in days[i:i + 7]]), 1) for i in range(max(0, len(days) - 84), len(days), 7)]
        rows.append({"b": b, "now": round(l, 1), "prev": round(p, 1), "wk": wk})
    return rows


def rising(d=None):
    d = d if d is not None else _load()
    out = []
    for t, ser in (d.get("topics") or {}).items():
        v = [x[1] for x in ser]
        if len(v) < 21:
            continue
        a, b = _mean(v[-7:]), _mean(v[-35:-7])
        if b > 0 and a >= RISE_MIN and a / b >= RISE_TH:
            out.append({"t": t, "name": TOPIC_NAME.get(t, t), "x": round(a / b, 2)})
    return sorted(out, key=lambda r: -r["x"])


def rising_todo():
    """판세 '오늘 볼 것' 줄(HTML 조각, 최대 2줄)."""
    rows = []
    for r in rising()[:2]:
        rows.append(f"<b>📈 교사 관심 급상승 — {E(r['name'])}</b> 최근 7일 검색이 앞 4주 평균의 {r['x']:.1f}배 — 이 주제 우리 과정·홍보 문구 점검")
    return rows


def _spark(v, w=120, h=24):
    if len(v) < 2:
        return ""
    m = max(v) or 1
    pts = " ".join(f"{i * w / (len(v) - 1):.1f},{h - (x / m) * (h - 2) - 1:.1f}" for i, x in enumerate(v))
    return f"<svg width='{w}' height='{h}' viewBox='0 0 {w} {h}' aria-hidden='true'><polyline fill='none' stroke='currentColor' stroke-width='1.5' points='{pts}'/></svg>"


def _when(d):
    return f"<p style='color:var(--muted);font-size:12px;margin:6px 0 0'>기준 {E(d.get('date', ''))} · 매일 갱신 · 검색지수는 상대값(추세 비교용)</p>"


# ───────── 화면(관리 페이지 전용) ─────────
def build_share(sec):
    d = _load()
    rows = share_table(d)
    if not rows:
        return sec("🔊 검색 점유율", "우리·경쟁 연수원 브랜드 검색지수 비교", "<p style='color:var(--muted)'>데이터 준비 중</p>")
    body = "<div class='tbl-wrap'><table><thead><tr><th>연수원</th><th class='num'>최근 4주 점유율</th><th class='num'>앞 4주</th><th class='num'>변화</th><th>12주 추이</th></tr></thead><tbody>"
    for r in rows:
        dv = r["now"] - r["prev"]
        col = "#15803d" if dv > 0.5 else "#b91c1c" if dv < -0.5 else "var(--muted)"
        bold = " style='font-weight:700'" if r["b"] == OWN else ""
        body += (f"<tr{bold}><td>{E(r['b'])}</td><td class='num'>{r['now']:.1f}%</td><td class='num'>{r['prev']:.1f}%</td>"
                 f"<td class='num' style='color:{col}'>{dv:+.1f}%p</td><td style='color:#0f6cbd'>{_spark(r['wk'])}</td></tr>")
    body += "</tbody></table></div>"
    own = next((r for r in rows if r["b"] == OWN), None)
    lead = ""
    if own:
        top = max(rows, key=lambda r: r["now"])
        lead = (f"<p style='margin:0 0 8px'><b>우리 {own['now']:.1f}%</b> ({own['now'] - own['prev']:+.1f}%p) · 1위 {E(top['b'])} {top['now']:.1f}%. "
                "홍보·이벤트 주간에 우리 점유율이 오르는지로 마케팅 효과를 봅니다.</p>")
    return sec("🔊 검색 점유율 — 우리 vs 경쟁 연수원", "브랜드 검색지수 합계 대비 각 사 비중. 아이스크림은 일반명사와 겹쳐 복합 검색어로만 잡아 낮게 나올 수 있으니 각 사 추이로 읽으세요.",
               lead + body + _when(d))


def build_promo(sec):
    d = _load()
    rows = d.get("promo") or []
    if not rows:
        return sec("🎯 경쟁사 프로모션 감지", "경쟁 연수원 이벤트·할인 새 글", "<p style='color:var(--muted)'>데이터 준비 중</p>")
    td = d.get("date", "")
    wk = (date.fromisoformat(td) - timedelta(days=7)).isoformat() if td else ""
    from collections import Counter
    cnt = Counter(r["b"] for r in rows if r.get("first", "") >= wk)
    head = " · ".join(f"{E(b)} {cnt.get(b, 0)}건" for b in RIVAL_Q)
    li = ""
    for r in rows[:15]:
        nb = " <span style='color:#b45309;font-weight:700'>새</span>" if r.get("first") == td else ""
        li += (f"<li><span style='color:var(--muted)'>{E(r['d'][5:])} · {E(r['b'])} · {'뉴스' if r['k'] == 'news' else '블로그'}</span> "
               f"<a href='{E(r['u'])}' target='_blank' rel='noopener noreferrer'>{E(r['t'])}</a>{nb}</li>")
    return sec("🎯 경쟁사 프로모션 감지", "경쟁 연수원 이름과 이벤트·할인·무료·쿠폰 같은 말이 함께 나온 새 글(최근 14일)만. 같은 글은 한 번만 보입니다.",
               f"<p style='margin:0 0 6px'><b>최근 7일 새 글</b> {head}</p><ul style='margin:0;padding-left:18px;line-height:1.7'>{li}</ul>" + _when(d)
               + _banner_block())


def _banner_block():
    """경쟁사 이벤트 화면 배너(주 1회 판독) — 제목·혜택·기간·대상."""
    try:
        b = json.loads(Path("history/competitor_banner_vl.json").read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return ""
    rows = ""
    for brand, v in (b.get("brands") or {}).items():
        for i in (v.get("items") or [])[:8]:
            nb = " <span style='color:#b45309;font-weight:700'>새</span>" if i.get("new") else ""
            extra = " · ".join(x for x in (i.get("benefit"), i.get("period"), i.get("target")) if x)
            rows += (f"<li><span style='color:var(--muted)'>{E(brand)}</span> <b>{E(i.get('title', ''))}</b>{nb}"
                     + (f" <span style='color:var(--muted)'>— {E(extra)}</span>" if extra else "") + "</li>")
    if not rows:
        return ""
    return (f"<details style='margin-top:10px'><summary style='cursor:pointer'><b>🖼️ 이벤트 화면 배너</b> "
            f"<span style='color:var(--muted)'>(주 1회 · {E(b.get('date', ''))} · AI 판독이라 원문 확인 필요)</span></summary>"
            f"<ul style='margin:6px 0 0;padding-left:18px;line-height:1.7'>{rows}</ul></details>")


def build_sammade(sec):
    d = _load()
    hist = d.get("sam_days") or {}
    if d.get("sam_v") != 3 or not d.get("date"):
        return sec("🧭 샘메이드 반응판", "샘메이드 언급 추이", "<p style='color:var(--muted)'>데이터 준비 중</p>")
    td = date.fromisoformat(d["date"])
    kinds = {"news": "뉴스", "blog": "블로그", "cafearticle": "카페"}
    def span(a, b):
        return sum(sum(v.values()) for k, v in hist.items() if (td - timedelta(days=b)).isoformat() < k <= (td - timedelta(days=a)).isoformat())
    w1, w0 = span(0, 7), span(7, 14)
    by = {k: sum(v.get(k, 0) for dt, v in hist.items() if dt > (td - timedelta(days=28)).isoformat()) for k in kinds}
    daily = [sum((hist.get((td - timedelta(days=i)).isoformat()) or {}).values()) for i in range(27, -1, -1)]
    li = "".join(f"<li><span style='color:var(--muted)'>{E((r.get('d') or '')[5:])} · {kinds.get(r['k'], '')}</span> "
                 f"<a href='{E(r['u'])}' target='_blank' rel='noopener noreferrer'>{E(r['t'])}</a></li>" for r in (d.get("sam_titles") or [])[:6])
    li = li or "<li style='color:var(--muted)'>최근 글 가운데 '샘메이드'를 직접 쓴 글이 아직 없습니다.</li>"
    return sec("🧭 샘메이드 반응판", "교사 크리에이터 기획의 성과 지표 — 뉴스·블로그·카페 최신 글 중 '샘메이드'를 직접 언급한 글 수(날짜별). 확성기(홍보·무대) 실행 주간에 늘어나는지 봅니다.",
               f"<p style='margin:0 0 6px'>최근 7일 <b>{w1}건</b> (앞 7일 {w0}건) · 4주 " + " · ".join(f"{v} {by[k]}" for k, v in kinds.items()) + "</p>"
               + f"<div style='color:#0f6cbd'>{_spark(daily, 240, 32)}</div>"
               + f"<ul style='margin:6px 0 0;padding-left:18px;line-height:1.7'>{li}</ul>" + _when(d))


def usage_line():
    u = (_load().get("usage") or {})
    if not u:
        return ""
    last = list(u.items())[-30:]
    s = sum(v.get("search", 0) for _, v in last)
    dl = sum(v.get("datalab", 0) for _, v in last)
    return f"네이버 신호 최근 {len(last)}일 호출: 검색 {s}회 · 데이터랩 {dl}회"


if __name__ == "__main__":
    main()
