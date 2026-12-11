#!/usr/bin/env python3
"""2027 시즌 감시 (U1, 2026-12-11 사용자 승인) — 12~2월에만 켜진다.

교육청 2027 주요업무계획·예산 확정·연수 시행계획이 몰려 나오는 시기라, 이미 매일 쌓이는
history/edu_office_signals.jsonl(교육청 보도 신호)을 시도 17곳 × '계획 공개 신호'로 다시 묶는다.
  - track(): 시도별 최근 60일 계획 신호 수·업무계획 기사(가장 최근)·상태
  - fresh_todo(): 최근 2일 안에 새로 잡힌 업무계획·시행계획 기사 → 판세 '오늘 볼 것'
  - build(sec): 관리 › 교육청 인사이트 맨 위 '📅 2027 시즌 감시' 표
추가 수집·외부 호출 없음(비용 0). 3월이 되면 화면에서 자동으로 빠진다.
"""
import html
import json
import re
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).parent
SIDO = ["서울", "부산", "대구", "인천", "전남광주", "대전", "울산", "세종", "경기", "강원", "충북", "충남", "전북", "전남", "경북", "경남", "제주"]
WP = re.compile(r"주요\s?업무\s?계획|업무계획|교육\s?계획|기본계획|시행계획|운영계획|정책\s?방향|중점\s?과제")
E = lambda s: html.escape(str(s if s is not None else ""))


def in_season(today=None):
    return (today or date.today()).month in (12, 1, 2)


def _rows():
    out = []
    p = HERE / "history" / "edu_office_signals.jsonl"
    if p.exists():
        for ln in p.read_text(encoding="utf-8").splitlines():
            try:
                r = json.loads(ln)
            except ValueError:
                continue
            if re.match(r"\d{4}-\d\d-\d\d", str(r.get("d", ""))):
                out.append(r)
    return out


def track(today=None):
    today = today or date.today()
    since = (today - timedelta(days=60)).isoformat()
    rows = [r for r in _rows() if r["d"] >= since]
    out = []
    for s in SIDO:
        mine = [r for r in rows if r.get("s") == s]
        plan = [r for r in mine if r.get("plan")]
        wp = sorted((r for r in mine if WP.search(r.get("t", "")) and ("2027" in r.get("t", "") or "내년" in r.get("t", "") or r.get("plan"))),
                    key=lambda r: r["d"], reverse=True)
        st = "공개 신호" if wp else ("준비 신호" if plan else "조용")
        out.append(dict(s=s, n=len(mine), plan=len(plan), wp=wp[0] if wp else None, st=st))
    return out


def fresh_todo(today=None):
    """시즌 중 최근 2일 업무계획·시행계획 기사(판세 '오늘 볼 것'용, 최대 2건)."""
    today = today or date.today()
    if not in_season(today):
        return []
    since = (today - timedelta(days=2)).isoformat()
    hits = [r for r in _rows() if r["d"] >= since and WP.search(r.get("t", "")) and r.get("plan")]
    return sorted(hits, key=lambda r: r["d"], reverse=True)[:2]


def build(sec):
    today = date.today()
    if not in_season(today):
        return ""
    T = track(today)
    col = {"공개 신호": "#15803d", "준비 신호": "#b45309", "조용": "var(--muted)"}
    rows = "".join(
        f"<tr><td><b>{E(x['s'])}</b></td><td><span style='color:{col[x['st']]};font-weight:700'>{E(x['st'])}</span></td>"
        f"<td style='text-align:right'>{x['plan']}</td><td style='text-align:right'>{x['n']}</td>"
        f"<td>{(E(x['wp']['d'][5:]) + ' ' + (('<a href=' + chr(34) + E(x['wp']['u']) + chr(34) + ' target=_blank rel=' + chr(34) + 'noopener noreferrer' + chr(34) + '>') if str(x['wp'].get('u', '')).startswith('https://') else '') + E(x['wp']['t'][:60]) + ('</a>' if str(x['wp'].get('u', '')).startswith('https://') else '')) if x['wp'] else '-'}</td></tr>"
        for x in sorted(T, key=lambda x: ({"공개 신호": 0, "준비 신호": 1, "조용": 2}[x["st"]], -x["plan"])))
    pub = sum(1 for x in T if x["st"] == "공개 신호")
    quiet = [x["s"] for x in T if x["st"] == "조용"]
    body = (f"<p style='margin:0 0 8px;font-size:13px'>계획 공개 신호 <b>{pub}/17</b>곳 · 조용한 곳 {len(quiet)}곳"
            + (f" ({E(', '.join(quiet[:8]))}{' 외' if len(quiet) > 8 else ''})" if quiet else "") + "</p>"
            "<div class='tbl-wrap'><table style='width:100%;border-collapse:collapse;font-size:13px'><thead><tr>"
            + "".join(f"<th style='text-align:left;padding:6px 8px;border-bottom:1px solid var(--border);font-size:12px;color:var(--muted)'>{c}</th>"
                      for c in ("시도", "상태", "계획 신호", "전체 보도", "가장 최근 계획 기사"))
            + "</tr></thead><tbody>" + rows.replace("<td", "<td style='padding:6px 8px;border-bottom:1px solid var(--border);vertical-align:top'") + "</tbody></table></div>")
    return sec("📅 2027 시즌 감시 (12~2월)",
               "교육청 2027 주요업무계획·연수 시행계획이 공개되는 시기입니다. 최근 60일 교육청 보도에서 계획 신호를 시도별로 묶었습니다. "
               "'공개 신호'가 뜬 시도는 원문 주제를 우리 2027 과정과 맞춰 보고, '조용'한 시도는 1~2월 공개를 기다립니다. 3월에 자동으로 빠집니다.", body)


if __name__ == "__main__":
    for x in track():
        print(x["s"], x["st"], x["plan"], x["n"], (x["wp"] or {}).get("t", "")[:50])
    print(fresh_todo())
