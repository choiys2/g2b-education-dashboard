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
TRAIN = re.compile(r"연수|교원|역량|직무|원격")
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
        if TRAIN.search(r.get("t", "")):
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
    return (css + "<div class='rb'>" + kpi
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
