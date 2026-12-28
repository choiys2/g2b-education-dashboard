"""관리 첫 화면 '0. 전체흐름' — 위치 → 결정 → 두 가치사슬 → KPI·매출 → 앞으로·위험.

값은 비공개 strategy_room 과 공개 수집 자료에서만 읽는다(코드에 목표·실적을 적지 않는다).
관리 비밀번호 암호문 안에만 실린다. 외부 AI·네트워크 없음.
"""
import ast
import json
import re
from datetime import date, timedelta
from html import escape as h
from pathlib import Path

import flow_view

HERE = Path(__file__).resolve().parent


def _json(path, default=None):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default if default is not None else {}


def _items(room):
    """주간 업무 항목(v2030/map.py 의 W·ITEMS 상수)을 실행하지 않고 읽는다."""
    out, week = [], ""
    try:
        tree = ast.parse((room / "v2030" / "map.py").read_text(encoding="utf-8"))
    except (OSError, SyntaxError):
        return "", []
    for n in tree.body:
        if isinstance(n, ast.Assign):
            names = [e.id for t in n.targets for e in (t.elts if isinstance(t, ast.Tuple) else [t]) if isinstance(e, ast.Name)]
            try:
                v = ast.literal_eval(n.value)
            except ValueError:
                continue
            if names == ["ITEMS"]:
                out = v
            elif names[:1] == ["W"]:
                week = v[0]
    return week, out


def _box(title, body, links=()):
    go = "".join(f"<button type='button' class='af-go' onclick=\"admPane('{k}')\">→ {h(t)}</button>" for k, t in links)
    return f"<div class='af-box'><h4>{h(title)}</h4>{body}<div>{go}</div></div>"


def _table(head, rows):
    if not rows:
        return "<p>데이터 준비 중</p>"
    return ("<div class='af-t'><table><thead><tr>" + "".join(f"<th>{h(c)}</th>" for c in head) + "</tr></thead><tbody>"
            + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows) + "</tbody></table></div>")


def _chain(steps):
    return "<ol class='af-chain'>" + "".join(
        f"<li class='{'' if ok else 'gap'}'><b>{h(n)}</b><span>{h(v)}</span></li>" for n, v, ok in steps) + "</ol>"


def _public():
    """일반 화면과 같은 조건으로 센다(마감 전 공고는 같은 함수를 쓴다 — 2026-12-28 관리 2건·일반 0건으로 어긋남)."""
    bids = len(flow_view.open_bids(flow_view.kst_today()))
    plans = sum(bool(re.search("(교원|교사|교직원).*연수|직무연수", p.get("t", ""))) for p in flow_view._lines("order_plans.jsonl"))
    return bids, plans


def _health():
    """수집 상태 한 줄 + 비어 있는 범위. 감시 기록은 배포 끝에 남으므로 직전 배포 기준이다."""
    last = {}
    try:
        for line in (HERE / "history" / "pipeline_watch.jsonl").read_text(encoding="utf-8").splitlines():
            r = json.loads(line) if line.strip() else {}
            if r and not r.get("quick"):
                last = r
    except (OSError, ValueError):
        pass
    bad = [f"{c['n']}: {c['m']}" for c in last.get("checks", []) if not c.get("ok")]
    gaps = []
    ec = _json(HERE / "history" / "edu_contracts_status.json")
    for key, name in (("jbe", "전북"), ("gne", "경남"), ("sen", "서울"), ("pen", "부산")):
        st = ec.get(key) or {}
        if st.get("error"):
            gaps.append(f"{name} {st.get('fail_since') or '?'}부터 멈춤")
        elif st.get("skipped"):
            gaps.append(f"{name} 수집 제외")
    head = "데이터 준비 중" if not last else "이상 없음" if not bad else f"<b class='af-warn'>확인 필요 {len(bad)}건</b>"
    out = f"<div class='af-health'><p><b>수집 상태</b> {head} · 기준 {h(str(last.get('at') or '-'))}</p>"
    if bad:
        out += "<ul>" + "".join(f"<li>{h(b[:120])}</li>" for b in bad) + "</ul>"
    if gaps:
        out += (f"<p><b class='af-warn'>교육청 수의계약의 빠진 범위</b>: {h(' · '.join(gaps))}. "
                "이 자료의 지역 비교·점유율은 빠진 지역을 빼고 읽습니다.</p>")
    return out + "</div>"


def _ask(m, who=""):
    """질문 한 줄: 중요도 표시 + 완료·이어짐(id 로 다음 주까지 기억)."""
    r, key = flow_view.rich, re.sub('[^a-z0-9-]', '', str(m.get('id') or ''))
    q = f"<mark>{r(m.get('q'))}</mark>" if m.get('lv') == 1 else r(m.get('q'))
    return (f"<li data-ck='{key}'><span class='af-q wk-ser'>{who}{q}</span><small class='wk-src'>{'이번 주 꼭' if m.get('lv') == 1 else '방향'} · {r(m.get('why'))}</small>"
            "<span class='af-ck'><button type='button' data-s='done' aria-pressed='false' disabled>완료</button><button type='button' data-s='carry' aria-pressed='false' disabled>이어짐</button></span></li>")


def _sec(t, sub=""):
    return f"<div class='wk-sec'><h3>{t}</h3><small>{sub}</small></div>"


def _team(T):
    """이번 주 사업총괄의 지면: 보고에서 꺼낼 말 → 1·2셀 → 부서에 물을 것(비공개 weekly_flow.json admin.team)."""
    if not T.get("cells"):
        return ""
    r = flow_view.rich
    say = "".join(f"<li>{r(x)}</li>" for x in T.get("say") or [])
    chk = f"<ul class='af-qs'>{_ask(T['check'])}</ul>" if T.get("check") else ""
    cells = "".join(f"<article><span class='wk-kick'>{h(c.get('name', ''))}</span><h4>{r(c.get('head'))}</h4><ul>" + "".join(f"<li>{r(x)}</li>" for x in c.get("now") or [])
                    + f"</ul><span class='wk-lb'>길게 준비할 것</span><p>{r(c.get('long'))}</p><span class='wk-lb'>제가 물을 것</span><ul class='af-qs'>"
                    + "".join(_ask(m) for m in c.get("asks") or []) + "</ul></article>" for c in T["cells"])
    depts = "".join(f"<article><span class='wk-kick'>{h(d.get('who', ''))}</span><p>{r(d.get('news'))}</p><ul class='af-qs'>{_ask(d)}</ul></article>" for d in T.get("depts") or [])
    return ("<div id='afCk'>" + _sec("이번 주 보고에서 꺼낼 말", h(T.get('src', ''))) + f"<ol class='af-say wk-ser'>{say}</ol>{chk}"
            + _sec("1셀·2셀과 나눌 이야기", "<mark>형광펜</mark>은 이번 주에 꼭 · <span id='afCkSt' role='status'></span>") + f"<div class='wk-cols af-2'>{cells}</div>"
            + _sec("다른 부서에 물어볼 것") + f"<div class='wk-cols'>{depts}</div>"
            + "<button type='button' class='af-go' id='afCkMore' hidden></button></div>")


def _weekly():
    """이번 주 판단(비공개 weekly_flow.json 의 admin). 매주 월요일 Claude 가 새로 쓴다."""
    W = flow_view.load()
    A = W.get("admin") or {}
    if not A.get("title"):
        return _health() + "<p>이번 주 판단: 데이터 준비 중</p>"
    r, today = flow_view.rich, flow_view.kst_today()

    def go(k, t):
        return f"<button type='button' class='af-go' onclick=\"admPane('{re.sub('[^a-z0-9]', '', str(k))}')\">{h(str(t))} →</button>"

    warn = "<p class='wk-kick'>지난주 판단입니다 · 갱신 필요</p>" if flow_view.stale(W.get("as_of"), today) else ""
    js = "".join(f"<article{' class=wk-lead' if i == 0 else ''}><span class='wk-kick'>{h(' → '.join(map(str, j.get('chain') or [])))}</span><h4>{r(j.get('h'))}</h4>"
                 + "".join(f"<span class='wk-lb'>{t}</span><p>{r(j.get(k))}</p>" for k, t in (("out", "바깥 상황"), ("in", "우리 상황"), ("so", "제 생각"), ("but", "걸리는 점")) if j.get(k))
                 + "".join(go(k, t) for k, t in j.get("links") or []) + "</article>" for i, j in enumerate(A.get("judgments") or []))
    gs = "".join(flow_view.row(g.get("name"), g, go(g.get("pane"), "열기"), "mean") for g in A.get("groups") or [])
    cs = []
    for c in A.get("checks") or []:
        late = not c.get("result") and str(c.get("due", "")) < today.isoformat()
        cs.append([h(c.get("said", "")), h(str(c.get("due", ""))), r(c.get("result")) or ("<b class='af-warn'>결과 확인 필요</b>" if late else "지켜보는 중")])
    done = [c for c in A.get("checks") or [] if c.get("result")]
    hit = sum(str(c["result"]).startswith("맞음") for c in done)
    return (f"<div class='wk'><div class='wk-mast'><b>총괄 주간</b><span>관리 · 0. 전체흐름 · 기준 {h(str(W.get('as_of')))}</span></div>{warn}<h2>{r(A['title'])}</h2><p class='wk-deck'>{r(A.get('lead'))}</p>"
            + _health()
            + _team(A.get("team") or {})
            + _sec("사설 · 바깥과 안을 겹쳐 보면") + f"<div class='wk-cols'>{js}</div>"
            + _sec("면마다 하나씩, 제가 답해야 할 질문") + f"<ul class='wk-list'>{gs}</ul>"
            + _sec("놓치기 쉬운 것") + "<ul>" + "".join(f"<li>{r(b)}</li>" for b in A.get("blind") or []) + "</ul>"
            + _sec("지난 예상은 맞았나", f"확인 {len(done)}건 중 맞음 {hit}건" if done else "아직 확인된 것이 없습니다")
            + _table(["이렇게 봤습니다", "확인일", "결과"], cs) + "</div>")


def build(sec=None):
    import strategy_room
    base = strategy_room._private()
    if not base:
        return ""
    room = base / "strategy_room"
    seed = _json(room / "v2030" / "seed.json")
    sam = _json(room / "sambridge_v2.json")
    fc = _json(room / "flow_chain.json")
    kpi = _json(room / "core_kpi_2027.json")
    week, items = _items(room)

    # ① 위치: 사업 축별 시장 신호 수 대 주간 업무 수
    axes = []
    for b in seed.get("bet", []):
        bid, name = b[0], b[2].split("(")[0]
        sig = sum(bid in v for v in (seed.get("link_signal_bet") or {}).values())
        act = sum(bid in str(i[6]).split() for i in items)
        verdict = "주력" if sig >= 3 and act >= 3 else "신호만 있음" if sig >= 2 and not act else "진행" if act else "관찰"
        axes.append((name, sig, act, verdict))
    axes.sort(key=lambda a: (-(a[1] + a[2]), a[0]))

    act_kpi = kpi.get("actual") or {}
    val = lambda no: (act_kpi.get(str(no)) or {}).get("value")
    kmap = {k["no"]: k for k in kpi.get("kpis", [])}

    # ③ 성장 가치사슬
    n_bid, n_plan = _public()
    pool = _json(HERE / "static_data" / "instructor_pool_seed.json")
    n_pool = len(pool) if isinstance(pool, list) else len(pool.get("rows") or [])
    n_part = len(fc.get("partners") or [])
    svc = fc.get("service") or {}
    has_svc = any(svc.get(k) is not None for k in ("download_to_training_pct", "revisit_90d_pct"))
    t5 = kmap.get(5, {})
    stage_v = (act_kpi.get("5") or {}).get("value2")
    growth = [
        ("0 교육청 접점", "숫자 없음", False),
        ("1 사업 포착", f"공고 {n_bid} · 계획 {n_plan}", True),
        ("2 컨소 파트너", f"후보 {n_part}곳" if n_part else "입력 필요", bool(n_part)),
        ("3 제안·수주", f"운영 {val(4)}건" if val(4) is not None else "수주 숫자 없음", val(4) is not None),
        ("4 강사 무대", f"강단 투입 {stage_v if stage_v is not None else '–'} / {t5.get('target2', '–')}명", stage_v is not None),
        ("5 교사 네트워크", f"강사 {n_pool:,}명" if n_pool else "데이터 준비 중", bool(n_pool)),
        ("6 서비스·회원", "입력됨" if has_svc else "숫자 없음", has_svc),
    ]

    # ④ 생태계 가치사슬
    sact = sam.get("actual") or {}
    eco = []
    for i, c in enumerate(sam.get("cycle", []), 1):
        v = sact.get(c.get("key"))
        goal = f" / {c['goal']}{c.get('unit', '')}" if c.get("goal") else ""
        eco.append((f"{i} {c.get('t', '')}", f"{'입력 전' if v is None else str(v) + c.get('unit', '')}{goal}", v is not None))

    # ② 결정 후보(규칙)
    decide = []
    blank = [a for a in axes if a[3] == "신호만 있음"]
    if blank:
        decide.append(f"‘{blank[0][0]}’에 작게 착수할까 — 신호 {blank[0][1]}건, 업무 0건")
    gaps = [s[0] for s in growth if not s[2]]
    if gaps:
        decide.append(f"‘{gaps[0][2:]}’ 고리의 숫자를 누가 언제부터 셀까 — 성장 사슬의 빈 고리 {len(gaps)}곳")
    if sam.get("cycle") and t5:
        decide.append("생태계 ‘발굴’ 인원과 KPI ‘발굴’ 인원을 같은 사람으로 셀까 — 다르면 목표가 두 배")

    # ⑤ KPI
    rows = []
    for k in kpi.get("kpis", []):
        v, tg = val(k["no"]), k.get("target")
        pct = max(0, min(100, round(v / tg * 100))) if v is not None and tg and tg > 0 else None
        bar = f"<span class='af-bar'><i style='width:{pct or 0}%'></i></span> {'' if pct is None else str(pct) + '%'}"
        rows.append([h(k["name"]), h(str(k.get("w", ""))), h(f"{tg:,}{k.get('unit', '')}" if tg is not None else "–"),
                     "–" if v is None else h(f"{v:,}"), bar])

    # ⑥ 매출
    rv = kpi.get("revenue_2027") or {}
    rev = "<p>데이터 준비 중</p>"
    if rv:
        rrows = [["교원연수 매출", f"{rv['base_2026_est']:,} → {rv['target']:,}"]]
        rrows += [[h(n), f"{v:+,}"] for n, v in rv.get("change", {}).items()]
        rrows.append(["영업이익", f"{rv['op_2026_est']:,} → {rv['op_target']:,}"])
        rev = _table(["구분", f"2026 예상 → 2027 ({rv.get('unit', '')})"], rrows)
        diff, step = sum(rv.get("change", {}).values()), rv["target"] - rv["base_2026_est"]
        now = val(1)
        rev += f"<p>2027 누적 실적: <b>{'파일 대기' if now is None else format(now, ',')}</b></p>"
        if diff != step:
            rev += f"<p class='af-warn'>확인: 증감 내역 합 {diff:+,} ≠ 증가액 {step:+,}</p>"

    # ⑦ 앞으로 ⑧ 위험·일정
    ahead = "<ul>" + "".join(f"<li><b>{h(m[0])}</b> {h(m[1])}</li>" for m in seed.get("milestone", [])[:6]) + "</ul>"
    today, until = date.today().isoformat(), (date.today() + timedelta(days=45)).isoformat()
    risk = [f"<li>{h(i[3])}</li>" for i in items if i[2] == "위험"]
    due = sorted((i[5], i[3]) for i in items if i[5] and today <= i[5] <= until)[:6]
    risk += [f"<li>{h(d[5:].replace('-', '/'))} {h(t)}</li>" for d, t in due]

    css = ("<style>.af{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,420px),1fr));gap:10px;margin:8px 0 18px}"
           ".af-box{border:1px solid var(--line,#8884);border-radius:12px;padding:10px 12px;min-width:0}.af-box h4{margin:0 0 6px}"
           ".af-wide{grid-column:1/-1}.af-t{overflow-x:auto}.af-t table{width:100%;font-size:13px}"
           ".af-t td,.af-t th{padding:4px 6px;text-align:left;border-bottom:1px solid #8883}"
           ".af-chain{display:flex;flex-wrap:wrap;gap:6px;list-style:none;margin:0;padding:0}"
           ".af-chain li{flex:1 1 120px;border:1px solid #14b8a6;border-radius:10px;padding:6px 8px;font-size:13px}"
           ".af-chain li span{display:block;color:var(--muted)}.af-chain li.gap{border:1px dashed #d97706}"
           ".af-go{margin:6px 6px 0 0;min-height:32px;padding:2px 10px;border-radius:99px;border:1px solid #8886;background:none;color:inherit;cursor:pointer;font-size:12px}"
           ".af-bar{display:inline-block;width:70px;height:8px;border-radius:4px;background:#8883;vertical-align:middle;overflow:hidden}"
           ".af-bar i{display:block;height:100%;background:#14b8a6}.af-warn{color:#d97706}.af-d{margin:18px 0}.af-d summary{cursor:pointer;min-height:40px;display:flex;align-items:center;font-weight:700}"
           ".wk .af-say{margin:0;padding-left:1.4em;font-size:18px;line-height:1.7}.wk .af-say li{margin-bottom:6px}.wk .af-qs{list-style:none;margin:0;padding:0}.wk .af-qs li{padding:8px 0;border-bottom:1px dotted var(--hair)}.wk .af-qs li[hidden]{display:none}"
           ".wk .af-q{display:block;font-size:16.5px;line-height:1.65;font-weight:700}.wk .af-ck{display:flex;gap:2px}.wk .af-qs li.ok{opacity:.5}.wk .af-qs li.ok .af-q{text-decoration:line-through}.wk .af-2{grid-template-columns:repeat(auto-fit,minmax(min(100%,380px),1fr))}"
           ".wk .af-t table{width:100%;border-collapse:collapse;font-size:13.5px}.wk .af-t th,.wk .af-t td{border-bottom:1px solid var(--hair);padding:6px 8px;text-align:left;color:inherit;background:transparent}.wk-lead p{font-size:15.5px}</style>")
    bridge = ("<p>↕ 두 사슬이 만나는 곳: <b>생태계 대학·강단 → 성장 4 강사 무대</b> · "
              "<b>생태계 샘포트 → 성장 6 서비스·회원</b> · <b>생태계 발굴 ↔ KPI 발굴·성장</b></p>")

    def wide(x):
        return x.replace("class='af-box'", "class='af-box af-wide'", 1)

    return (flow_view.NP_CSS + css + _weekly()
            + f"<details class='af-d'><summary>가치사슬·KPI·매출 숫자표 보기</summary><p class='adm-muted'>업무 기준 {h(week or '–')} · KPI 기준 {h(str(kpi.get('as_of', '–')))} · 점선은 숫자가 없는 고리</p><div class='af'>"
            + _box("① 지금 위치 — 시장 신호 대 우리 업무", _table(["사업 축", "신호", "업무", "판단"], [[h(a[0]), a[1], a[2], h(a[3])] for a in axes]),
                   [("strat", "27 전략실"), ("edu", "교육청 인사이트")])
            + _box("② 결정 후보", "<ol>" + "".join(f"<li>{h(d)}</li>" for d in decide) + "</ol>" if decide else "<p>데이터 준비 중</p>",
                   [("decide", "결정 보드"), ("notes", "기록장")])
            + wide(_box("③ 연수원 성장 가치사슬", _chain(growth), [("flow", "연결고리 한 장"), ("partners", "컨소 파트너")]))
            + wide(_box("④ 생태계 가치사슬 — 신입 교사 발굴·육성(순환)", (_chain(eco) if eco else "<p>데이터 준비 중</p>") + bridge,
                        [("sbv2", "샘브릿지 ver2"), ("ipool", "강사 지도")]))
            + _box("⑤ 2027 조직 KPI 진척", _table(["KPI", "비중", "목표", "실적", "진척"], rows), [("kpi", "KPI 진척판"), ("passport", "월간 패스포트")])
            + _box("⑥ 매출", rev, [("plan", "2027 계획·예산")])
            + _box("⑦ 앞으로", ahead, [("strat", "27 전략실")])
            + _box("⑧ 위험·45일 안 일정", "<ul>" + "".join(risk) + "</ul>" if risk else "<p>데이터 준비 중</p>", [("actions", "할 일·일정")])
            + "</div></details>")
