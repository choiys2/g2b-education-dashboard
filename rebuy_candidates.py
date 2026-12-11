#!/usr/bin/env python3
"""관리 탭 '🔁 재구매 후보' (DB 1단계, 2026-12-11 사용자 승인).

배포 때 누적 자료를 메모리 안 SQLite 하나로 묶어(파일로 남기지 않음) 기관 단위로 엮는다.
  - 계약: history/competitor_contracts.jsonl(수의 포함) + history/competitor_wins.jsonl(낙찰)
  - 발주계획: history/order_plans.jsonl(연수 관련 제목만)
  - 입찰공고: history/training_bids.jsonl
결과 ① 재계약 후보: 우리와 계약한 기관 — 1년 주기 도래·발주계획·경쟁사 출입으로 점수
     ② 공략 후보: 경쟁사와만 계약한 기관 — 금액·건수·발주계획으로 점수
해석이 들어간 내부 판단이라 관리 탭에만 싣는다.
"""
import html
import json
import re
import sqlite3
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).parent
OWN = "비바샘연수원"
TRAIN = re.compile(r"연수|역량\s?강화")
EXCL = re.compile(r"국외|해외|어학|문화언어|학생|청소년|캠프|원격지|유지\s?관리|시스템\s?구축|백업|공사|구매|신축|설계|내진|리모델링|건설|사택|교사동|임시교사|버스|임차|청소|석면|폐기물")
E = lambda s: html.escape(str(s if s is not None else ""))


def _rd(p):
    out = []
    try:
        for ln in (HERE / p).read_text(encoding="utf-8").splitlines():
            ln = ln.strip()
            if ln:
                try:
                    out.append(json.loads(ln))
                except ValueError:
                    pass
    except OSError:
        pass
    return out


def _num(v):
    try:
        return int(float(str(v).replace(",", "")))
    except (TypeError, ValueError):
        return 0


def load():
    db = sqlite3.connect(":memory:")
    db.executescript("""
      CREATE TABLE ct (k TEXT PRIMARY KEY, org TEXT, region TEXT, comp TEXT, course TEXT, amount INT, d TEXT, how TEXT);
      CREATE TABLE pl (org TEXT, region TEXT, title TEXT, amount INT, m TEXT, d TEXT);
      CREATE TABLE bd (org TEXT, region TEXT, title TEXT, amount INT, d TEXT);
      CREATE INDEX ct_org ON ct(org); CREATE INDEX pl_org ON pl(org); CREATE INDEX bd_org ON bd(org);""")
    for r in _rd("history/competitor_contracts.jsonl"):
        db.execute("INSERT OR IGNORE INTO ct VALUES (?,?,?,?,?,?,?,?)", (r.get("k"), r.get("org", ""), r.get("region", ""), r.get("competitor", ""),
                   r.get("course", ""), _num(r.get("amount")), str(r.get("date", ""))[:10], r.get("method", "")))
    for r in _rd("history/competitor_wins.jsonl"):
        db.execute("INSERT OR IGNORE INTO ct VALUES (?,?,?,?,?,?,?,?)", (r.get("_key"), r.get("org", ""), r.get("region", ""), r.get("competitor", ""),
                   r.get("course", ""), _num(r.get("amount")), str(r.get("date", ""))[:10], "낙찰"))
    for r in _rd("history/order_plans.jsonl"):
        t0 = re.sub(r"연수원|연수센터", "", r.get("t", ""))
        if TRAIN.search(t0) and not EXCL.search(t0):  # 기관명 속 '연수원'만으로 잡히지 않게(유지관리 용역 등)
            db.execute("INSERT INTO pl VALUES (?,?,?,?,?,?)", (r.get("o", ""), r.get("r", ""), r.get("t", ""), _num(r.get("a")), str(r.get("m", "")), r.get("d", "")))
    for r in _rd("history/training_bids.jsonl"):
        db.execute("INSERT INTO bd VALUES (?,?,?,?,?)", (r.get("o", ""), r.get("r", ""), r.get("t", ""), _num(r.get("a")), str(r.get("d", ""))[:10]))
    return db


def rebuy(db, today=None):
    """우리 고객 기관별: 마지막 계약·주기 도래일·경쟁사 출입·발주계획·최근 공고 → 점수."""
    today = today or date.today()
    q = """
    WITH own AS (SELECT org, MAX(region) region, COUNT(*) n, SUM(amount) amt, MAX(d) last, MIN(d) first FROM ct WHERE comp = ? GROUP BY org)
    SELECT o.org, o.region, o.n, o.amt, o.last,
      (SELECT course FROM ct WHERE org = o.org AND comp = ? ORDER BY d DESC LIMIT 1) last_course,
      (SELECT COUNT(*) FROM ct WHERE org = o.org AND comp <> ?) rival_n,
      (SELECT GROUP_CONCAT(DISTINCT comp) FROM ct WHERE org = o.org AND comp <> ?) rivals,
      (SELECT COUNT(*) FROM pl WHERE org = o.org) plan_n,
      (SELECT title FROM pl WHERE org = o.org ORDER BY amount DESC LIMIT 1) plan_t,
      (SELECT COUNT(*) FROM bd WHERE org = o.org AND d >= ?) bid_n
    FROM own o"""
    rows = []
    for org, reg, n, amt, last, course, rn, rivals, pn, pt, bn in db.execute(q, (OWN, OWN, OWN, OWN, (today - timedelta(days=60)).isoformat())):
        try:
            due = date.fromisoformat(last) + timedelta(days=365)
        except ValueError:
            continue
        left = (due - today).days
        s = 40 if left <= 0 else 35 if left <= 60 else 25 if left <= 120 else 10
        s += min(20, (amt or 0) // 2_000_000)
        s += 25 if pn else 0
        s += 15 if rn else 0
        s += 10 if bn else 0
        rows.append(dict(org=org, region=reg, n=n, amt=amt, last=last, due=due.isoformat(), left=left, course=course or "", rival_n=rn,
                         rivals=rivals or "", plan_n=pn, plan_t=pt or "", bid_n=bn, score=min(100, s)))
    return sorted(rows, key=lambda r: -r["score"])


def conquest(db):
    """경쟁사와만 계약한 기관(우리 계약 없음): 금액·건수·발주계획."""
    q = """
    SELECT org, MAX(region), COUNT(*), SUM(amount), MAX(d), GROUP_CONCAT(DISTINCT comp),
      (SELECT COUNT(*) FROM pl WHERE pl.org = ct.org) pn
    FROM ct WHERE comp <> ? AND org NOT IN (SELECT org FROM ct WHERE comp = ?) GROUP BY org"""
    rows = []
    for org, reg, n, amt, last, comps, pn in db.execute(q, (OWN, OWN)):
        s = min(45, (amt or 0) // 3_000_000) + min(20, n * 5) + (25 if pn else 0) + (10 if last >= (date.today() - timedelta(days=180)).isoformat() else 0)
        rows.append(dict(org=org, region=reg, n=n, amt=amt, last=last, comps=comps or "", plan_n=pn, score=min(100, s)))
    return sorted(rows, key=lambda r: -r["score"])


def _sido_state(today=None):
    """시도 → 시즌 상태(공개 신호/준비 신호/조용, 시즌 밖이면 빈 값)."""
    try:
        import season_watch as sw
        if not sw.in_season(today):
            return {}
        out = {}
        for x in sw.track(today):
            out[x["s"]] = (x["st"], (x["wp"] or {}).get("t", ""))
            if x["s"] == "전남광주":
                out.setdefault("광주", out[x["s"]])
        return out
    except Exception:  # noqa: BLE001
        return {}


def weekly10(db, R, C, today=None, n=10):
    """이번 주 접촉 10곳: 재계약(지킬 곳)·공략(뺏을 곳)을 한 줄로 — 기존 점수 + 시즌 신호 + 최근 공고, 접촉 이유 한 줄."""
    today = today or date.today()
    SS = _sido_state(today)
    since = (today - timedelta(days=60)).isoformat()
    out = []
    for kind, rows in (("지킬 곳", R), ("뺏을 곳", C)):
        for r in rows:
            st, wt = SS.get(r["region"], ("", ""))
            bid = r.get("bid_n")
            if bid is None:
                bid = db.execute("SELECT COUNT(*) FROM bd WHERE org = ? AND d >= ?", (r["org"], since)).fetchone()[0]
            plan_t = r.get("plan_t") or (db.execute("SELECT title FROM pl WHERE org = ? ORDER BY amount DESC LIMIT 1", (r["org"],)).fetchone() or [""])[0]
            sc = r["score"] * 0.7 + (15 if st == "공개 신호" else 5 if st == "준비 신호" else 0) + (10 if bid else 0) + (5 if kind == "지킬 곳" and r.get("rival_n") else 0)
            why = []
            if kind == "지킬 곳":
                why.append("재계약 시점 도래" if r["left"] <= 0 else f"재계약 {r['left']}일 전" if r["left"] <= 120 else f"우리 고객 {r['n']}건")
                if r.get("rival_n"):
                    why.append(f"경쟁사 출입({r['rivals']})")
            else:
                why.append(f"경쟁사 계약 {r['n']}건·{_won(r['amt'])}({r['comps']})")
            if plan_t:
                why.append("발주계획: " + plan_t[:30])
            if bid:
                why.append(f"최근 60일 공고 {bid}건")
            if st == "공개 신호":
                why.append("교육청 계획 공개: " + wt[:26])
            out.append(dict(kind=kind, org=r["org"], short=_short(r["org"]), region=r["region"], score=round(min(100, sc)), why=" + ".join(why)))
    out.sort(key=lambda x: -x["score"])
    # 한쪽으로 쏠리지 않게: 지킬 곳 최소 4곳
    keep = [x for x in out if x["kind"] == "지킬 곳"][:4]
    rest = [x for x in out if x not in keep][: n - len(keep)]
    return sorted(keep + rest, key=lambda x: -x["score"])


def _short(org):
    parts = (org or "").split()
    return parts[-1] if parts else ""


def _won(a):
    a = a or 0
    return f"{a / 1e8:.1f}억" if a >= 1e8 else f"{a / 1e4:,.0f}만"


def build(sec):
    db = load()
    R, C = rebuy(db), conquest(db)
    span = db.execute("SELECT MIN(d), MAX(d), COUNT(*) FROM ct").fetchone()
    th = lambda cols: "<thead><tr>" + "".join(f"<th>{c}</th>" for c in cols) + "</tr></thead>"
    bar = lambda s: (f"<span style='display:inline-block;width:42px;height:6px;border-radius:3px;background:var(--border);vertical-align:middle'>"
                     f"<i style='display:block;width:{s}%;height:100%;border-radius:3px;background:#0f6cbd'></i></span> <b>{s}</b>")
    due_t = lambda r: ("<b style='color:#b91c1c'>도래</b>" if r["left"] <= 0 else f"{r['left']}일 뒤") + f"<div class='rb-s'>{E(r['due'])}</div>"
    r_rows = "".join(
        f"<tr><td>{bar(r['score'])}</td><td><b>{E(_short(r['org']))}</b><div class='rb-s'>{E(r['region'])} · {E(r['course'][:38])}</div></td>"
        f"<td class='num'>{r['n']}건<div class='rb-s'>{_won(r['amt'])}</div></td><td>{E(r['last'])}</td><td>{due_t(r)}</td>"
        f"<td>{('📋 ' + str(r['plan_n']) + '건<div class=rb-s>' + E(r['plan_t'][:30]) + '</div>') if r['plan_n'] else '-'}</td>"
        f"<td>{('⚔️ ' + E(r['rivals'])) if r['rival_n'] else '-'}{(' · 공고 ' + str(r['bid_n'])) if r['bid_n'] else ''}</td></tr>" for r in R[:30])
    c_rows = "".join(
        f"<tr><td>{bar(r['score'])}</td><td><b>{E(_short(r['org']))}</b><div class='rb-s'>{E(r['region'])}</div></td><td>{E(r['comps'])}</td>"
        f"<td class='num'>{r['n']}건<div class='rb-s'>{_won(r['amt'])}</div></td><td>{E(r['last'])}</td><td>{('📋 ' + str(r['plan_n']) + '건') if r['plan_n'] else '-'}</td></tr>"
        for r in C[:30])
    due_n = sum(1 for r in R if r["left"] <= 60)
    css = ("<style>.rb table{width:100%;border-collapse:collapse;font-size:13px}.rb th,.rb td{padding:7px 8px;border-bottom:1px solid var(--border);text-align:left;vertical-align:top}"
           ".rb th{font-size:12px;color:var(--muted)}.rb .num{text-align:right;font-variant-numeric:tabular-nums}.rb-s{font-size:11.5px;color:var(--muted);margin-top:2px}"
           ".rb-k{display:flex;flex-wrap:wrap;gap:10px;margin:0 0 12px}.rb-k div{border:1px solid var(--border);border-radius:8px;padding:8px 12px;font-size:12.5px}.rb-k b{display:block;font-size:20px}</style>")
    kpi = (f"<div class='rb-k'><div>우리 고객 기관<b>{len(R)}</b></div><div>60일 안 재계약 시점<b>{due_n}</b></div>"
           f"<div>경쟁사도 드나드는 우리 고객<b>{sum(1 for r in R if r['rival_n'])}</b></div><div>공략 후보(경쟁사 고객)<b>{len(C)}</b></div></div>")
    if not R and not C:
        return sec("🔁 재구매 후보 기관", "계약 누적 자료가 쌓이면 표시합니다.", "<p style='color:var(--muted)'>데이터 준비 중</p>")
    note = (f"계약 기록 {span[2]}건({E(span[0])}~{E(span[1])}) 기준. 재계약 시점은 마지막 계약일 + 1년으로 어림합니다. "
            "점수 = 시점(최대 40) + 규모(20) + 2027 발주계획(25) + 경쟁사 출입(15) + 최근 60일 공고(10). 경쟁사 출입은 지킬 고객이라는 뜻입니다.")
    W = weekly10(db, R, C)
    wk = "".join(f"<li data-org='{E(x['short'])}'><span class='rb-tag {'rb-keep' if x['kind'] == '지킬 곳' else 'rb-win'}'>{E(x['kind'])}</span> "
                 f"<b>{E(x['short'])}</b> <span class='rb-s' style='display:inline'>{E(x['region'])} · {x['score']}점</span>"
                 f"<div class='rb-why'>{E(x['why'])}</div><span class='rb-done' hidden></span>"
                 f"<button type='button' class='sm rb-log' data-org='{E(x['short'])}'>접촉 기록</button></li>" for x in W)
    week = sec("📞 이번 주 접촉 10곳", "지킬 곳(우리 고객)과 뺏을 곳(경쟁사 고객)을 한 목록으로 골랐습니다. 점수 = 아래 두 표 점수 × 0.7 + 교육청 2027 계획 공개(15) + 최근 60일 공고(10) + 경쟁사 출입(5). "
               "'접촉 기록'을 누르면 기록장 영업 칸에 기관명이 채워지고, 최근 14일 안에 기록한 곳은 ✅ 표시와 함께 목록 아래로 내려갑니다.",
               f"<ol class='rb-week' id='rbWeek'>{wk}</ol>") if W else ""
    css += ("<style>.rb-week{margin:0;padding-left:22px;display:grid;gap:8px;font-size:13.5px}.rb-week li{padding:6px 0;border-bottom:1px dashed var(--border)}"
            ".rb-why{font-size:12.5px;color:var(--ink-2);margin:3px 0}.rb-tag{font-size:11.5px;font-weight:700;padding:1px 7px;border-radius:999px;border:1px solid var(--border)}"
            ".rb-keep{color:#0f6cbd}.rb-win{color:#b45309}.rb-done{font-size:12px;color:#15803d;font-weight:700;margin-right:6px}"
            ".rb-log{font-size:12px;padding:2px 10px;border:1px solid var(--border);border-radius:6px;background:transparent;color:inherit;cursor:pointer}"
            ".rb-week li.rb-ok{opacity:.6}</style>")
    return (css + "<div class='rb'>" + week + kpi
            + sec("🔁 ① 재계약 후보 — 우리 고객", note,
                  f"<div class='tbl-wrap'><table>{th(['점수', '기관', '계약', '마지막', '재계약 시점', '2027 발주계획', '경쟁·공고'])}<tbody>{r_rows}</tbody></table></div>")
            + sec("🎯 ② 공략 후보 — 경쟁사와만 계약한 기관",
                  "우리 계약이 없는 기관. 점수 = 계약 규모(45) + 건수(20) + 2027 발주계획(25) + 최근 6개월 계약(10). 연수 일정 전 제안 접촉 순서로 쓰세요.",
                  f"<div class='tbl-wrap'><table>{th(['점수', '기관', '현재 업체', '계약', '마지막', '2027 발주계획'])}<tbody>{c_rows}</tbody></table></div>")
            + "</div>")


if __name__ == "__main__":
    db = load()
    for r in rebuy(db)[:8]:
        print(r["score"], _short(r["org"]), r["last"], r["left"], r["plan_n"], r["rivals"])
    print("--")
    for r in conquest(db)[:8]:
        print(r["score"], _short(r["org"]), r["comps"], r["n"], _won(r["amt"]), r["plan_n"])
