"""외부 AI·네이버 주간 사용량 보고(2026-12-13 사용자 지시: '1주마다 보다가 사용량 보고').

main(): D1 usage_log(횟수만)를 7일·30일로 묶어 history/ai_usage_weekly.json 에 쓴다(배포 때, CF 키 있을 때만).
build(sec): 관리 › 운영 › 키 상태판 맨 위 '📈 무료 한도 사용량' — 제공자별 하루 최대·30일 합계 vs 무료 한도.
한도는 공개 안내 기준 근사치(추정 표시). 20% 넘으면 '점검', 50% 넘으면 '줄이기' 제안. 키·내용은 다루지 않는다.
"""
import html
import json
import os
import sys
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

OUT = Path("history/ai_usage_weekly.json")
KST = timezone(timedelta(hours=9))
E = html.escape
# 제공자: (기준, 한도, 메모) — 기준 day=하루 최대, month=30일 합계
LIMITS = {
    "네이버:검색": ("day", 25000, "하루 2.5만"),
    "네이버:데이터랩": ("day", 1000, "하루 1천(보수적)"),
    "네이버:쇼핑": ("day", 1000, "하루 1천(보수적)"),
    "AI:Gemini": ("day", 0, "사용 중단(2026-12-25)"),
    "AI:Cloudflare Workers AI": ("day", 300, "하루 1만 뉴런 ≈ 300회(추정)"),
    "AI:Groq": ("day", 1000, "하루 1,000"),
    "AI:EXAONE": ("day", 0, "공개 한도 없음"),
    "AI:NVIDIA 라이트닝": ("month", 1000, "개발·시험용(추정, 낮게 유지)"),
    "AI:NVIDIA 울트라": ("month", 1000, "개발·시험용(추정, 수동만)"),
    "AI:NVIDIA 슈퍼VL": ("month", 1000, "개발·시험용(추정, 주 1회)"),
    "AI:OpenAI": ("day", 0, "크레딧 있을 때만"),
}


def _q(sql):
    tok, acc = os.environ.get("CLOUDFLARE_API_TOKEN"), os.environ.get("CLOUDFLARE_ACCOUNT_ID")
    if not (tok and acc):
        return None
    hd = {"Authorization": f"Bearer {tok}", "Content-Type": "application/json", "User-Agent": "vs-insight-dashboard/1.0"}
    base = f"https://api.cloudflare.com/client/v4/accounts/{acc}/d1/database"
    with urllib.request.urlopen(urllib.request.Request(base + "?name=vs-insight-notes", headers=hd), timeout=20) as f:
        did = next((d["uuid"] for d in json.loads(f.read()).get("result") or [] if d.get("name") == "vs-insight-notes"), None)
    if not did:
        return None
    r = urllib.request.Request(f"{base}/{did}/query", data=json.dumps({"sql": sql}).encode(), headers=hd, method="POST")
    with urllib.request.urlopen(r, timeout=20) as f:
        return (json.loads(f.read()).get("result") or [{}])[0].get("results") or []


def main():
    since = (datetime.now(KST).date() - timedelta(days=30)).isoformat()
    try:
        rows = _q("SELECT day, prov, SUM(ok) ok, SUM(fail) fail FROM usage_log WHERE day >= '%s' GROUP BY day, prov" % since)
    except Exception as e:  # noqa: BLE001
        print(f"[사용량 보고] 조회 실패: {getattr(e, 'code', type(e).__name__)}")
        return 0
    if rows is None:
        print("[사용량 보고] 클라우드 키 미설정 또는 DB 없음 — 건너뜀")
        return 0
    today = datetime.now(KST).date()
    w7 = (today - timedelta(days=7)).isoformat()
    prov = {}
    for r in rows:
        p = prov.setdefault(r["prov"], {"d7": 0, "d30": 0, "f7": 0, "maxday": 0, "days": {}})
        n = int(r["ok"] or 0) + int(r["fail"] or 0)
        p["d30"] += n
        p["days"][r["day"]] = p["days"].get(r["day"], 0) + n
        if r["day"] > w7:
            p["d7"] += n
            p["f7"] += int(r["fail"] or 0)
    for p in prov.values():
        p["maxday"] = max(p["days"].values() or [0])
        p.pop("days")
    out = {"date": today.isoformat(), "prov": prov}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"[사용량 보고] 제공자 {len(prov)}곳 집계")
    return 0


def judge(name, p):
    basis, lim, memo = LIMITS.get(name, ("day", 0, "한도 미상"))
    used = p["maxday"] if basis == "day" else p["d30"]
    pct = (used / lim * 100) if lim else None
    if pct is None:
        tag = "—"
    elif pct >= 50:
        tag = "🔴 줄이기"
    elif pct >= 20:
        tag = "🟡 점검"
    elif pct < 5 and name.startswith(("네이버", "AI:Groq", "AI:Cloudflare")):
        tag = "🟢 여유(늘릴 수 있음)"
    else:
        tag = "🟢 정상"
    return basis, lim, memo, used, pct, tag


def build(sec):
    try:
        d = json.loads(OUT.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return sec("📈 무료 한도 사용량", "외부 AI·검색 호출 횟수 vs 무료 한도", "<p style='color:var(--muted)'>데이터 준비 중</p>")
    tr = ""
    for name, p in sorted(d.get("prov", {}).items(), key=lambda x: -x[1]["d30"]):
        basis, lim, memo, used, pct, tag = judge(name, p)
        fr = f" <span style='color:#b91c1c'>(실패 {p['f7']})</span>" if p.get("f7") else ""
        tr += (f"<tr><td>{E(name.split(':', 1)[1])}</td><td style='text-align:right'>{p['d7']:,}{fr}</td><td style='text-align:right'>{p['d30']:,}</td>"
               f"<td style='text-align:right'>{used:,} / {lim:,} {'하루' if basis == 'day' else '30일'}</td>"
               f"<td style='text-align:right'>{'' if pct is None else f'{pct:.1f}%'}</td><td>{tag}</td><td style='color:var(--muted)'>{E(memo)}</td></tr>")
    if not tr:
        tr = "<tr><td colspan='7' style='color:var(--muted)'>아직 기록이 없습니다(다음 수집부터 쌓임).</td></tr>"
    return sec("📈 무료 한도 사용량", f"매주 월요일 보고 · 기준일 {E(d.get('date', ''))} · 한도는 공개 안내 근사치. 20%↑ 점검, 50%↑ 줄이기, 5% 미만은 늘릴 여지.",
               "<div style='overflow:auto'><table style='width:100%;border-collapse:collapse;font-size:13px'>"
               "<tr style='color:var(--muted);text-align:left'><th>제공자</th><th style='text-align:right'>7일</th><th style='text-align:right'>30일</th>"
               "<th style='text-align:right'>한도 대비 사용</th><th style='text-align:right'>비율</th><th>판단</th><th>한도 메모</th></tr>" + tr + "</table></div>")


if __name__ == "__main__":
    sys.exit(main())
