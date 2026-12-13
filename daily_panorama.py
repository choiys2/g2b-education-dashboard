"""🗞️ 오늘의 판세 — 관리 탭 전용(사용자 요청 2026-12-07).

각 칸을 다 열지 않아도 그날의 흐름을 한 장으로 읽게 한다.
 글로벌 AI → 교육부 → 교육청·지역 → 대학 → 경쟁사 → 교재·교과서 출판사 → 학교·교사 현장 7층을 같은 틀(무슨 일 · 숫자 · 더 볼 칸)로 놓고,
 여러 층에 동시에 나타나는 주제를 '교차 신호'로 묶어 맥락을 만든다.
규칙 기반 조립만 한다(AI 호출 0회·토큰 0). 이미 만들어진 공개 자료 요약(조간 초벌 등)은 그대로 인용한다.
내부 자료(매출·회원·영업·경영계획)는 쓰지 않는다.
"""
import html
import json
import re
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
H = HERE / "history"
KST = timezone(timedelta(hours=9))
E = html.escape
MON = {"Ja": 1, "Fe": 2, "Ma": 3, "Ap": 4, "Ju": 6, "Au": 8, "Se": 9, "Oc": 10, "No": 11, "De": 12}

TOPICS = [  # 교차 신호 주제(제목 기준)
    ("AI·디지털", r"AI|인공지능|디지털|에듀테크|생성형|챗GPT|코딩|AIDT"),
    ("평가 혁신", r"평가|서·논술|서논술|논·서술|과정중심|수능|내신"),
    ("학교 안전·생활지도", r"안전|학교폭력|교권|민원|생활지도|위기\s?학생"),
    ("기초학력·문해", r"기초학력|문해|어휘|수해력|느린\s?학습"),
    ("진로·진학", r"진로|진학|대입|학생부|고교학점제"),
    ("늘봄·돌봄", r"늘봄|돌봄|방과후"),
    ("독서·인문", r"독서|인문|도서관|그림책|한 학기 한 권"),
]
TP_KO = {"ai": "AI", "lesson": "수업", "care": "돌봄", "inclusive": "통합·특수", "rights": "교권", "safety": "안전", "career": "진로",
         "leader": "리더십", "parent": "학부모", "citizen": "시민", "basic": "기초학력", "science": "과학", "humanities": "인문", "subject": "교과", "history": "역사"}
BIGTECH = (r"\bMS\b|마이크로소프트|Microsoft|구글|Google|AWS|아마존|빅테크|오픈AI|OpenAI|챗GPT|ChatGPT|제미나이|Gemini|엔비디아|앤트로픽|Anthropic|클로드|"
           r"해외|미국|중국|일본|영국|핀란드|싱가포르|OECD|유네스코|UNESCO|글로벌")
CSS = """<style>
.pano{display:grid;gap:14px}
.pano-top{border:1px solid var(--border);border-radius:14px;padding:16px 18px;background:linear-gradient(135deg,color-mix(in srgb,#0f6cbd 8%,transparent),transparent)}
.pano-top .k{font-size:12px;color:var(--muted);font-weight:700}
.pano-top h3{margin:4px 0 6px;font-size:19px;line-height:1.4}
.pano-top p{margin:0;font-size:13.5px;line-height:1.65}
.pano-kw{display:flex;flex-wrap:wrap;gap:6px;margin-top:10px}
.pano-kw span{font-size:12px;padding:2px 9px;border-radius:999px;background:color-mix(in srgb,#0f6cbd 12%,transparent);color:#0f6cbd;font-weight:700}
.pano-x{display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:10px}
.pano-x .c{border:1px solid var(--border);border-radius:12px;padding:11px 13px}
.pano-x .c b{font-size:14px}
.pano-x .bar{display:flex;gap:3px;margin:7px 0 5px}
.pano-x .bar i{flex:1;height:7px;border-radius:3px;background:var(--border)}
.pano-x .bar i.on{background:#0f6cbd}
.pano-x small{font-size:11.5px;color:var(--muted);line-height:1.5;display:block}
.pano-l{display:grid;grid-template-columns:repeat(auto-fit,minmax(330px,1fr));gap:12px}
.pano-l .c{border:1px solid var(--border);border-left:4px solid var(--lc);border-radius:12px;padding:12px 14px;display:flex;flex-direction:column;gap:6px}
.pano-l .h{display:flex;justify-content:space-between;align-items:baseline;gap:8px}
.pano-l .h b{font-size:14.5px}
.pano-l .h em{font-style:normal;font-size:12px;color:var(--lc);font-weight:800;white-space:nowrap}
.pano-l .m{font-size:12.5px;color:var(--muted);line-height:1.55}
.pano-l ul{margin:0;padding-left:17px;font-size:13px;line-height:1.6}
.pano-l li a{color:inherit;text-decoration:none;border-bottom:1px dotted var(--muted)}
.pano-l .so{font-size:12.5px;background:color-mix(in srgb,var(--lc) 9%,transparent);border-radius:8px;padding:6px 9px;line-height:1.55}
.pano-go{align-self:flex-start;font-size:12px;border:1px solid var(--border);background:transparent;border-radius:999px;padding:3px 10px;cursor:pointer;color:inherit}
.pano-do ol{margin:0;padding-left:20px;font-size:13.5px;line-height:1.75}
.pano-empty{color:var(--muted);font-size:13px}
</style>"""


def today():
    return datetime.now(KST).date()


def _json(p, d=None):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except Exception:
        return d


def _jsonl(name):
    try:
        return [json.loads(l) for l in (H / name).read_text(encoding="utf-8").splitlines() if l.strip()]
    except Exception:
        return []


def _plain(s):
    return re.sub(r"\s*:\s*네이버 블로그$", "", re.sub(r"<[^>]+>", "", s or "")).strip()


def _safe_url(u):
    return u if isinstance(u, str) and u.startswith("https://") else ""


def _li(t, u="", tail=""):
    u = _safe_url(u)
    body = f"<a href='{E(u)}' target='_blank' rel='noopener noreferrer'>{E(t)}</a>" if u else E(t)
    return f"<li>{body}{(' <small style=\"color:var(--muted)\">' + E(tail) + '</small>') if tail else ''}</li>"


def _rss_day(s, ref):
    """'2026-12-03' · '20261127T1' · 'Thu, 03 De'(잘린 RSS) → date. 못 읽으면 None."""
    m = re.match(r"(\d{4})-?(\d{2})-?(\d{2})", s or "")
    if m:
        try:
            return ref.replace(year=int(m.group(1)), month=int(m.group(2)), day=int(m.group(3)))
        except ValueError:
            return None
    m = re.search(r"(\d{1,2})\s+([A-Z][a-z])", s or "")
    if not m or m.group(2) not in MON:
        return None
    mo, dd = MON[m.group(2)], int(m.group(1))
    try:
        d = ref.replace(month=mo, day=dd)
    except ValueError:
        return None
    return d if d <= ref else d.replace(year=d.year - 1)


def _dedupe(rows, key="t", th=0.5):
    """같은 기사가 매체만 바꿔 여러 번 나오면 하나만 남긴다(단어 겹침 비율)."""
    out, toks = [], []
    for r in rows:
        w = set(re.findall(r"[가-힣A-Za-z0-9]{2,}", r.get(key) or ""))
        if w and any(len(w & o) / max(1, min(len(w), len(o))) >= th for o in toks):
            continue
        toks.append(w)
        out.append(r)
    return out


def _won(a):
    try:
        a = float(a)
    except Exception:
        return "-"
    return f"{a / 1e8:,.1f}억" if a >= 1e8 else f"{a / 1e4:,.0f}만"


def _briefing(td):
    for k in range(0, 3):
        b = _json(HERE / "briefings" / f"{(td + timedelta(days=1 - k)).isoformat()}.json")
        if b and (b.get("lead") or {}).get("headline"):
            return b
    return {}


def _news_ai():
    rows = _jsonl("news_ai.jsonl")
    return rows[-1] if rows else {}


DL_KO = {"ai": "AI", "credit": "학점·연수", "career": "진로", "humanities": "인문", "history": "역사", "science": "과학", "math": "수학", "rights": "교권",
         "care": "돌봄", "basic": "기초학력", "lesson": "수업", "neulbom": "늘봄", "inclusive": "통합·특수", "safety": "안전", "citizen": "시민",
         "leader": "리더십", "subject": "교과", "parent": "학부모"}


def field30(td):
    """최근 30일 교사 반응 — 여러 출처를 한 판으로 합쳐 '오르는 것·내리는 것·하는 말'을 본다(2026-12-10)."""
    out = {}
    # ① 검색 관심: 마지막 주 vs 앞 3주 평균
    tp = ((_json(H / "teacher_interest_trends.json", {}) or {}).get("datalab") or {}).get("topics") or {}
    mv = []
    for k, ser in tp.items():
        v = [x[1] for x in ser[-4:] if isinstance(x, list) and len(x) == 2]
        if len(v) == 4 and min(v) >= 2 and v[-1] >= 5:
            base = sum(v[:3]) / 3
            mv.append((DL_KO.get(k, k), v[-1], (v[-1] - base) / base * 100 if base else 0))
    out["up"] = sorted([m for m in mv if m[2] >= 10], key=lambda m: -m[2])[:4]
    out["down"] = sorted([m for m in mv if m[2] <= -10], key=lambda m: m[2])[:3]
    # ② 커뮤니티 화제: 최근 7일 하루 평균 vs 그 앞(30일 안) 하루 평균
    days = (_json(H / "teacher_pulse.json", {}) or {}).get("days") or {}
    d7, d30 = (td - timedelta(days=7)).isoformat(), (td - timedelta(days=30)).isoformat()
    rec, old = Counter(), Counter()
    nr = no = 0
    for d, v in days.items():
        if d < d30:
            continue
        c = rec if d >= d7 else old
        c.update(v.get("tp") or {})
        if d >= d7:
            nr += 1
        else:
            no += 1
    hot = []
    for k, n in rec.items():
        a, b = n / max(nr, 1), old.get(k, 0) / max(no, 1)
        if n >= 3:
            hot.append((k, n, a / b if b else 9.9))
    out["hot"] = sorted(hot, key=lambda h: (-h[2], -h[1]))[:4]
    out["pulse_days"] = nr + no
    # ③ 교사 포털에 대해 하는 말(긍·부정 표현)
    op = _json(H / "opinion_radar.json", {}) or {}
    kind = op.get("phrase_kind") or {}
    says = []
    for pf, v in (op.get("platforms") or {}).items():
        ph = v.get("phrases") or {}
        pos = max(((k, n) for k, n in ph.items() if kind.get(k) == "pos"), key=lambda x: x[1], default=None)
        neg = max(((k, n) for k, n in ph.items() if kind.get(k) == "neg"), key=lambda x: x[1], default=None)
        says.append((pf, v.get("n", 0), v.get("pos", 0), v.get("neg", 0), pos, neg))
    out["says"] = sorted(says, key=lambda x: -x[1])
    out["tone"] = op.get("tone") or {}
    out["tags"] = op.get("tags") or []
    out["recent"] = [r for r in op.get("recent") or [] if (r.get("d") or "") >= d30][:3]
    # ④ 교사 크리에이터 영상(30일, 조회수 순)
    ch = ((_json(H / "teacher_creator_trends.json", {}) or {}).get("youtube") or {}).get("channels") or []
    vids = [(c.get("title", ""), r.get("t", ""), r.get("v") or 0, r.get("id", "")) for c in ch for r in c.get("recent") or [] if (r.get("d") or "") >= d30]
    out["vids"] = sorted(vids, key=lambda x: -x[2])[:3]
    return out


def gather(td=None):
    td = td or today()
    d3, d7 = td - timedelta(days=3), td - timedelta(days=7)
    s3, s7 = d3.isoformat(), d7.isoformat()
    R = _json(H / "edutech_radar.json", {}) or {}
    radar = [{"t": _plain(i.get("title")), "u": i.get("orig") or i.get("url", ""), "d": (i.get("date") or "")[:10], "c": i.get("category") or ""}
             for i in R.get("items") or [] if (i.get("title") or "").strip()]
    radar3 = [r for r in radar if r["d"] >= s3]
    sig = _jsonl("edu_office_signals.jsonl")
    sig3 = [r for r in sig[-800:] if (_rss_day(r.get("d"), td) or td - timedelta(days=99)) >= d3]
    L = {}

    # 🌐 글로벌 AI·빅테크
    EDU_AI = r"AI|인공지능|디지털|에듀테크|교육|교사|학교"
    g = [r for r in radar if re.search(BIGTECH, r["t"]) and re.search(EDU_AI, r["t"]) and r["d"] >= s7]
    g += [{"t": _plain(r.get("t")), "u": r.get("u", ""), "d": (r.get("d") or "")[:10]} for r in sig3 if re.search(BIGTECH, r.get("t", "")) and re.search(EDU_AI, r.get("t", ""))]
    seen, gg = set(), []
    for r in sorted(g, key=lambda r: r["d"], reverse=True):
        if r["t"] not in seen:
            seen.add(r["t"])
            gg.append(r)
    gg = _dedupe(gg)
    L["global"] = {"n": len(gg), "items": gg[:4], "unit": "7일"}

    # 🏛️ 교육부(정책)
    moe = _dedupe(sorted([r for r in radar if re.search(r"교육부|국가교육위|교육부총리|교육발전특구|국회 교육", r["t"]) and r["d"] >= s3],
                         key=lambda r: r["d"], reverse=True))
    L["moe"] = {"n": len(moe), "items": moe[:4], "unit": "3일", "policy": sum(1 for r in radar3 if r["c"] == "정책")}

    # 🗺️ 교육청·지역
    by_sido = Counter(r.get("s") for r in sig3 if r.get("s"))
    tp = Counter(t for r in sig3 for t in r.get("tp") or [])
    plans = [r for r in sig3 if r.get("plan")]
    bids = [r for r in _jsonl("training_bids.jsonl") if (r.get("d") or "") >= s3]
    closing = sorted([r for r in _jsonl("training_bids.jsonl") if td.isoformat() <= (r.get("c") or "") <= (td + timedelta(days=7)).isoformat()], key=lambda r: r.get("c"))
    ords = [r for r in _jsonl("order_plans.jsonl") if (r.get("d") or "") >= s3]
    L["office"] = {"n": len(sig3), "sido": by_sido.most_common(4), "tp": tp.most_common(4), "plans": plans[:3],
                   "bids": len(bids), "bid_sum": sum(float(r.get("a") or 0) for r in bids), "bid_reg": Counter(r.get("r") for r in bids if r.get("r")).most_common(3),
                   "closing": closing[:4], "ords": len(ords), "items": _dedupe([{"t": _plain(r.get("t")), "u": r.get("u", "")} for r in (plans or sig3)[::-1]])[:4], "unit": "3일"}

    # 🎓 대학(교대·사범)
    P = (_json(H / "partner_news.json", {}) or {}).get("items") or {}
    def _named(org, t):  # 기관 이름이 제목에 직접 나온 기사만(검색어 잡음 제거)
        ks = {org, org.replace("교육대학교", "교대"), org.replace("대학교", "대"), re.sub(r"\s.*$", "", org)}
        return any(k and len(k) >= 3 and k in (t or "") for k in ks)
    uni = sorted([dict(x, org=k) for k, v in P.items() if v.get("kind") == "univ" for x in (v.get("items") or []) if _named(k, x.get("t"))
                  if (x.get("d") or "") >= (td - timedelta(days=14)).isoformat() and re.search(r"교원|교사|예비교원|연수|교육과|사범|AI|인공지능|디지털|에듀테크|교육청|(?<!대)학교|교과|수업", (x.get("t") or "").replace(k, ""))],
                 key=lambda r: r.get("d", ""), reverse=True)
    uni = _dedupe(uni)
    L["univ"] = {"n": len(uni), "items": uni[:4], "unit": "14일", "rival": [r for r in uni if re.search(r"YBM|천재|미래엔|동아|아이스크림|티처빌|에듀니티", r.get("t", ""))][:2]}
    # 교육 기업 소식(경쟁·협력사) — 경쟁사 층에 붙인다
    biz = _dedupe(sorted([dict(x, org=k) for k, v in P.items() if v.get("kind") == "company" for x in (v.get("items") or [])
                          if (x.get("d") or "") >= s7 and re.search(r"교사|교원|연수|교과서|수업|AI|인공지능|에듀테크|플랫폼|강좌|교육청|(?<!대)학교", x.get("t") or "")], key=lambda r: r.get("d", ""), reverse=True))

    # 🏢 경쟁사
    nc = [r for r in _jsonl("competitor_new_courses.jsonl") if (r.get("first_seen") or "") >= s7]
    ev = [r for r in _jsonl("competitor_events.jsonl") if (r.get("first_seen") or "") >= s7 and not r.get("seed")]
    ow = [r for r in _jsonl("org_watch.jsonl") if (r.get("date") or "") >= s7 and r.get("kind") == "contract"]
    wins = [r for r in _jsonl("competitor_wins.jsonl") if (r.get("date") or "") >= (td - timedelta(days=30)).isoformat()]
    ntopic = Counter(n for r in nc for n, rx in TOPICS if re.search(rx, r.get("title") or ""))
    L["comp"] = {"n": len(nc) + len(ev) + len(ow) + len(biz), "nc": Counter(r.get("company") for r in nc).most_common(4), "ntopic": ntopic.most_common(3),
                 "ev": ev[:3], "ow": Counter(r.get("org") for r in ow).most_common(3), "ow_sum": sum(float(r.get("amount") or 0) for r in ow),
                 "wins": wins[:3], "biz": biz[:3], "unit": "7일"}

    # 🏫 학교·교사 현장
    tpulse = _json(H / "teacher_pulse.json", {}) or {}
    op = _json(H / "opinion_radar.json", {}) or {}
    L["field"] = {"head": (tpulse.get("msg") or {}).get("head", ""), "lines": (tpulse.get("msg") or {}).get("lines") or [],
                  "rise": [w for w in ((tpulse.get("trend") or {}).get("w") or []) if w.get("n", 0) >= 2 * max(w.get("base") or 0, 1)][:4],
                  "want": (tpulse.get("msg") or {}).get("want") or [], "share": op.get("share") or [], "gen": tpulse.get("generated", "")}

    # 📚 교재·교과서 출판사
    PUB = r"비상교육|비바샘|천재교육|천재교과서|T셀파|미래엔|엠티처|동아출판|두클래스|지학사|YBM|아이스크림미디어|창비교육|금성출판|좋은책신사고|신사고|NE능률|능률|해냄|교학사|씨마스|발행기관|검정|교과서\s?(채택|선정|개발|발행)|AI\s?교과서|디지털교과서|참고서|문제집"
    pub = _dedupe(sorted([r for r in radar if r["d"] >= s7 and (r["c"] in ("교과서", "AIDT") or re.search(PUB, r["t"]))
                          and not re.search(r"리트 만점|구치소|교도소|태극기", r["t"])], key=lambda r: r["d"], reverse=True))
    pub += _dedupe(sorted([dict(x, org=k) for k, v in P.items() if k in ("천재교육", "창비교육", "아이스크림미디어") for x in (v.get("items") or [])
                           if (x.get("d") or "") >= s7], key=lambda r: r.get("d", ""), reverse=True))[:2]
    wk = (op.get("weekly") or {}) if (op := _json(H / "opinion_radar.json", {}) or {}) else {}
    mom = []
    for br, ser in wk.items():
        v = [n for _, n in sorted(ser.items())]
        if len(v) >= 3:  # 마지막 주는 진행 중이라 그 앞 두 주를 비교
            mom.append((br, v[-2], v[-2] - v[-3]))
    eco = (_jsonl("teacher_eco_changes.jsonl") or [{}])[-1]
    portal = [(i.get("co"), i.get("svc"), (i.get("new_titles") or [""])[0]) for i in eco.get("items") or []
              if i.get("co") in ("비상", "미래엔", "천재", "동아", "지학사", "아이스크림") and i.get("new_titles")]
    L["pub"] = {"n": len(pub), "items": pub[:5], "mom": sorted(mom, key=lambda x: -x[1]), "portal": portal[:4], "eco_d": eco.get("d", ""), "unit": "7일"}

    # 🌱 나의 성장 — 교육부 정책 2주 공부거리(주제별)
    moe14 = _dedupe(sorted([r for r in radar if re.search(r"교육부|국가교육위|교육부총리|국무회의|시행령|법\s?개정|국정과제", r["t"]) and r["d"] >= (td - timedelta(days=14)).isoformat()
                            and not re.search(r"장관상|표창|수상|우수\s?사례|공모전|경진대회", r["t"])],
                           key=lambda r: r["d"], reverse=True))
    grow = {}
    for r in moe14:
        name = ("예산·제도" if re.search(r"예산|교부금|재정|법\s?개정|개정안|시행령|조직", r["t"]) else
                next((n for n, rx in TOPICS if re.search(rx, r["t"])), "기타 정책"))
        grow.setdefault(name, []).append(r)
    L["grow"] = {"n": len(moe14), "by": sorted(grow.items(), key=lambda x: -len(x[1]))}

    # 교차 신호: 주제가 몇 개 층에 동시에 나오는가
    layer_txt = {
        "글로벌": [r["t"] for r in gg],
        "교육부": [r["t"] for r in moe] + [r["t"] for r in radar3 if r["c"] == "정책"],
        "교육청": [r.get("t", "") for r in sig3] + [r.get("t", "") for r in bids],
        "대학": [r.get("t", "") for r in uni],
        "경쟁사": [r.get("title", "") for r in nc] + [r.get("title", "") for r in ev] + [r.get("t", "") for r in ow] + [r.get("t", "") for r in biz],
        "출판사": [r.get("t", "") for r in pub] + [x[2] for x in portal],
        "현장": [L["field"]["head"]] + L["field"]["lines"] + [w.get("t", "") for w in L["field"]["want"]] + [w.get("k", "") for w in L["field"]["rise"]],
    }
    cross = []
    for name, rx in TOPICS:
        hits = {ly: sum(1 for t in ts if re.search(rx, t or "")) for ly, ts in layer_txt.items()}
        on = [ly for ly, n in hits.items() if n]
        if len(on) >= 2:
            cross.append({"topic": name, "layers": on, "hits": hits, "total": sum(hits.values())})
    cross.sort(key=lambda c: (len(c["layers"]), c["total"]), reverse=True)
    L["f30"] = field30(td)
    return {"td": td, "brief": _briefing(td), "ai": _news_ai(), "L": L, "cross": cross[:6], "layers": list(layer_txt)}


def _layer(icon, name, color, metric, meta, items, so, pane):
    ul = "<ul>" + "".join(items) + "</ul>" if items else "<p class='pano-empty'>새 소식 없음</p>"
    go = f"<button type='button' class='pano-go' onclick='admPane(\"{pane}\")'>자세히 → </button>" if pane else ""
    return (f"<div class='c' style='--lc:{color}'><div class='h'><b>{icon} {E(name)}</b><em>{E(metric)}</em></div>"
            + (f"<div class='m'>{meta}</div>" if meta else "") + ul + (f"<div class='so'>{so}</div>" if so else "") + go + "</div>")


STALE_M = 30  # 수동 자료는 30일 넘으면 갱신 제안(신선도 표의 '오래됨' 90일보다 이르게)


def refresh_suggest():
    """신선도 표에서 갱신이 필요한 자료를 모아 할 일로 바꾼다(0 AI 호출, 2026-12-11 사용자 지시 '오래된 자료 최신화 자동 제안')."""
    try:
        import freshness
        T = freshness.tabs()
    except Exception:  # noqa: BLE001
        return []
    seen, out = set(), []
    for _tab, items in T.get("tabs", {}).items():
        for x in items:
            lab, st, age, cad = x.get("l"), x.get("state"), x.get("age"), x.get("cad")
            if lab in seen:
                continue
            if cad == "수시" and (age or 0) >= STALE_M:
                act = "새 내부 자료(파일)를 채팅에 올리면 Claude 갱신" if x.get("in") else f"채팅에 '{lab} 최신화해줘' → Claude 가 공개 자료로 갱신"
                lv = 1 if age < 90 else 2
            elif st in ("지연", "중단", "없음"):
                act, lv = "수집 점검 필요 — 다음 실행에서 자동 재시도, 이틀 넘으면 알림", 3 if st != "지연" else 2
            else:
                continue
            seen.add(lab)
            out.append((lv, age or 0, lab, x.get("at") or "-", cad, act))
    return sorted(out, key=lambda r: (-r[0], -r[1]))


def build(sec=None):
    sec = sec or (lambda t, d, b: f"<section class='panel'><p class='panel-title'>{t}</p><p class='panel-desc'>{d}</p>{b}</section>")
    G = gather()
    td, L, b, ai = G["td"], G["L"], G["brief"], G["ai"]
    lead = b.get("lead") or {}
    kws = ai.get("keywords") or []
    top = ("<div class='pano-top'><div class='k'>" + E(f"{td.isoformat()} · 오늘의 큰 줄기") + (f" · {E(lead.get('kicker', ''))}" if lead.get("kicker") else "") + "</div>"
           + f"<h3>{E(_plain(lead.get('headline')) or '데이터 준비 중')}</h3>"
           + (f"<p>{E(_plain(lead.get('lede')))}</p>" if lead.get("lede") else "")
           + ("<div class='pano-kw'>" + "".join(f"<span>#{E(k)}</span>" for k in kws[:6]) + "</div>" if kws else "")
           + (f"<p style='margin-top:9px;font-size:12.5px'><b>주의</b> {E(ai.get('risk'))}</p>" if ai.get("risk") else "") + "</div>")

    # 교차 신호(흐름·맥락)
    lys = G["layers"]
    if G["cross"]:
        cx = "<div class='pano-x'>" + "".join(
            f"<div class='c'><b>{E(c['topic'])}</b> <small style='display:inline'>{len(c['layers'])}/{len(lys)}층 · {c['total']}건</small>"
            + "<div class='bar'>" + "".join(f"<i class='{'on' if ly in c['layers'] else ''}' title='{E(ly)} {c['hits'][ly]}'></i>" for ly in lys) + "</div>"
            + f"<small>{E(' → '.join(f'{ly} {c['hits'][ly]}' for ly in c['layers']))}</small></div>" for c in G["cross"]) + "</div>"
        c0 = G["cross"][0]
        cx_lead = (f"<p style='margin:0 0 10px;font-size:13.5px;line-height:1.6'>오늘 가장 넓게 번진 주제는 <b>{E(c0['topic'])}</b>입니다 — "
                   f"{E('·'.join(c0['layers']))}에서 함께 보입니다. 위(글로벌·교육부)에서 시작해 아래(교육청·현장)까지 내려온 주제일수록 "
                   "발주·수강 수요로 이어질 가능성이 큽니다.</p>")
    else:
        cx, cx_lead = "<p class='pano-empty'>데이터 준비 중</p>", ""

    # 층별 카드
    gl, mo, of, un, co, fi = (L[k] for k in ("global", "moe", "office", "univ", "comp", "field"))
    imp = {i.get("news", ""): i.get("impact", "") for i in b.get("implications") or []}
    imp0 = next(iter(imp.values()), "")
    cards = [
        _layer("🌐", "글로벌 AI·빅테크", "#7c3aed", f"{gl['n']}건 · {gl['unit']}", "",
               [_li(r["t"], r.get("u"), r.get("d", "")) for r in gl["items"]],
               "빅테크의 교사 대상 움직임은 무료 연수·도구 배포로 시장 기대치를 끌어올립니다 — 우리 AI 과정의 '수업 적용' 차별점을 점검하세요." if gl["n"] else "", "intel"),
        _layer("🏛️", "교육부·정책", "#0f6cbd", f"{mo['n']}건 · {mo['unit']}", f"정책 분류 소식 {mo['policy']}건(3일)",
               [_li(r["t"], r.get("u"), r.get("d", "")) for r in mo["items"]],
               E(imp0) if imp0 else "", "bud27"),
        _layer("🗺️", "교육청·지역", "#0369a1", f"소식 {of['n']} · 입찰 {of['bids']}",
               E(" · ".join(f"{s} {n}" for s, n in of["sido"]) or "-")
               + (" | 주제 " + E(", ".join(f"{TP_KO.get(t, t)} {n}" for t, n in of["tp"])) if of["tp"] else "") + (f" | 입찰 {_won(of['bid_sum'])} ({E(', '.join(f'{r} {n}' for r, n in of['bid_reg']))})" if of["bids"] else "")
               + (f" | 발주계획 {of['ords']}건" if of["ords"] else ""),
               [_li(r["t"], r.get("u")) for r in of["items"]],
               ("<b>7일 안 마감</b> " + E(" / ".join(f"{(r.get('c') or '')[5:]} {(r.get('o') or '')[:14]} {_won(r.get('a'))}" for r in of["closing"]))) if of["closing"] else "", "edu"),
        _layer("🎓", "대학(교대·사범)", "#0e7a6e", f"{un['n']}건 · {un['unit']}", "",
               [_li(r.get("t", ""), r.get("u"), f"{r.get('org', '')[:6]} {r.get('d', '')[5:]}") for r in un["items"]],
               ("<b>경쟁사 대학 제휴</b> " + E(" / ".join(r.get("t", "")[:40] for r in un["rival"]))) if un["rival"] else "", "intel"),
        _layer("🏢", "국내 경쟁사", "#b91c1c", f"{co['n']}건 · {co['unit']}",
               ("신규 강좌 " + E(", ".join(f"{c} {n}" for c, n in co["nc"])) if co["nc"] else "신규 강좌 없음")
               + (f" | 수주 {E(', '.join(f'{o} {n}' for o, n in co['ow']))} ({_won(co['ow_sum'])})" if co["ow"] else ""),
               [_li(f"[{r.get('company', '')}] {r.get('title', '')}", "", (r.get("period") or "")[:23]) for r in co["ev"]]
               + [_li(f"[{r.get('competitor', '')}] {r.get('course', '')}", "", f"{r.get('region', '')} {_won(r.get('amount'))}") for r in co["wins"][:2]]
               + [_li(r.get("t", ""), r.get("u"), r.get("d", "")[5:]) for r in co["biz"][:2]],
               ("<b>신규 강좌 주제</b> " + E(", ".join(f"{t} {n}" for t, n in co["ntopic"]))) if co["ntopic"] else "", "comp"),
        _layer("🏫", "학교·교사 현장", "#c2410c", f"{E(fi['gen'][5:]) or '-'} 기준", E(fi["head"]),
               [_li(x) for x in fi["lines"][:3]],
               (("<b>급상승</b> " + E(", ".join(w.get("k", "") for w in fi["rise"]))) if fi["rise"] else "")
               + ((" | <b>교과서 언급 점유</b> " + E(" · ".join(f"{s.get('brand')} {s.get('pct')}%" for s in fi["share"][:3]))) if fi["share"] else ""), "pulse"),
    ]
    pb = L["pub"]
    cards.insert(5, _layer("📚", "교재·교과서 출판사", "#9333ea", f"{pb['n']}건 · {pb['unit']}",
               ("교사 언급(지난주) " + E(" · ".join(f"{b} {n}({'+' if d >= 0 else ''}{d})" for b, n, d in pb["mom"]))) if pb["mom"] else "",
               [_li(r.get("t", ""), r.get("u"), (r.get("d") or "")[5:]) for r in pb["items"]],
               ("<b>교사 포털 새 메뉴·배너</b>(" + E(pb["eco_d"][5:]) + ") " + E(" / ".join(f"{s}: {t[:22]}" for _, s, t in pb["portal"]))) if pb["portal"] else "", "tb3"))
    layers = "<div class='pano-l'>" + "".join(cards) + "</div>"

    # 🌱 나의 성장 — 교육부 정책 공부(2주)
    WHY = {"AI·디지털": "AI 교과서·디지털 자료 정책은 교원연수 수요의 가장 큰 축입니다. 예산·보급 일정이 곧 연수 발주 일정입니다.",
           "평가 혁신": "평가 제도 변화는 교사가 '당장 써야 하는' 역량이라 수강 전환이 빠릅니다. 시행 시점과 대상 학교급을 확인하세요.",
           "학교 안전·생활지도": "법정 의무연수로 이어지는지가 핵심입니다. 의무화 여부·이수 시간 규정을 확인하세요.",
           "기초학력·문해": "국가 책임 기초학력 정책은 지역 교육청 사업으로 내려옵니다. 시도별 예산 편성과 함께 보세요.",
           "진로·진학": "대입·고교학점제 변화는 고교 교사 연수 수요를 만듭니다. 적용 학년도를 확인하세요.",
           "늘봄·돌봄": "늘봄 인력·프로그램 연수는 B2G 위탁 발주로 이어집니다. 운영 주체(교육청·지자체)를 확인하세요.",
           "독서·인문": "인문·독서 정책은 비상의 강점 분야와 맞닿습니다. 연계 과정 기획 근거로 씁니다.",
           "예산·제도": "교육 예산과 교부금·법 개정은 1년 뒤 발주 규모를 정합니다. 증감 항목이 연수·디지털 사업인지 확인하세요.",
           "기타 정책": "직접 연수 수요가 보이지 않아도 조직·예산·제도 흐름을 이해하는 배경지식입니다."}
    gw = L["grow"]
    if gw["by"]:
        gcards = "".join(
            f"<div class='c' style='--lc:#15803d'><div class='h'><b>{E(name)}</b><em>{len(rows)}건</em></div>"
            f"<div class='m'>{E(WHY.get(name, WHY['기타 정책']))}</div><ul>"
            + "".join(_li(r["t"], r.get("u"), r["d"][5:]) for r in rows[:4]) + "</ul></div>" for name, rows in gw["by"][:6])
        pick = gw["by"][0][1][0]
        q = ("<div class='pano-top' style='margin-bottom:12px'><div class='k'>이번 주 꼭 읽을 1건</div>"
             f"<h3 style='font-size:16px'>{E(pick['t'])}</h3>"
             "<p><b>스스로 묻기</b> ① 이 정책의 예산·시행 시점은? ② 어느 학교급·교사가 대상인가? ③ 우리 연수원이 6개월 안에 낼 수 있는 과정·제안은?</p></div>")
        grow_html = q + "<div class='pano-l'>" + gcards + "</div>"
    else:
        grow_html = "<p class='pano-empty'>데이터 준비 중</p>"


    # 📣 최근 30일 교사 반응(여러 출처를 한 판으로)
    f = L["f30"]
    pct = lambda x: f"{'+' if x >= 0 else ''}{x:.0f}%"
    col = []
    col.append("<div class='c' style='--lc:#0e7a6e'><div class='h'><b>🔎 관심이 오르내리는 주제</b><em>검색 관심 · 4주</em></div>"
               + ("<ul>" + "".join(f"<li><b>▲ {E(n)}</b> {pct(c)}</li>" for n, _, c in f["up"]) + "".join(f"<li>▼ {E(n)} {pct(c)}</li>" for n, _, c in f["down"]) + "</ul>"
                  if f["up"] or f["down"] else "<p class='pano-empty'>큰 변화 없음</p>")
               + "<div class='m'>마지막 주를 앞 3주 평균과 비교했습니다(±10% 이상만).</div></div>")
    col.append("<div class='c' style='--lc:#c2410c'><div class='h'><b>💬 교사 커뮤니티 화제</b><em>" + E(f"최근 7일 · {f['pulse_days']}일 자료") + "</em></div>"
               + ("<ul>" + "".join(f"<li><b>{E(k)}</b> {n}건 · 평소의 {r:.1f}배</li>" if r < 9 else f"<li><b>{E(k)}</b> {n}건 · 새로 등장</li>" for k, n, r in f["hot"]) + "</ul>"
                  if f["hot"] else "<p class='pano-empty'>데이터 준비 중</p>") + "</div>")
    tone = f["tone"]
    tsum = (tone.get("긍정", 0) or 0) + (tone.get("부정", 0) or 0)
    col.append("<div class='c' style='--lc:#9333ea'><div class='h'><b>🗣️ 교사들이 포털에 대해 하는 말</b><em>30일"
               + (f" · 긍정 {round(100 * tone.get('긍정', 0) / tsum)}%" if tsum else "") + "</em></div><ul>"
               + "".join(f"<li><b>{E(pf)}</b> {n}건"
                         + (f" · 👍 {E(pos[0])}" if pos else "") + (f" · 👎 {E(neg[0])}" if neg else "") + "</li>"
                         for pf, n, _, _, pos, neg in f["says"][:6]) + "</ul>"
               + (("<div class='m'>많이 나온 말: " + E(", ".join(f"{t} {n}" for t, n in f["tags"][:4])) + "</div>") if f["tags"] else "") + "</div>")
    col.append("<div class='c' style='--lc:#7c3aed'><div class='h'><b>▶️ 많이 본 교사 크리에이터 영상</b><em>30일 · 조회수 순</em></div>"
               + ("<ul>" + "".join(_li(f"{t[:46]}", f"https://www.youtube.com/watch?v={vid}" if re.fullmatch(r"[\w-]{6,20}", vid or "") else "", f"{c[:12]} · {v:,}회")
                                   for c, t, v, vid in f["vids"]) + "</ul>" if f["vids"] else "<p class='pano-empty'>데이터 준비 중</p>")
               + (("<div class='m'>화제 글: " + " / ".join(_li(r.get("t", "")[:50], r.get("u"))[4:-5] for r in f["recent"][:2]) + "</div>") if f["recent"] else "") + "</div>")
    so = []
    if f["up"]:
        so.append(f"검색 관심은 <b>{E(f['up'][0][0])}</b>({pct(f['up'][0][2])})가 가장 많이 올랐고")
    if f["hot"]:
        so.append(f"커뮤니티에서는 <b>{E(f['hot'][0][0])}</b> 이야기가 늘었습니다")
    f30_html = ((f"<p style='margin:0 0 10px;font-size:13.5px;line-height:1.6'>{', '.join(so)}. 둘이 같은 방향이면 다음 달 수강 수요로 이어질 가능성이 큽니다.</p>" if so else "")
                + "<div class='pano-l'>" + "".join(col) + "</div>")

    # 오늘 할 일(규칙)
    todo = []
    if of["closing"]:
        r = of["closing"][0]
        todo.append(f"<b>입찰 마감 대응</b> — {E((r.get('c') or '')[5:])} 마감 {E(r.get('t', '')[:42])} ({E(_won(r.get('a')))}) 참여 여부 확인")
    if G["cross"]:
        c0 = G["cross"][0]
        todo.append(f"<b>{E(c0['topic'])}</b> 교차 신호 {len(c0['layers'])}층 — 이 주제의 우리 과정·홍보 문구가 오늘 소식과 맞는지 점검")
    if co["ntopic"]:
        todo.append(f"<b>경쟁사 신규 강좌</b> {E(co['ntopic'][0][0])} {co['ntopic'][0][1]}건 — 동일 주제 우리 과정 유무·가격 비교(경쟁사 변화 칸)")
    if ai.get("sales_brief"):
        todo.append(f"<b>영업 한 마디</b> — {E(ai['sales_brief'])}")
    # 2026-12-11 U1: 2027 시즌(12~2월) — 새 업무계획 기사·예산 세부 보완
    try:
        import season_watch as _sw
        if _sw.in_season(td):
            for r in _sw.fresh_todo(td):
                todo.insert(0, f"<b>📅 {E(r.get('s',''))} 2027 계획 공개</b> — {E(r.get('t','')[:44])} · 우리 2027 과정 주제와 맞춰 보기(교육청 인사이트 칸)")
            todo.append("<b>📅 2027 예산 세부</b> — 교육부 사업별 설명자료가 나오면 예산 해석 칸 분야별 세부 보완")
    except Exception as e:  # noqa: BLE001
        print(f"[경고] 시즌 할 일 추가 실패: {type(e).__name__}")
    # 2026-12-11 컨설팅④: 기획서 다음 날짜가 지났거나 3일 안이면 맨 앞에
    try:
        import owner_messages as _om
        for idea, st, ow, nx, act, left in _om.tracks(td):
            if left <= 3:
                todo.insert(0, f"<b>{'⏰ 기한 지남' if left < 0 else '📌 기획 다음 단계'}</b> — {E(idea[:34])} [{E(st)}] {E(nx[5:])}: {E(act)}")
        # 컨설팅①: 매월 1~7일은 내부 자료 투입 주간
        if td.day <= 7:
            need = [x[2] for x in refresh_suggest() if "내부 자료" in x[5]]
            if need:
                todo.insert(0, f"<b>📥 이번 달 내부 자료 투입 주간</b> — {E(', '.join(need[:4]))}{' 외' if len(need) > 4 else ''} 파일을 채팅에 올리면 갱신(가상 이사회 전)")
    except Exception as e:  # noqa: BLE001
        print(f"[경고] 판세 할 일 추가 실패: {type(e).__name__}")
    try:  # 2026-12-13 네이버 신호: 교사 관심 급상승(최근 7일 ÷ 앞 4주 ≥ 1.5배)
        for t in reversed(__import__("naver_signals").rising_todo()):
            todo.insert(0, t)
    except Exception as e:  # noqa: BLE001
        print(f"[경고] 급상승 알림 실패: {type(e).__name__}")
    do = "<div class='pano-do'><ol>" + "".join(f"<li>{t}</li>" for t in todo[:6]) + "</ol></div>" if todo else "<p class='pano-empty'>데이터 준비 중</p>"

    RS = refresh_suggest()
    rs_html = ("<div class='tbl-wrap'><table style='width:100%;border-collapse:collapse;font-size:12.8px'><thead><tr>"
               + "".join(f"<th style='text-align:left;padding:5px 7px;border-bottom:1px solid var(--border)'>{c}</th>" for c in ("자료", "기준일", "경과", "주기", "제안"))
               + "</tr></thead><tbody>"
               + "".join(f"<tr><td style='padding:5px 7px;border-bottom:1px solid var(--border)'><b style='color:{('#64748b', '#0f6cbd', '#c2410c', '#b91c1c')[lv]}'>{E(lab)}</b></td>"
                         f"<td style='padding:5px 7px;border-bottom:1px solid var(--border)'>{E(at)}</td><td style='padding:5px 7px;border-bottom:1px solid var(--border)'>{age}일</td>"
                         f"<td style='padding:5px 7px;border-bottom:1px solid var(--border)'>{E(cad)}</td><td style='padding:5px 7px;border-bottom:1px solid var(--border)'>{E(act)}</td></tr>"
                         for lv, age, lab, at, cad, act in RS[:12])
               + "</tbody></table></div>" + (f"<p class='pano-empty'>외 {len(RS) - 12}건</p>" if len(RS) > 12 else "")) if RS else "<p class='pano-empty'>모든 자료가 주기 안에 있습니다.</p>"
    return (CSS + "<div class='pano'>" + top
            + sec("🔗 교차 신호 — 오늘 여러 층에 함께 나온 주제", "글로벌·교육부·교육청·대학·경쟁사·출판사·현장 7층 가운데 몇 층에서 같은 주제가 보이는지. 칸 하나가 한 층입니다.", cx_lead + cx)
            + sec("🧭 층별 판세", "위에서 아래로 — 글로벌 흐름 → 정책 → 교육청 발주 → 대학 → 경쟁사 대응 → 교재·교과서 출판사 → 교실 현장. '자세히'를 누르면 해당 칸으로 이동합니다.", layers)
            + sec("📣 최근 30일 교사 반응", "검색 관심·교사 커뮤니티·교사 포털 후기·크리에이터 영상을 한 판으로 합쳐, 오르는 것·내리는 것·교사들이 하는 말을 봅니다.", f30_html)
            + sec("✅ 오늘 볼 것 3~4가지", "위 판세에서 바로 움직일 일만 골랐습니다. 맨 위는 기록장에서 다음 날짜가 지났거나 3일 안인 기록입니다.", "<div id='panoNotes'></div>" + do)
            + sec(f"🔄 갱신 제안 {len(RS)}건 — 오래된 자료", f"매일 자동 점검: 매일·매주 자료는 주기를 넘기면, 수시(사람이 정리한) 자료는 {STALE_M}일이 지나면 여기에 올라옵니다. 빨강·주황부터.", rs_html)
            + sec("🌱 나의 성장 — 교육부 정책 공부(최근 2주)", "정책을 주제별로 묶고, 연수원 경영자가 왜 알아야 하는지 한 줄씩 붙였습니다. 하루 한 묶음씩 읽으면 2주에 한 바퀴 돕니다.", grow_html)
            + "</div>")


if __name__ == "__main__":
    out = HERE / "_pano_preview.html"
    out.write_text("<meta charset='utf-8'><div style='--border:#ddd;--muted:#666;font-family:sans-serif;max-width:1200px;margin:auto'>" + build() + "</div>", encoding="utf-8")
    print("미리보기:", out)
