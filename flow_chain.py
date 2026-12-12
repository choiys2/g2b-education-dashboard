#!/usr/bin/env python3
"""관리 탭 '🔗 연결고리 한 장' + '🎯 대형 사업 레이더' + '🤝 컨소 파트너' (사용자 지시 2026-12-12).

세계관(비공개 strategy_room/context.md): 연수원 = 교육청 접점 → (대형은 컨소) → 강사 무대 → 교사 네트워크 → 서비스·회원으로 잇는 다리.
자료는 각 칸에서 따로 돌지만, 이 한 장이 7개 고리를 순서대로 잇고 '가장 약한 고리'와 다음 행동을 보여 준다.
  0 교육청 접점   : season_watch(계획 공개 시도) + 이번 주 접촉 10곳
  1 대형 사업 포착 : 3.5억 이상(우리가 직접 들어갈 수 있는 규모) 계약·공고·발주계획 — 공개 자료
  2 컨소 파트너    : 비공개 flow_chain.json partners(기관 단위, 실명 없음)
  3 컨소 제안·수주 : 비공개 flow_chain.json consortium
  4 강사 무대      : 비공개 flow_chain.json stage(숫자만)
  5 교사 네트워크  : partners 중 교사 단체 + network
  6 서비스·회원    : 비공개 member_analysis.json(연도별 수강 회원) + service
내부 판단이 들어간 화면이라 관리 탭에만 싣는다. 외부 호출·비용 없음.
"""
import html
import json
import os
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).parent
BIG = 350_000_000  # 지방계약 고시금액(개정안 3.5억) — 이 이상만 비상(대기업)이 직접 입찰 가능
E = lambda s: html.escape(str(s if s is not None else ""))
REL = {"강": 3, "중": 2, "약": 1, "없음": 0}


def _private():
    env = os.environ.get("PRIVATE_DATA_DIR", "").strip()
    for d in ([Path(env)] if env else []) + [HERE / "_private", HERE / "private.local", HERE.parent / "vs-insight-private"]:
        if d.is_dir():
            return d
    return None


def _pj(rel, default):
    p = _private()
    try:
        return json.loads((p / rel).read_text(encoding="utf-8")) if p else default
    except (OSError, ValueError):
        return default


def _won(a):
    a = a or 0
    return f"{a / 1e8:.1f}억" if a >= 1e8 else f"{a / 1e4:,.0f}만"


# ---------- 1 대형 사업 레이더 ----------
def big_radar(today=None):
    import rebuy_candidates as rc
    today = today or date.today()
    db = rc.load()
    y1 = (today - timedelta(days=365)).isoformat()
    seen, wins = set(), {}
    for org, course, amt, comp, d in db.execute("SELECT org, course, amount, comp, d FROM ct WHERE amount >= ? AND d >= ?", (BIG, y1)):
        k = (org, (course or "")[:40], amt)
        if k in seen:
            continue  # 낙찰·계약 두 경로 중복 제거
        seen.add(k)
        w = wins.setdefault(comp, [0, 0])
        w[0] += 1
        w[1] += amt or 0
    ok = lambda t: rc.TRAIN.search(t) and not rc.EXCL.search(t)
    up, seen = [], set()
    for org, t, a, d in db.execute("SELECT org, title, amount, d FROM bd WHERE amount >= ? AND d >= ? ORDER BY d DESC", (BIG, (today - timedelta(days=120)).isoformat())):
        k = (org, (t or "").replace("(새로공고)", "")[:40])
        if ok(t or "") and k not in seen:
            seen.add(k)
            up.append(dict(src="공고", org=org, t=t, a=a, d=d))
    for org, t, a, m in db.execute("SELECT org, title, amount, m FROM pl WHERE amount >= ?", (BIG,)):
        k = (org, (t or "")[:40])
        if ok(t or "") and k not in seen:
            seen.add(k)
            up.append(dict(src="발주계획", org=org, t=t, a=a, d=str(m)))
    last_win = {}
    for org, comp, d in db.execute("SELECT org, comp, MAX(d) FROM ct WHERE amount >= 100000000 GROUP BY org, comp"):
        if org not in last_win or d > last_win[org][1]:
            last_win[org] = (comp, d)
    for u in up:
        u["rival"] = (last_win.get(u["org"]) or ("", ""))[0]
    own = wins.get(rc.OWN, [0, 0])
    total = sum(v[0] for v in wins.values())
    return dict(wins=wins, own=own, total=total, amt=sum(v[1] for v in wins.values()), up=up[:20])


def build_radar(sec):
    try:
        R = big_radar()
    except Exception as e:  # noqa: BLE001
        print(f"[경고] 대형 사업 레이더 실패: {type(e).__name__}")
        return ""
    w = " · ".join(f"{E(k)} {v[0]}건({_won(v[1])})" for k, v in sorted(R["wins"].items(), key=lambda x: -x[1][1]))
    rows = "".join(
        f"<tr><td>{E(u['src'])}</td><td>{E(str(u['d'])[:10])}</td><td><b>{E(u['org'].split()[-1] if u['org'] else '')}</b></td>"
        f"<td>{E((u['t'] or '')[:60])}</td><td class='num'>{_won(u['a'])}</td><td>{E(u['rival']) or '-'}</td></tr>" for u in R["up"])
    body = (f"<p style='margin:0 0 8px;font-size:13px'>최근 1년 3.5억 이상 연수 계약 <b>{R['total']}건·{_won(R['amt'])}</b> — {w or '없음'}. "
            f"우리 <b>{R['own'][0]}건</b>.</p>"
            + (f"<div class='tbl-wrap'><table class='fc-t'><thead><tr><th>구분</th><th>날짜</th><th>기관</th><th>사업</th><th>금액</th><th>최근 대형 수주사</th></tr></thead><tbody>{rows}</tbody></table></div>"
               if rows else "<p style='color:var(--muted)'>최근 120일 3.5억 이상 연수 공고·발주계획 없음</p>"))
    return sec("🎯 대형 사업 레이더 (3.5억 이상 — 직접 입찰 가능 구간)",
               "비상은 대기업이라 1억 미만(소기업·소상공인 제한)·1억~고시금액(중소기업 제한) 입찰에는 직접 들어가기 어렵습니다(건별 공고 확인). "
               "그래서 우리가 싸우는 시장은 고시금액(지방계약 개정안 3.5억) 이상이고, 대형은 컨소가 기본입니다. 공고·발주계획을 일찍 잡아 컨소를 꾸릴 시간을 버는 표입니다. 같은 계약 중복은 지웠습니다.",
               body)


# ---------- 2·3·5 파트너·컨소 ----------
def build_partners(sec):
    F = _pj("strategy_room/flow_chain.json", {}) or {}
    P = F.get("partners") or []
    C = F.get("consortium") or []
    if not P and not C:
        return sec("🤝 컨소 파트너 지도", "", "<p style='color:var(--muted)'>데이터 준비 중</p>")
    types = []
    for p in P:
        if p.get("type") not in types:
            types.append(p.get("type"))
    col = {3: "#15803d", 2: "#0f6cbd", 1: "#b45309", 0: "var(--muted)"}
    grid = "".join(
        f"<div class='fc-pg'><h4>{E(t)}</h4>" + "".join(
            f"<div class='fc-p'><b>{E(p['name'])}</b> <span style='color:{col[REL.get(p.get('rel'), 0)]};font-weight:700'>관계 {E(p.get('rel', '없음'))}</span>"
            + (f" · 최근 {E(p['last'])}" if p.get("last") else "")
            + f"<div class='fc-s'>맞는 사업: {E(p.get('fit', ''))}</div>" + (f"<div class='fc-s'>{E(p['note'])}</div>" if p.get("note") else "") + "</div>"
            for p in sorted([x for x in P if x.get("type") == t], key=lambda x: -REL.get(x.get("rel"), 0))) + "</div>"
        for t in types)
    crow = "".join(f"<tr><td><b>{E(c.get('name'))}</b></td><td>{E(c.get('target_org', ''))}</td><td class='num'>{_won(c.get('amount'))}</td>"
                   f"<td>{E(', '.join(c.get('partners') or []))}</td><td>{E(c.get('stage', ''))}</td><td>{E(c.get('next', ''))} {E(c.get('due', ''))}</td></tr>" for c in C)
    cons = (f"<div class='tbl-wrap'><table class='fc-t'><thead><tr><th>사업</th><th>발주</th><th>금액</th><th>파트너</th><th>단계</th><th>다음</th></tr></thead><tbody>{crow}</tbody></table></div>"
            if crow else "<p style='color:var(--muted);font-size:13px'>진행 중인 컨소 제안이 없습니다. 대형 사업 레이더에서 후보를 고르면 채팅으로 '○○ 사업 컨소 시작, 파트너 ○○'라고 알려 주세요.</p>")
    return (sec("🤝 컨소 파트너 지도 (기관 단위)",
                "대형 사업은 컨소가 기본이고, KERIS 사업은 초기 이후 대학 산학단으로 가는 흐름입니다. 사내 CP가 각자 가진 관계를 회사 자산으로 한 장에 모았습니다. "
                "관계 강도·최근 접촉은 채팅으로 알려 주시면 갱신합니다(개인 실명은 적지 않습니다).", f"<div class='fc-pgs'>{grid}</div>")
            + sec("📑 컨소 제안 진행", "연수 + 플랫폼(AI 기업) + 대학 3자 패키지가 기본형입니다.", cons))


# ---------- 한 장 ----------
def _season():
    try:
        import season_watch as sw
        T = sw.track()
        return sum(1 for x in T if x["st"] == "공개 신호"), sw.in_season()
    except Exception:  # noqa: BLE001
        return 0, False


def nodes():
    F = _pj("strategy_room/flow_chain.json", {}) or {}
    P = F.get("partners") or []
    C = F.get("consortium") or []
    M = _pj("strategy_room/member_analysis.json", {}) or {}
    out = []
    pub, ins = _season()
    try:
        import rebuy_candidates as rc
        db = rc.load()
        W = rc.weekly10(db, rc.rebuy(db), rc.conquest(db))
        top = W[0]["short"] if W else ""
    except Exception:  # noqa: BLE001
        W, top = [], ""
    out.append(dict(n="0", t="교육청 접점", k=f"계획 공개 {pub}/17", st="ok" if pub >= 5 else "warn",
                    why="연수원이 교육청을 만나는 자리. 2027 계획이 공개되는 지금이 접점의 적기입니다." if ins else "교육청과의 정기 접점이 모든 고리의 출발점입니다.",
                    do=f"이번 주 접촉 10곳 진행(1순위 {top})" if top else "이번 주 접촉 10곳 진행", go="rebuy", q="어느 교육청을 이번 주에 만나나?"))
    try:
        R = big_radar()
    except Exception:  # noqa: BLE001
        R = dict(own=[0, 0], total=0, up=[], wins={})
    out.append(dict(n="1", t="대형 사업 포착", k=f"우리 {R['own'][0]} / {R['total']}건", st="bad" if R["own"][0] == 0 else "warn",
                    why=f"직접 들어갈 수 있는 3.5억 이상 시장에서 아직 수주가 없습니다. 다가오는 공고·발주계획 {len(R['up'])}건.",
                    do="공고 전 6개월에 대상 사업을 정하고 컨소를 꾸린다", go="rebuy", q="올해 컨소로 노릴 대형 사업 2개는?"))
    strong = sum(1 for p in P if REL.get(p.get("rel"), 0) >= 2 and p.get("type") != "교사 단체")
    uni = sum(1 for p in P if p.get("type") == "대학 산학단" and REL.get(p.get("rel"), 0) >= 2)
    out.append(dict(n="2", t="컨소 파트너", k=f"관계 중 이상 {strong}곳 · 대학 {uni}곳", st="bad" if uni == 0 else "warn" if strong < 4 else "ok",
                    why="KERIS는 대학 산학단으로, 대형은 컨소로 갑니다. 대학·교수·AI 기업 관계가 수주의 선행 조건입니다.",
                    do="대학 산학단 1곳과 공동 사업 탐색 미팅" if uni == 0 else "관계 '중' 파트너를 '강'으로", go="partners", q="대학·AI 기업 중 누구와 먼저 손잡나?"))
    act = [c for c in C if c.get("stage") not in ("결과",)]
    out.append(dict(n="3", t="컨소 제안·수주", k=f"진행 {len(act)}건", st="bad" if not act else "ok",
                    why="연수 + 플랫폼(AI 기업) + 대학 3자 패키지가 기본형. 서비스의 공기관 진출과도 같은 길입니다.",
                    do="교육청 AI 사업용 컨소 표준안 1개 준비", go="studio", q="첫 컨소 제안의 역할 분담은?"))
    S = F.get("stage") or {}
    has = S.get("new_instructors_q") is not None
    out.append(dict(n="4", t="강사 무대", k=(f"신규·성장 강사 무대 {S.get('stages_q')}회 · 상위 1인 {S.get('top1_share_pct')}%" if has else "입력 대기"),
                    st=("ok" if has and (S.get("top1_share_pct") or 100) < 50 else "warn") if has else "none",
                    why="특정 강사 연계는 이제 다른 곳도 따라옵니다. 신규 강사를 키우는 무대와 고·저경력 연계(샘브릿지)가 새 우위입니다.",
                    do="분기 신규 강사 무대 수·상위 1인 의존도를 채팅으로 알려 주기", go="tb3", q="다음 분기 새로 세울 강사 3명은?"))
    tg = [p for p in P if p.get("type") == "교사 단체"]
    tgs = sum(1 for p in tg if REL.get(p.get("rel"), 0) >= 2)
    ev = (F.get("events") or [])[-1:]
    evk = ""
    if ev:
        e0 = ev[0]
        sec_n = (e0.get("mid") or 0) + (e0.get("high") or 0)
        evk = f" · 최근 {e0.get('name', '')} {e0.get('n', 0)}명(중·고 {round(sec_n / max(1, e0.get('n') or 1) * 100)}%)"
    out.append(dict(n="5", t="교사 네트워크", k=f"교사 단체 {tgs}/{len(tg)}곳 관계 중 이상{evk}", st="warn" if tgs < len(tg) / 2 else "ok",
                    why="아이디어를 가져가는 회사가 아니라 무대를 주는 회사로 — 공정한 보상과 공동 무대가 주도권을 만듭니다.",
                    do="교사 단체 1곳과 공동 실시간 연수(기여 표기·수익 배분 명시)", go="cwatch", q="교사 아이디어를 어떻게 보상할까?"))
    by = {r["y"]: r for r in (M.get("by_year") or [])}
    if 2020 in by and 2025 in by:
        ch = (by[2025]["mem"] - by[2020]["mem"]) / by[2020]["mem"] * 100
        k6 = f"연수 수강 회원 {by[2025]['mem']:,}명(2025) · 2020 대비 {ch:+.0f}%"
        st6 = "bad" if ch < -20 else "warn"
    else:
        k6, st6 = "데이터 준비 중", "none"
    out.append(dict(n="6", t="서비스·회원 연결", k=k6, st=st6,
                    why="연수원은 서비스와 연수를 잇는 다리. 지금 회원 활동은 교과서 자료 다운로드에 머뭅니다.",
                    do="다운로드 → 연수 → 서비스 재방문 전환율을 매월 1~7일 내부 자료로 채우기", go="member", q="연수 이수 교사를 어느 서비스로 이을까?"))
    return out


def build(sec):
    N = nodes()
    lab = {"ok": ("양호", "#15803d"), "warn": ("보강", "#b45309"), "bad": ("막힘", "#b91c1c"), "none": ("입력 대기", "var(--muted)")}
    weak = next((x for x in N if x["st"] == "bad"), None) or next((x for x in N if x["st"] == "warn"), None)

    def card(x):
        l, c = lab[x["st"]]
        return (f"<div class='fc-c' style='--st:{c}'><div class='fc-h'><span class='fc-n'>{E(x['n'])}</span><b>{E(x['t'])}</b>"
                f"<span class='fc-st'>{l}</span></div><div class='fc-k'>{E(x['k'])}</div><p>{E(x['why'])}</p>"
                f"<div class='fc-do'>다음 행동 · {E(x['do'])}</div><div class='fc-q'>판단 질문 · {E(x['q'])}</div>"
                f"<button type='button' class='fc-go' onclick='admPane(\"{E(x['go'])}\")'>자세히 보기 →</button></div>")
    top = N[:4]
    bot = list(reversed(N[4:]))
    arrow = "<div class='fc-a' aria-hidden='true'>→</div>"
    larrow = "<div class='fc-a' aria-hidden='true'>←</div>"
    row1 = arrow.join(card(x) for x in top)
    row2 = larrow.join(card(x) for x in bot)
    css = ("<style>.fc-flow{display:grid;gap:10px}.fc-row{display:grid;grid-template-columns:1fr 18px 1fr 18px 1fr 18px 1fr;align-items:stretch;gap:4px}"
           ".fc-row2{grid-template-columns:1fr 18px 1fr 18px 1fr 18px 1fr}.fc-a{display:flex;align-items:center;justify-content:center;color:var(--muted);font-weight:700}"
           ".fc-c{border:1px solid var(--border);border-top:4px solid var(--st);border-radius:10px;padding:10px 12px;background:var(--surface);display:flex;flex-direction:column;gap:5px;font-size:12.5px}"
           ".fc-h{display:flex;align-items:center;gap:6px}.fc-h b{font-size:14px}.fc-n{display:inline-flex;width:20px;height:20px;border-radius:50%;background:var(--surface-2);align-items:center;justify-content:center;font-size:11.5px;font-weight:700}"
           ".fc-st{margin-left:auto;font-size:11.5px;font-weight:700;color:var(--st)}.fc-k{font-size:15px;font-weight:700;color:var(--ink)}.fc-c p{margin:0;color:var(--ink-2);line-height:1.5}"
           ".fc-do{font-weight:700}.fc-q{color:var(--muted)}.fc-go{all:unset;cursor:pointer;margin-top:auto;font-size:12px;font-weight:700;color:var(--accent)}.fc-go:focus-visible{outline:2px solid var(--accent)}"
           ".fc-back{font-size:12px;color:var(--muted);text-align:right}.fc-weak{border:1px solid #b91c1c55;background:color-mix(in srgb,#b91c1c 6%,var(--surface));border-radius:10px;padding:10px 14px;font-size:13.5px;margin-bottom:10px}"
           ".fc-t{width:100%;border-collapse:collapse;font-size:13px}.fc-t th,.fc-t td{padding:6px 8px;border-bottom:1px solid var(--border);text-align:left;vertical-align:top}.fc-t th{font-size:12px;color:var(--muted)}.fc-t .num{text-align:right}"
           ".fc-pgs{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:10px}.fc-pg h4{margin:0 0 6px;font-size:13px}.fc-p{border:1px solid var(--border);border-radius:8px;padding:8px 10px;margin-bottom:6px;font-size:12.5px}.fc-s{color:var(--muted);font-size:12px;margin-top:2px}"
           "@media (max-width:980px){.fc-gap{display:none}.fc-row,.fc-row2{grid-template-columns:1fr}.fc-a{transform:rotate(90deg);height:16px}}</style>")
    weak_html = (f"<div class='fc-weak'>🔎 <b>지금 가장 약한 고리: {E(weak['n'])} {E(weak['t'])}</b> — {E(weak['do'])}. "
                 f"이 고리가 풀려야 다음 고리로 힘이 넘어갑니다.</div>") if weak else ""
    where = [("0 교육청 접점", "2027 시즌 감시 · 이번 주 접촉 10곳", "교육청 인사이트 · 재구매 후보", "매일"),
             ("1 대형 사업 포착", "3.5억 이상 계약·공고·발주계획", "재구매 후보 › 대형 사업 레이더", "매일"),
             ("2 컨소 파트너", "대학·교수·AI 기업·교사 단체 관계", "🤝 컨소 파트너", "수시(채팅)"),
             ("3 컨소 제안·수주", "컨소 진행표 · 제안서", "🤝 컨소 파트너 · 제안서 스튜디오", "수시(채팅)"),
             ("4 강사 무대", "신규·성장 강사 무대 수 · 상위 1인 의존도", "이 한 장(숫자) · 교과서·저자", "분기"),
             ("5 교사 네트워크", "교사 단체 관계 · 공동 무대 · 아이디어 보상", "🤝 컨소 파트너 · 교사 생태계", "수시"),
             ("6 서비스·회원", "수강 회원 추이 · 전환율", "회원·교사 세그먼트", "매월 1~7일")]
    tbl = ("<div class='tbl-wrap'><table class='fc-t'><thead><tr><th>고리</th><th>무엇을 보나</th><th>자료가 있는 칸</th><th>갱신</th></tr></thead><tbody>"
           + "".join(f"<tr><td><b>{E(a)}</b></td><td>{E(b)}</td><td>{E(c)}</td><td>{E(d)}</td></tr>" for a, b, c, d in where) + "</tbody></table></div>")
    flow = (css + weak_html + f"<div class='fc-flow'><div class='fc-row'>{row1}</div><div class='fc-back'>↓ 수주가 강사 무대·교사 네트워크로 이어집니다</div>"
            f"<div class='fc-row fc-row2'><div class='fc-gap'></div><div class='fc-gap'></div>{row2}</div><div class='fc-back'>⟲ 6 서비스·회원 활동이 다시 0 교육청 접점의 근거가 됩니다</div></div>")
    return (sec("🔗 연결고리 한 장 — 교육청 접점에서 서비스까지",
                "자료는 각 칸에서 따로 돌지만 판단은 이 순서로 합니다. 연수원은 교육청을 만나고(0), 직접 들어갈 수 있는 대형 사업을 일찍 잡아(1), "
                "대학·교수·AI 기업과 컨소로 따내고(2·3), 그 무대에서 강사를 키우고(4), 교사 네트워크의 주도권을 잡아(5), 서비스·회원 활동으로 잇습니다(6). "
                "카드의 '자세히 보기'를 누르면 자료가 있는 칸으로 갑니다.", flow)
            + sec("🗂️ 자료 위치표", "각 고리의 근거가 어느 칸에 있고 언제 갱신되는지입니다.", tbl))


if __name__ == "__main__":
    for x in nodes():
        print(x["n"], x["t"], x["k"], x["st"], "|", x["do"])
    R = big_radar()
    print(R["wins"], len(R["up"]))
    for u in R["up"][:8]:
        print(u)
