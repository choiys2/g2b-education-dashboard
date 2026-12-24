#!/usr/bin/env python3
"""관리 탭 실무 가속 5종 (사용자 승인 2026-12-20 '모두 처리') — 공개 계약·공고·발주계획 + 비공개 정리본만, 규칙 기반·AI 호출 0·비용 0.

  first5(sec)        ① 오늘 첫 5분 — 관리 › 이번 주 할 일 맨 위. 접촉·대형 공고·기획서 다음 날짜·업무계획 기사·갱신 필요 자료를 한 줄씩.
  launch_pack(sec)   ② 제안 착수 팩 — 관리 › 재구매 후보 맨 위. 대형 공고·발주계획 한 건마다 우리 이력·경쟁사·다음 행동 3줄 + 제안서 스튜디오 이동.
  refresh_link()     ③ 자료 갱신 요청 — 갱신 제안 옆 '수집 실행 페이지' 링크(https·noopener). 토큰을 화면에 두지 않는 안전한 방식.
  weekly_delta(sec)  ④ 주간 변화 3줄 — 관리 › 오늘의 판세 맨 위. history/daily_stats.jsonl 의 지금 vs 7일 전.
  kpi_lead(sec)      ⑤ 선행지표 신호등 — 관리 › Core KPI 진척판 맨 위. 연결고리 7고리 상태를 색으로.
내부 목표 숫자·일정은 코드에 적지 않고 비공개 자료·공개 이력에서만 읽는다.
"""
import html
import json
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
E = lambda s: html.escape(str(s if s is not None else ""))
ACTIONS_URL = "https://github.com/choiys2/g2b-education-dashboard/actions"
CSS = ("<style>.wb{border:1px solid var(--border);border-left:4px solid var(--accent);border-radius:10px;padding:10px 14px;margin:0 0 12px;font-size:13.5px}"
       ".wb h5{margin:0 0 6px;font-size:14px}.wb ol,.wb ul{margin:4px 0;padding-left:20px;line-height:1.75}.wb .s{font-size:12px;color:var(--muted)}"
       ".wb button,.wb a.b{appearance:none;border:1px solid var(--border);background:var(--surface-2);border-radius:999px;padding:2px 10px;font-size:12px;cursor:pointer;margin-left:6px;color:inherit;text-decoration:none}"
       ".wb-cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(290px,1fr));gap:10px}.wb-c{border:1px solid var(--border);border-radius:10px;padding:10px 12px;font-size:13px}"
       ".wb-c b{font-size:14px}.wb-lights{display:flex;flex-wrap:wrap;gap:8px}.wb-l{border:1px solid var(--border);border-radius:10px;padding:8px 10px;font-size:12.5px;min-width:130px}"
       ".wb-l i{display:inline-block;width:11px;height:11px;border-radius:50%;margin-right:6px;vertical-align:-1px}</style>")


def _won(a):
    a = a or 0
    return f"{a / 1e8:.1f}억" if a >= 1e8 else f"{a / 1e4:,.0f}만"


def _go(pane, label="열기"):
    return f"<button type=\"button\" onclick=\"admPane('{E(pane)}')\">{E(label)} ›</button>"


def _safe(fn, default):
    try:
        return fn()
    except Exception as e:  # noqa: BLE001
        print(f"[경고] work_boost {getattr(fn, '__name__', 'fn')} 실패: {type(e).__name__}: {str(e)[:120]}")
        return default


# ── ① 오늘 첫 5분
def items(today=None):
    """(문장, 이동할 관리 칸) 목록 — 오늘 첫 5분 카드와 관리동 3D 알림 풍선이 함께 쓴다."""
    today = today or date.today()
    items = []

    def contact():
        import rebuy_candidates as rc
        db = rc.load()
        for w in rc.weekly10(db, rc.rebuy(db), rc.conquest(db))[:2]:
            items.append((f"📞 {w['short']} ({w['kind']}) — {w['why'][:60]}", "rebuy"))
    _safe(contact, None)

    def big():
        import flow_chain as fc
        for u in fc.big_radar(today).get("up", [])[:6]:
            if u.get("src") == "공고" and str(u.get("d", "")) >= (today - timedelta(days=7)).isoformat():
                items.append((f"🎯 새 대형 공고 {_won(u.get('a'))} · {str(u.get('org', ''))[:16]} · {str(u.get('t', ''))[:34]}", "rebuy"))
                break
    _safe(big, None)

    def tracks():
        import owner_messages as om
        for idea, stage, owner, nxt, act, left in om.tracks(today)[:6]:
            if left <= 3:
                items.append((f"📌 기획서 '{str(idea)[:20]}' {'지난 기록' if left < 0 else f'{left}일 뒤'} — {str(act)[:36]}", "notes"))
                break
    _safe(tracks, None)

    def plans():
        import season_watch as sw
        for r in sw.fresh_todo(today)[:1]:
            items.append((f"🏛️ 새 업무계획 기사 · {str(r.get('t', ''))[:44]}", "edu"))
    _safe(plans, None)

    def fresh():
        import daily_panorama as dp
        for lv, age, lab, at, cad, act in dp.refresh_suggest()[:1]:
            items.append((f"🔄 자료 갱신 · {lab} ({at}, {cad})", "pano"))
    _safe(fresh, None)
    return items


def first5(sec=None):
    its = _safe(items, [])  # 모듈의 items() 호출(지역 변수 이름과 겹쳐 UnboundLocalError 나던 것 수정)
    if not its:
        body = "<p class=\"s\">오늘은 급한 일이 없습니다. 판세와 연결고리에서 흐름만 확인하세요.</p>"
    else:
        body = "<ol>" + "".join(f"<li>{E(t)}{_go(p)}</li>" for t, p in its[:6]) + "</ol>"
    link = (f"<p class=\"s\">자료를 바로 갱신하려면 <a class=\"b\" href=\"{ACTIONS_URL}\" target=\"_blank\" rel=\"noopener noreferrer\">수집 실행 페이지 ↗</a> "
            "에서 해당 수집을 실행하세요(토큰은 화면에 두지 않습니다).</p>")
    return CSS + f"<div class=\"wb\"><h5>⏱️ 오늘 첫 5분 <span class=\"s\">· 지금 움직일 일만 모았어요</span></h5>{body}{link}</div>"


# ── ② 제안 착수 팩
def launch_pack(sec=None):
    import flow_chain as fc
    import rebuy_candidates as rc
    today = date.today()
    R = fc.big_radar(today)
    db = rc.load()
    cards = []
    for u in R.get("up", [])[:6]:
        org = u.get("org", "")
        own_n = db.execute("SELECT COUNT(*) FROM ct WHERE org = ? AND comp = ?", (org, rc.OWN)).fetchone()[0]
        rivals = [r[0] for r in db.execute("SELECT DISTINCT comp FROM ct WHERE org = ? AND comp <> ? ORDER BY d DESC LIMIT 3", (org, rc.OWN))]
        mine = f"우리 계약 이력 {own_n}건" if own_n else "우리 이력 없음(신규 공략)"
        rv = ", ".join(rivals) if rivals else (u.get("rival") or "공개 이력 없음")
        steps = ["공고·발주계획 원문과 평가 기준을 확인하고 참여 가능 여부(입찰 제약)를 먼저 점검",
                 "기관 담당 접점·최근 연수 과정을 정리해 제안 방향 한 줄을 정함",
                 "제안서 스튜디오에서 초벌(공개 RFP 기반) → Claude 검수 순서로 진행"]
        cards.append(f"<div class=\"wb-c\"><b>{E(str(u.get('t', ''))[:42])}</b><div class=\"s\">{E(u.get('src', ''))} · {E(org)} · {_won(u.get('a'))} · {E(u.get('d', ''))}</div>"
                     f"<div>🧾 {E(mine)} · 🥊 최근 경쟁 {E(rv)}</div><ol>{''.join(f'<li>{E(s)}</li>' for s in steps)}</ol>{_go('studio', '제안서 스튜디오')}</div>")
    if not cards:
        return ""
    return CSS + f"<div class=\"wb\"><h5>🚀 제안 착수 팩 <span class=\"s\">· 대형 사업 한 건마다 다음 행동 3줄</span></h5><div class=\"wb-cards\">{''.join(cards)}</div></div>"


# ── ④ 주간 변화 3줄
def _stats():
    p = HERE / "history" / "daily_stats.jsonl"
    rows = []
    try:
        for ln in p.read_text(encoding="utf-8").splitlines():
            try:
                rows.append(json.loads(ln))
            except ValueError:
                continue
    except OSError:
        pass
    return sorted(rows, key=lambda r: r.get("date", ""))


def weekly_delta(sec=None):
    rows = _stats()
    if len(rows) < 2:
        return ""
    last = rows[-1]
    try:
        ref_d = (date.fromisoformat(last["date"]) - timedelta(days=7)).isoformat()
    except (KeyError, ValueError):
        return ""
    ref = next((r for r in reversed(rows[:-1]) if r.get("date", "") <= ref_d), rows[0])
    lab = [("g2b_total_detail", "나라장터 추적 공고"), ("ai_rows_count", "AI·디지털 사업 건수"), ("own_pipeline_total", "우리 파이프라인 건수"), ("g2b_notice_latest_month", "이번 달 공고")]
    out = []
    for k, nm in lab:
        a, b = last.get(k), ref.get(k)
        if isinstance(a, (int, float)) and isinstance(b, (int, float)):
            d = a - b
            out.append((nm, a, d))
    if not out:
        return ""
    lines = "".join(f"<li><b>{E(nm)}</b> {a:,} <span class=\"s\">({'▲' if d > 0 else '▼' if d < 0 else '＝'} {abs(d):,} · 지난주 대비)</span></li>" for nm, a, d in out[:3])
    top = last.get("top_competitor")
    extra = f"<li><b>경쟁사 1위</b> {E(top)} {E(last.get('top_competitor_amount', ''))}</li>" if top else ""
    return CSS + f"<div class=\"wb\"><h5>📈 주간 변화 3줄 <span class=\"s\">· {E(ref.get('date', ''))} → {E(last.get('date', ''))}</span></h5><ul>{lines}{extra}</ul></div>"


# ── ⑤ 선행지표 신호등
def kpi_lead(sec=None):
    import flow_chain as fc
    nodes = fc.nodes()
    col = {"ok": "#16a34a", "warn": "#f59e0b", "bad": "#dc2626"}
    cells = "".join(f"<div class=\"wb-l\"><i style=\"background:{col.get(n.get('st'), '#94a3b8')}\"></i><b>{E(n.get('n'))}. {E(n.get('t'))}</b><div class=\"s\">{E(n.get('k', ''))}</div></div>" for n in nodes)
    return CSS + f"<div class=\"wb\"><h5>🚦 선행지표 신호등 <span class=\"s\">· 실적이 나오기 전에 먼저 움직이는 7고리</span></h5><div class=\"wb-lights\">{cells}</div></div>"


def ticker(sec=None):
    """관리동 3D 전광판 문구(주간 변화 요약). 내부 숫자는 화면에서만 쓰고 저장하지 않는다."""
    out = []
    for t, _p in (_safe(items, []) or [])[:3]:
        out.append(str(t)[:60])
    return out


# ── 주간 보고 초안(규칙 기반, 복사용) — 내부 숫자는 이 관리 화면 안에서만 쓴다
def report_draft(sec=None):
    today = date.today()
    lines = [f"[주간 보고 초안] {today.isoformat()}", "", "1. 이번 주 움직임"]
    rows = _stats()
    if len(rows) >= 2:
        last = rows[-1]
        try:
            ref_d = (date.fromisoformat(last["date"]) - timedelta(days=7)).isoformat()
        except (KeyError, ValueError):
            ref_d = ""
        ref = next((r for r in reversed(rows[:-1]) if r.get("date", "") <= ref_d), rows[0])
        for k, nm in [("g2b_total_detail", "나라장터 추적 공고"), ("ai_rows_count", "AI·디지털 사업 건수"), ("own_pipeline_total", "우리 파이프라인 건수")]:
            a, b = last.get(k), ref.get(k)
            if isinstance(a, (int, float)) and isinstance(b, (int, float)):
                d = a - b
                lines.append(f"- {nm}: {a:,} ({'+' if d > 0 else ''}{d:,} / 지난주 대비)")
    lines += ["", "2. 이번 주 할 일"]
    its = _safe(items, []) or []
    lines += [f"- {t}" for t, _p in its[:6]] or ["- (급한 일 없음)"]
    lines += ["", "3. 다음 주 확인", "- (직접 작성)"]
    txt = "\n".join(lines)
    return CSS + ("<div class=\"wb\"><h5>📝 주간 보고 초안 <span class=\"s\">· 규칙으로 모은 초안 — 고쳐서 쓰세요</span></h5>"
                  f"<textarea class=\"wb-ta\" rows=\"9\" readonly style=\"width:100%;box-sizing:border-box;font:inherit;font-size:12.5px;padding:8px;border-radius:10px;border:1px solid #cbd5e1;\">{E(txt)}</textarea>"
                  "<p><button type=\"button\" class=\"b\" onclick=\"var t=this.parentNode.previousSibling;t.select();try{navigator.clipboard.writeText(t.value);this.textContent='복사됨 ✓'}catch(e){document.execCommand('copy');this.textContent='복사됨 ✓'}\">📋 복사</button></p></div>")
