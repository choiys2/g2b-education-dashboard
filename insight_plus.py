#!/usr/bin/env python3
"""관리 탭 세계관 기능 5종 (사용자 승인 2026-12-12 '다 진행해줘') — 공개 계약·공고·발주계획 + 비공개 정리본만, 비용 0.

  monday(sec)      ③ 월요일 한 장 — 관리 › 오늘 맨 위(연결고리 칸 앞). 각 칸의 '이번 주 변한 것'만 5줄(규칙 기반, AI 미사용).
  questions(sec)   ④ 판단 질문 모음 — 결정 보드 맨 위. '결정함' → 기록장 결정 칸(제목 채움), 이미 결정한 질문은 ✅·아래로(브라우저에서만 복호화).
  contact_map(sec) ① 교육청 접점 지도 — 재구매 후보 칸. 17개 시도 × 마지막 접촉(기록장, 브라우저)·최근 공고·발주계획·경쟁사 출입·시즌 신호.
  stage_balance(sec) ② 강사 무대 균형판 — 3년차 교과서 칸 맨 위(연결고리 4번 카드 '자세히'). 숫자는 비공개 flow_chain.json stage(채팅으로 입력).
  rival_next(sec)  ⑤ 경쟁사 다음 수 — 경쟁사 변화 칸 맨 위. 작년 같은 시기(앞으로 90일) 경쟁사 계약 = 재발주 후보 → 예측 카드 + 우리 대응.
"""
import html
import re
from datetime import date, timedelta

E = lambda s: html.escape(str(s if s is not None else ""))
SIDO = ["서울", "부산", "대구", "인천", "광주", "대전", "울산", "세종", "경기", "강원", "충북", "충남", "전북", "전남", "경북", "경남", "제주"]
CSS = ("<style>.ip-t{width:100%;border-collapse:collapse;font-size:13px}.ip-t th,.ip-t td{padding:6px 8px;border-bottom:1px solid var(--border);text-align:left;vertical-align:top}"
       ".ip-t th{font-size:12px;color:var(--muted)}.ip-t .num{text-align:right}.ip-s{font-size:12px;color:var(--muted)}.ip-dot{display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:5px;vertical-align:middle}"
       ".ip-1{border:1px solid var(--border);border-left:4px solid var(--accent);border-radius:10px;padding:10px 14px;font-size:13.5px}.ip-1 ol{margin:4px 0 0;padding-left:20px;line-height:1.7}"
       ".ip-q li{padding:5px 0;border-bottom:1px dashed var(--border);list-style:none;display:flex;gap:8px;align-items:center;flex-wrap:wrap}.ip-q ol{padding:0;margin:0}.ip-q .ip-qd{color:#15803d;font-weight:700;font-size:12px}"
       ".ip-q li.ip-ok{opacity:.6}.ip-cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(280px,1fr));gap:10px}.ip-c{border:1px solid var(--border);border-radius:10px;padding:10px 12px;font-size:12.5px}"
       ".ip-c h5{margin:0 0 4px;font-size:14px}.ip-c ul{margin:4px 0;padding-left:18px}.ip-do{font-weight:700;margin-top:6px}.ip-k{display:flex;flex-wrap:wrap;gap:10px;margin:0 0 10px}"
       ".ip-k div{border:1px solid var(--border);border-radius:8px;padding:8px 12px;font-size:12.5px}.ip-k b{display:block;font-size:20px}.ip-bar{height:8px;background:var(--surface-2);border-radius:4px;overflow:hidden}.ip-bar i{display:block;height:100%}</style>")


def _won(a):
    a = a or 0
    return f"{a / 1e8:.1f}억" if a >= 1e8 else f"{a / 1e4:,.0f}만"


def _db():
    import rebuy_candidates as rc
    return rc, rc.load()


def _sido(region):
    r = (region or "").strip()
    return "광주" if r.startswith("전남광주") else next((s for s in SIDO if r.startswith(s)), "")


def _dedup(rows):
    """같은 기관·같은 과정(긴급·연도 표기 차이 무시)은 한 건으로 — 낙찰·계약 중복 제거."""
    seen, out = set(), []
    for r in rows:
        k = (r[0], r[1], re.sub(r"\(.*?\)|\s|20\d\d(학년도|년)?", "", r[3] or "")[:30])
        if k not in seen:
            seen.add(k)
            out.append(r)
    return out


# ── ⑤ 경쟁사 다음 수
def rival_pred(today=None):
    today = today or date.today()
    rc, db = _db()
    a, b = (today - timedelta(days=365)).isoformat(), (today - timedelta(days=275)).isoformat()
    rows = _dedup(db.execute("SELECT comp, org, region, course, amount, d FROM ct WHERE comp <> ? AND d BETWEEN ? AND ? ORDER BY amount DESC",
                             (rc.OWN, a, b)).fetchall())
    ours = {r[0] for r in db.execute("SELECT DISTINCT org FROM ct WHERE comp = ?", (rc.OWN,))}
    by = {}
    for comp, org, reg, course, amt, d in rows:
        g = by.setdefault(comp, dict(comp=comp, n=0, amt=0, sec=0, items=[], regs={}))
        g["n"] += 1
        g["amt"] += amt or 0
        g["sec"] += 1 if re.search(r"중등|중학|고등", course or "") else 0
        s = _sido(reg) or reg
        g["regs"][s] = g["regs"].get(s, 0) + (amt or 0)
        if len(g["items"]) < 4 and org not in {x["org"] for x in g["items"]}:
            nd = (date.fromisoformat(d) + timedelta(days=365)) if d else None
            g["items"].append(dict(org=org, reg=s, course=course, amt=amt, due=nd.isoformat() if nd else "", ours=org in ours,
                                   plan=(db.execute("SELECT title FROM pl WHERE org = ? LIMIT 1", (org,)).fetchone() or [""])[0]))
    out = sorted(by.values(), key=lambda g: -g["amt"])
    for g in out:
        g["top_regs"] = [k for k, _ in sorted(g["regs"].items(), key=lambda kv: -kv[1]) if k and k != "전국"][:3]
    return out


def rival_next(sec):
    P = rival_pred()
    if not P:
        return sec("🔮 경쟁사 다음 수 (앞으로 90일)", "", "<p class='ip-s'>데이터 준비 중</p>")
    cards = []
    for g in [g for g in P if g["n"] >= 2][:3]:
        li = "".join(f"<li><b>{E(x['reg'])}</b> {E((x['org'] or '').split()[-1] if x['org'] else '')} · {E((x['course'] or '')[:42])} · {_won(x['amt'])}"
                     f" <span class='ip-s'>재발주 예상 {E(x['due'][5:])}{' · 우리 고객' if x['ours'] else ''}{' · 발주계획 있음' if x['plan'] else ''}</span></li>" for x in g["items"])
        sec_p = round(g["sec"] / max(1, g["n"]) * 100)
        do = (f"{', '.join(g['top_regs'][:2])}에 공고 전 접촉 — 재발주 2~3개월 전이 제안 창" + (" · 중등 과정 비중 높음: 중등 강사 무대로 맞대응" if sec_p >= 30 else ""))
        cards.append(f"<div class='ip-c'><h5>{E(g['comp'])} <span class='ip-s'>{g['n']}건 · {_won(g['amt'])} · 중등 {sec_p}%</span></h5>"
                     f"<div class='ip-s'>주력 지역: {E(' · '.join(g['top_regs']))}</div><ul>{li}</ul><div class='ip-do'>우리 대응 · {E(do)}</div></div>")
    return CSS + sec("🔮 경쟁사 다음 수 (앞으로 90일)",
                     "작년 이맘때부터 3개월 사이에 경쟁사가 따낸 연수는 해마다 다시 나올 가능성이 큽니다. 아래는 곧 재발주될 후보와 우리가 먼저 할 일입니다(예측 후보, 최종 판단은 사람).",
                     "<div class='ip-cards'>" + "".join(cards) + "</div>")


# ── ① 교육청 접점 지도
def contact_rows(today=None):
    today = today or date.today()
    rc, db = _db()
    since60, since365 = (today - timedelta(days=60)).isoformat(), (today - timedelta(days=365)).isoformat()
    SS = rc._sido_state(today)
    rows = []
    for s in SIDO:
        like = s + "%"
        bid = db.execute("SELECT COUNT(*) FROM bd WHERE region LIKE ? AND d >= ?", (like, since60)).fetchone()[0]
        plan = db.execute("SELECT COUNT(*) FROM pl WHERE region LIKE ?", (like,)).fetchone()[0]
        rr = _dedup(db.execute("SELECT comp, org, region, course, amount, d FROM ct WHERE region LIKE ? AND comp <> ? AND d >= ?", (like, rc.OWN, since365)).fetchall())
        oo = _dedup(db.execute("SELECT comp, org, region, course, amount, d FROM ct WHERE region LIKE ? AND comp = ? AND d >= ?", (like, rc.OWN, since365)).fetchall())
        riv, own = (len(rr), sum(r[4] or 0 for r in rr)), (len(oo), sum(r[4] or 0 for r in oo))
        st = (SS.get(s) or ("", ""))[0]
        heat = min(100, bid * 5 + plan * 4 + (20 if st == "공개 신호" else 6 if st == "준비 신호" else 0) + min(20, riv[0]))
        rows.append(dict(s=s, bid=bid, plan=plan, riv_n=riv[0], riv_amt=riv[1], own_n=own[0], own_amt=own[1], st=st, heat=heat))
    return sorted(rows, key=lambda r: -r["heat"])


def contact_map(sec):
    R = contact_rows()
    tr = "".join(
        f"<tr data-sido='{E(r['s'])}'><td><b>{E(r['s'])}</b></td><td class='ip-last'><span class='ip-s'>기록 없음</span></td>"
        f"<td><div class='ip-bar' title='움직임 {r['heat']}'><i style='width:{r['heat']}%;background:{'#b91c1c' if r['heat'] >= 60 else '#b45309' if r['heat'] >= 30 else '#94a3b8'}'></i></div></td>"
        f"<td class='num'>{r['bid']}</td><td class='num'>{r['plan']}</td><td>{E(r['st'] or '-')}</td>"
        f"<td class='num'>{r['own_n']}건 · {_won(r['own_amt'])}</td><td class='num'>{r['riv_n']}건 · {_won(r['riv_amt'])}</td></tr>" for r in R)
    hot_gap = [r["s"] for r in R if r["heat"] >= 30 and r["own_n"] == 0][:4]
    lead = (f"<p style='margin:0 0 8px;font-size:13px'>움직임은 있는데 우리 계약이 없는 곳: <b>{E(' · '.join(hot_gap))}</b> — 접촉 기록이 90일 넘게 없으면 빨간색으로 바뀝니다.</p>" if hot_gap else "")
    return CSS + sec("🗺️ 교육청 접점 지도 (17개 시도)",
                     "연수원의 첫 고리는 교육청을 만나는 것입니다. 시도별 움직임(최근 60일 공고·발주계획·계획 신호·경쟁사 출입)과 우리 마지막 접촉일(기록장 영업 칸)을 한 표로 봅니다. "
                     "접촉일은 관리 비밀번호로 이 브라우저에서만 풀어 보여 줍니다.",
                     lead + "<div class='tbl-wrap'><table class='ip-t' id='ipMap'><thead><tr><th>시도</th><th>마지막 접촉</th><th>움직임</th><th class='num'>공고 60일</th>"
                     "<th class='num'>발주계획</th><th>2027 계획</th><th class='num'>우리 1년</th><th class='num'>경쟁사 1년</th></tr></thead><tbody>" + tr + "</tbody></table></div>")


# ── ② 강사 무대 균형판
def stage_balance(sec):
    import flow_chain as fc
    F = fc._pj("strategy_room/flow_chain.json", {}) or {}
    S = F.get("stage") or {}
    H = F.get("stage_hist") or []
    if S.get("stages_q") is None and not H:
        body = ("<p class='ip-s'>데이터 준비 중 — 분기마다 아래 네 숫자를 채팅으로 알려 주시면 채웁니다(실명 없이).</p>"
                "<ul class='ip-s'><li>이번 분기 연수·특강·랩파티 무대 수</li><li>상위 1인 강사가 맡은 무대 비중(%)</li>"
                "<li>처음 무대에 선 신규 강사 수</li><li>고경력·저경력 교사 짝 무대 수</li></ul>")
    else:
        top = S.get("top1_share_pct")
        k = (f"<div class='ip-k'><div>분기 무대<b>{E(S.get('stages_q', '-'))}</b></div><div>상위 1인 비중<b style='color:{'#b91c1c' if (top or 0) >= 50 else '#15803d'}'>{E(top if top is not None else '-')}%</b>목표 50% 이하</div>"
             f"<div>신규 강사<b>{E(S.get('new_instructors_q', '-'))}</b>목표 분기 3명</div><div>고·저경력 짝<b>{E(S.get('pairs_q', '-'))}</b></div></div>")
        hist = "".join(f"<tr><td>{E(h.get('q'))}</td><td class='num'>{E(h.get('stages'))}</td><td class='num'>{E(h.get('top1'))}%</td><td class='num'>{E(h.get('new'))}</td><td class='num'>{E(h.get('pairs'))}</td></tr>" for h in H[-6:])
        body = k + (f"<div class='tbl-wrap'><table class='ip-t'><thead><tr><th>분기</th><th class='num'>무대</th><th class='num'>상위 1인</th><th class='num'>신규</th><th class='num'>짝</th></tr></thead><tbody>{hist}</tbody></table></div>" if hist else "")
    return CSS + sec("🎤 강사 무대 균형판", "강사 한 사람에게 쏠리면 그 관계가 약해질 때 무대 전체가 흔들립니다. 새 강사를 세우는 속도와 쏠림을 분기마다 봅니다.", body)


# ── ④ 판단 질문 모음
def _questions():
    import flow_chain as fc
    qs = [(f"{x['n']} {x['t']}", x["q"], x["go"]) for x in fc.nodes()]
    F = fc._pj("strategy_room/flow_chain.json", {}) or {}
    qs += [("직접 추가", q, "decide") for q in (F.get("questions") or []) if isinstance(q, str)]
    return qs


def questions(sec):
    Q = _questions()
    li = "".join(f"<li data-q='{E(q)}'><span class='ip-s'>{E(src)}</span><b>{E(q)}</b><span class='ip-qd' hidden></span>"
                 f"<button type='button' class='sm ip-dec' data-q='{E(q)}'>결정함 → 기록</button>"
                 f"<button type='button' class='sm' onclick='admPane(\"{E(go)}\")'>근거 보기</button></li>" for src, q, go in Q)
    return CSS + sec(f"❓ 판단 질문 모음 ({len(Q)})",
                     "화면 곳곳의 판단 질문을 한곳에 모았습니다. '결정함'을 누르면 기록장 결정 칸에 질문이 채워지고, 저장한 질문은 ✅ 표시와 함께 아래로 내려갑니다. 새 질문은 채팅으로 추가합니다.",
                     f"<div class='ip-q'><ol id='ipQ'>{li}</ol></div>")


# ── ③ 월요일 한 장
def monday(sec):
    today = date.today()
    wk = (today - timedelta(days=7)).isoformat()
    lines = []
    try:
        import flow_chain as fc
        R = fc.big_radar()
        new_up = [u for u in R["up"] if str(u.get("d", ""))[:10] >= wk]
        lines.append(("🎯 대형 사업", f"3.5억 이상 다가오는 공고·발주계획 {len(R['up'])}건" + (f", 이번 주 새로 {len(new_up)}건" if new_up else ", 이번 주 새 건 없음"), "rebuy"))
    except Exception:  # noqa: BLE001
        pass
    try:
        rc, db = _db()
        rows = _dedup(db.execute("SELECT comp, org, region, course, amount, d FROM ct WHERE comp <> ? AND d >= ? ORDER BY amount DESC", (rc.OWN, wk)).fetchall())
        top = rows[0] if rows else None
        lines.append(("⚔️ 경쟁사", f"최근 7일 계약 {len(rows)}건 · {_won(sum(r[4] or 0 for r in rows))}" + (f" (최대 {top[0]} {_sido(top[2]) or top[2]} {_won(top[4])})" if top else ""), "comp"))
        W = rc.weekly10(db, rc.rebuy(db), rc.conquest(db))
        if W:
            lines.append(("📞 접촉", "이번 주 1~3순위: " + " · ".join(x["short"] for x in W[:3]), "rebuy"))
    except Exception:  # noqa: BLE001
        pass
    try:
        import creator_stage as cs
        Wt = cs._watch() or {}
        T = Wt.get("targets") or {}
        ch = [t.get("label") for t in T.values() if any((s.get("changed_at") or "") >= wk for s in t.get("sites") or [])]
        nn = sum(1 for t in T.values() for x in t.get("news") or [] if x.get("d", "") >= wk)
        if T:
            lines.append(("🛰️ 크리에이터", (f"사이트 변화: {', '.join(ch)}" if ch else "사이트 변화 없음") + f" · 뉴스 {nn}건", "cwatch"))
    except Exception:  # noqa: BLE001
        pass
    try:
        import flow_chain as fc
        N = fc.nodes()
        weak = next((x for x in N if x["st"] == "bad"), None)
        if weak:
            lines.append(("🔗 약한 고리", f"{weak['n']} {weak['t']} — {weak['do']}", "flow"))
    except Exception:  # noqa: BLE001
        pass
    if not lines:
        return ""
    li = "".join(f"<li><b>{E(a)}</b> · {E(b)} <button type='button' class='sm' style='font-size:11.5px' onclick='admPane(\"{E(g)}\")'>보기</button></li>" for a, b, g in lines[:5])
    return CSS + sec(f"📰 이번 주 한 장 ({today.isoformat()} 기준)", "관리 칸 26개에서 이번 주에 바뀐 것만 다섯 줄로 모았습니다. 매일 갱신되며 월요일에 먼저 보세요.",
                     f"<div class='ip-1'><ol>{li}</ol></div>")


if __name__ == "__main__":
    sec = lambda t, s, b: f"<section><h2>{t}</h2><p>{s}</p>{b}</section>"
    for f in (monday, questions, contact_map, stage_balance, rival_next):
        out = f(sec)
        print(f.__name__, len(out))
    for g in rival_pred()[:3]:
        print(g["comp"], g["n"], _won(g["amt"]), g["top_regs"], [x["org"] for x in g["items"]])
    for r in contact_rows()[:6]:
        print(r)
