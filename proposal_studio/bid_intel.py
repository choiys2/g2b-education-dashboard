#!/usr/bin/env python3
"""
입찰 인텔리전스 — 대시보드가 모은 공개 조달 데이터로 공고별 '전략 묶음'을 만든다.

  python -m proposal_studio.bid_intel snapshot <out.json> [--days 120]   최근 공고 전체 + 레이더
  python -m proposal_studio.bid_intel one "<사업명>" "<발주기관>" [예산원]  한 건(채팅·직접 RFP용)

원천(history/, 모두 공개 조달·보도 자료): training_bids.jsonl(연수 입찰공고), keris_procurement.json(KERIS 공고·개찰·낙찰·참여사),
competitor_wins.jsonl·competitor_contracts.jsonl(경쟁사 수주), edu_office_signals.jsonl(교육청 보도), order_plans.jsonl(발주계획).
결과에는 개인정보가 없다(업체명·기관명·금액·날짜만). 노출: 관리 탭(암호화)과 비공개 아티팩트에만.
"""
import json
import math
import re
import statistics
import sys
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
H = ROOT / "history"
OURS = ("비상교육", "비바샘", "비상")
STOP = set("""용역 운영 사업 위탁 연수 계약 년 년도 및 의 을 를 위한 대상 관련 추진 지원 수의시담 긴급 재공고 공고 기타 등 차 회 개 명
교육 교육청 교육지원청 학교 2023 2024 2025 2026 2027 2028""".split())
DOMAIN = ["교원", "교사", "연수", "직무", "원격", "집합", "독서", "인문", "AI", "디지털", "에듀테크", "수업", "역량", "강화", "선도",
          "콘텐츠", "프로그램", "캠프", "학생", "진로", "체험", "교과서", "AIDT", "교실혁명", "컨설팅", "연구", "개발"]


def _jl(name):
    p = H / name
    if not p.exists():
        return []
    out = []
    for line in p.read_text(encoding="utf-8").splitlines():
        try:
            out.append(json.loads(line))
        except Exception:  # noqa: BLE001
            pass
    return out


def toks(s):
    s = re.sub(r"\d{4}\.?", " ", str(s or ""))
    ws = re.findall(r"[A-Za-z]{2,}|[가-힣]{2,}", s)
    out = set()
    for w in ws:
        if w in STOP:
            continue
        out.add(w)
        if len(w) >= 4 and re.fullmatch(r"[가-힣]+", w):  # 합성어는 2자 조각도(교원역량강화 → 교원·역량·강화)
            out.update(w[i:i + 2] for i in range(0, len(w) - 1, 2) if w[i:i + 2] not in STOP)
    return out


def _f(x):
    try:
        v = float(str(x).replace(",", ""))
        return v if v > 0 else None
    except Exception:  # noqa: BLE001
        return None


def _org_short(o):
    o = str(o or "")
    m = re.search(r"([가-힣]+(?:교육청|교육원|연수원|학술정보원|진흥원|재단|공단|대학교|교육부))", o)
    return m.group(1) if m else o[:12]


def corpus():
    """통합 기록: {k,t,org,d,amt,winner,rate,n,src,method}"""
    recs = []
    kp = {}
    try:
        kp = json.loads((H / "keris_procurement.json").read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        pass
    bids, awards, opening, parts = kp.get("bids", {}), kp.get("awards", {}), kp.get("opening", {}), kp.get("participants", {})
    for k, b in bids.items():
        a, o = awards.get(k, {}), opening.get(k, {})
        recs.append({"k": k, "t": b.get("t"), "org": b.get("ntce") or "한국교육학술정보원", "d": b.get("d"), "amt": b.get("budget"),
                     "winner": a.get("winner") or o.get("first") or "", "rate": _f(a.get("rate") or o.get("first_rate")),
                     "n": a.get("n") or o.get("n"), "method": b.get("method"), "src": "KERIS", "close": b.get("close"),
                     "parts": [p.get("corp") for p in parts.get(k, [])][:8], "u": b.get("url")})
    for w in _jl("competitor_wins.jsonl"):
        recs.append({"k": w.get("_key"), "t": str(w.get("course", "")).strip(), "org": w.get("org"), "d": w.get("date"),
                     "amt": _f(w.get("amount")), "winner": w.get("competitor"), "rate": _f(w.get("rate")), "n": None,
                     "method": "경쟁", "src": "경쟁사 낙찰"})
    for c in _jl("competitor_contracts.jsonl"):
        recs.append({"k": c.get("k"), "t": c.get("course"), "org": c.get("org"), "d": c.get("date"), "amt": c.get("amount"),
                     "winner": c.get("competitor"), "rate": None, "n": None, "method": c.get("method"), "src": "경쟁사 계약"})
    seen, out = set(), []
    for r in recs:
        key = (r["k"], r["winner"])
        if r["k"] and key in seen:
            continue
        seen.add(key)
        r["_t"] = toks(r["t"])
        out.append(r)
    return out


def _idf(recs):
    df = Counter()
    for r in recs:
        df.update(r["_t"])
    n = len(recs) or 1
    return {w: math.log((n + 1) / (c + 0.5)) for w, c in df.items()}


def _sim(a, b, idf):
    inter = a & b
    if not inter:
        return 0.0
    num = sum(idf.get(w, 3.0) for w in inter)
    den = math.sqrt(sum(idf.get(w, 3.0) for w in a) * sum(idf.get(w, 3.0) for w in b)) or 1
    return num / den


def _q(xs, p):
    xs = sorted(xs)
    if not xs:
        return None
    i = (len(xs) - 1) * p
    lo, hi = math.floor(i), math.ceil(i)
    return round(xs[lo] + (xs[hi] - xs[lo]) * (i - lo), 2)


def intel(title, org="", budget=None, close=None, recs=None, idf=None, signals=None, bids=None, self_key=None):
    recs = recs if recs is not None else corpus()
    idf = idf or _idf(recs)
    tt = toks(title)
    oshort = _org_short(org)
    scored = []
    for r in recs:
        if (self_key and r["k"] == self_key) or str(r.get("t") or "").strip() == str(title).strip():
            continue
        s = _sim(tt, r["_t"], idf) + (0.15 if oshort and oshort in str(r.get("org", "")) else 0)
        if s >= 0.18:
            scored.append((s, r))
    scored.sort(key=lambda x: -x[0])
    sim = scored[:12]
    # 경쟁사: 유사 사업 낙찰·참여
    wins, appear, rates_by = Counter(), Counter(), defaultdict(list)
    for s, r in scored[:40]:
        if r.get("winner"):
            wins[r["winner"]] += 1
            if r.get("rate"):
                rates_by[r["winner"]].append(r["rate"])
        for p in r.get("parts") or []:
            appear[p] += 1
    names = set(wins) | set(appear)
    comp = sorted(({"name": n, "wins": wins[n], "bids": max(appear[n], wins[n]),
                    "rate": round(statistics.mean(rates_by[n]), 2) if rates_by[n] else None,
                    "ours": any(o in n for o in OURS)} for n in names), key=lambda x: (-x["wins"], -x["bids"]))[:8]
    rates = [r["rate"] for s, r in scored[:40] if r.get("rate") and 40 <= r["rate"] < 100]
    if len(rates) < 4:  # 유사 사업이 적으면 같은 계열(경쟁 입찰 용역) 전체로
        rates = [r["rate"] for r in recs if r.get("rate") and 40 <= r["rate"] < 100 and r.get("method") not in ("수의계약",)]
        basis = "같은 계열 전체"
    else:
        basis = "유사 사업"
    ns = [r["n"] for s, r in scored[:40] if isinstance(r.get("n"), (int, float)) and r["n"] > 0]
    org_hist = [r for r in recs if oshort and oshort in str(r.get("org", ""))]
    ours_org = sum(1 for r in org_hist if any(o in str(r.get("winner", "")) for o in OURS))
    ours_sim = sum(1 for s, r in scored[:40] if any(o in str(r.get("winner", "")) for o in OURS))
    # 기관 맥락(보도)
    sig = []
    for x in signals or []:
        tt_ = str(x.get("t", ""))
        alias = [oshort] + (["KERIS", "케리스"] if "학술정보원" in oshort else []) + ([oshort.replace("특별자치도", "").replace("광역시", "").replace("특별시", "")] if oshort.endswith("교육청") else [])
        if oshort and any(a and a in tt_ for a in alias):
            sig.append({"d": x.get("d"), "t": x.get("t"), "u": x.get("u")})
    sig = sorted(sig, key=lambda x: x["d"] or "", reverse=True)[:6]
    freq = sum(1 for b in bids or [] if oshort and oshort in str(b.get("o", "")))
    # 입찰 판단 점수(0~100) — 사람이 정할 '여력·정량'은 앱에서 보정
    med_n = statistics.median(ns) if ns else None
    s_comp = 12 if med_n is None else {1: 25, 2: 22, 3: 18, 4: 14}.get(int(med_n), 10 if med_n < 8 else 5)
    fit_hits = [w for w in DOMAIN if w in str(title)]
    s_fit = min(25, 6 + len(fit_hits) * 3)
    rival = next((c for c in comp if not c["ours"]), None)
    s_rel = min(20, 4 + ours_org * 2 + ours_sim * 2)
    if rival and rival["wins"] >= 3 and rival["wins"] > ours_org + ours_sim:
        s_rel = max(0, s_rel - 6)
    b = _f(budget)
    s_bud = 15 if b and b >= 1e8 else 10 if b and b >= 3e7 else 6 if b else 8
    days = None
    try:
        days = (datetime.strptime(str(close)[:10], "%Y-%m-%d").date() - date.today()).days if close else None
    except Exception:  # noqa: BLE001
        pass
    s_time = 15 if days is None or days >= 14 else 10 if days >= 7 else 4 if days >= 0 else 0
    total = s_comp + s_fit + s_rel + s_bud + s_time
    verdict = "참여" if total >= 70 else "조건부" if total >= 50 else "불참 검토"
    return {
        "title": title, "org": org, "budget": b, "close": close, "days_left": days,
        "similar": [{"t": r["t"], "org": _org_short(r.get("org")), "d": r.get("d"), "amt": r.get("amt"), "winner": r.get("winner"),
                     "rate": r.get("rate"), "n": r.get("n"), "src": r["src"], "score": round(s, 2)} for s, r in sim[:8]],
        "competitors": comp,
        "rate": {"basis": basis, "n": len(rates), "p25": _q(rates, .25), "p50": _q(rates, .5), "p75": _q(rates, .75), "min": _q(rates, 0)},
        "bidders": {"median": med_n, "n": len(ns)},
        "orgctx": {"short": oshort, "history": len(org_hist), "ours": ours_org, "bids_recent": freq, "signals": sig},
        "go": {"total": total, "verdict": verdict, "parts": [["경쟁 강도", s_comp, 25, f"유사 사업 참여사 중앙값 {med_n}곳" if med_n else "참여사 자료 없음"],
                                                             ["사업 적합도", s_fit, 25, "·".join(fit_hits[:6]) or "핵심어 적음"],
                                                             ["관계·실적", s_rel, 20, f"이 기관 자사 수주 {ours_org}건 · 유사 사업 {ours_sim}건" + (f" · 강자 {rival['name']} {rival['wins']}건" if rival else "")],
                                                             ["사업 규모", s_bud, 15, f"{b/1e8:.1f}억원" if b else "예산 미상"],
                                                             ["준비 기간", s_time, 15, f"마감까지 {days}일" if days is not None else "마감일 미상"]]},
        "asof": date.today().isoformat(),
    }


def snapshot(days=120):
    recs = corpus()
    idf = _idf(recs)
    sig = _jl("edu_office_signals.jsonl")
    tb = _jl("training_bids.jsonl")
    since = (date.today() - timedelta(days=days)).isoformat()
    targets = {}
    for b in tb:
        if (b.get("d") or "") >= since:
            targets[b["k"]] = {"k": b["k"], "t": b["t"], "org": b.get("o"), "d": b.get("d"), "amt": b.get("a"), "u": b.get("u"), "close": None}
    for r in recs:
        if r["src"] == "KERIS" and (r.get("d") or "") >= since and r.get("method") != "수의계약" and not r.get("winner"):
            targets[r["k"]] = {"k": r["k"], "t": r["t"], "org": r["org"], "d": r["d"], "amt": r["amt"], "u": r.get("u"), "close": r.get("close")}
    out, seen = [], set()
    for k, t in sorted(targets.items(), key=lambda kv: kv[1]["d"] or "", reverse=True):
        sig_key = (re.sub(r"\W", "", re.sub(r"\[[^\]]*\]|\([^)]*\)", "", str(t["t"]))), _org_short(t["org"]))
        if sig_key in seen:
            continue
        seen.add(sig_key)
        it = intel(t["t"], t["org"], t["amt"], t["close"], recs, idf, sig, tb, self_key=k)
        it.update({"k": k, "d": t["d"], "u": t["u"] if str(t.get("u") or "").startswith("https://") else ""})
        out.append(it)
    out.sort(key=lambda x: (-x["go"]["total"], x["d"] or ""))
    return {"asof": date.today().isoformat(), "count": len(out), "corpus": len(recs), "bids": out}


def main(a):
    if not a:
        sys.exit(__doc__)
    if a[0] == "snapshot":
        days = int(a[a.index("--days") + 1]) if "--days" in a else 120
        s = snapshot(days)
        Path(a[1]).write_text(json.dumps(s, ensure_ascii=False), encoding="utf-8")
        print(f"공고 {s['count']}건 · 비교 기록 {s['corpus']}건 → {a[1]}")
    elif a[0] == "one":
        it = intel(a[1], a[2] if len(a) > 2 else "", a[3] if len(a) > 3 else None, signals=_jl("edu_office_signals.jsonl"), bids=_jl("training_bids.jsonl"))
        print(json.dumps(it, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(sys.argv[1:])
