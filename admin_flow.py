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
    """일반 화면 '0. 전체흐름'과 같은 조건으로 센다(두 화면 숫자가 어긋나지 않게)."""
    today = date.today().isoformat()
    bids = sum(str(b.get("c") or "") >= today and bool(re.search("교원|교사|교직|연수원", b.get("t", "")))
               and "현장체험" not in b.get("t", "") for b in flow_view._lines("training_bids.jsonl"))
    plans = sum(bool(re.search("(교원|교사|교직원).*연수|직무연수", p.get("t", ""))) for p in flow_view._lines("order_plans.jsonl"))
    return bids, plans


def _team(T):
    """이번 주 우리 팀: 1셀·2셀 활동 → 내가 점검·안내할 것 → CG·Core 소식(비공개 weekly_flow.json admin.team)."""
    if not T.get("cells"):
        return ""
    r = flow_view.rich
    cells = "".join(f"<article><b class='af-k'>{h(c.get('name', ''))}</b><h4>{r(c.get('head'))}</h4><ul class='af-b'>" + "".join(f"<li>{r(x)}</li>" for x in c.get("did") or [])
                    + f"</ul><p><b class='af-k'>읽는 법</b> {r(c.get('read'))}</p></article>" for c in T["cells"])
    me = "".join(f"<li data-ck='{re.sub('[^a-z0-9-]', '', str(m.get('id') or ''))}'><b class='{'af-warn' if m.get('k') == '점검' else 'af-k'}'>{h(m.get('k', ''))} · {h(m.get('to', ''))}</b><span>{r(m.get('t'))}</span><span>{h(m.get('due', ''))}</span>"
                 "<span class='af-ck'><button type='button' data-s='done' aria-pressed='false' disabled>완료</button><button type='button' data-s='carry' aria-pressed='false' disabled>이어짐</button></span></li>" for m in T.get("me") or [])
    cg = "".join(f"<li><b>{h(g.get('who', ''))}</b><span>{r(g.get('new'))}</span><span>{r(g.get('us'))}</span></li>" for g in T.get("cg") or [])
    return (f"<h4 class='af-s'>이번 주 1셀·2셀 <small>{h(T.get('src', ''))}</small></h4><div class='af-j af-2'>{cells}</div>"
            f"<h4 class='af-s'>내가 점검하고 안내할 것 <small id='afCkSt' role='status'></small></h4><ul class='af-g af-me' id='afCk'>{me}</ul>"
            "<button type='button' class='af-go' id='afCkMore' hidden></button>"
            f"<h4 class='af-s'>CG·Core 소식 <small>오른쪽은 우리와 이어지는 점</small></h4><ul class='af-g af-cg'>{cg}</ul>")


def _weekly():
    """이번 주 판단(비공개 weekly_flow.json 의 admin). 매주 월요일 Claude 가 새로 쓴다."""
    W = flow_view.load()
    A = W.get("admin") or {}
    if not A.get("title"):
        return "<p>이번 주 판단: 데이터 준비 중</p>"
    r, today = flow_view.rich, flow_view.kst_today()

    def go(k, t):
        return f"<button type='button' class='af-go' onclick=\"admPane('{re.sub('[^a-z0-9]', '', str(k))}')\">{h(str(t))} →</button>"

    warn = "<p class='af-warn'><b>지난주 판단입니다 · 갱신 필요</b></p>" if flow_view.stale(W.get("as_of"), today) else ""
    js = "".join(f"<article><h4>{r(j.get('h'))}</h4>{flow_view.chain(j.get('chain'))}"
                 + "".join(f"<p><b class='af-k'>{t}</b> {r(j.get(k))}</p>" for k, t in (("out", "밖"), ("in", "안"), ("so", "그래서"), ("but", "반대로 보면")) if j.get(k))
                 + "".join(go(k, t) for k, t in j.get("links") or []) + "</article>" for j in A.get("judgments") or [])
    gs = "".join(f"<li><b>{h(g.get('name', ''))}</b><span>{r(g.get('new'))}</span><span>{r(g.get('mean'))}</span>{go(g.get('pane'), '열기')}</li>" for g in A.get("groups") or [])
    cs = []
    for c in A.get("checks") or []:
        late = not c.get("result") and str(c.get("due", "")) < today.isoformat()
        cs.append([h(c.get("said", "")), h(str(c.get("due", ""))), r(c.get("result")) or ("<b class='af-warn'>결과 확인 필요</b>" if late else "지켜보는 중")])
    done = [c for c in A.get("checks") or [] if c.get("result")]
    hit = sum(str(c["result"]).startswith("맞음") for c in done)
    return (f"<p class='af-k'>이번 주 판단 · 기준 {h(str(W.get('as_of')))}</p>{warn}<h3 class='af-h'>{r(A['title'])}</h3><p>{r(A.get('lead'))}</p>"
            + _team(A.get("team") or {}) +
            f"<h4 class='af-s'>밖과 안을 겹쳐 본 판단</h4><div class='af-j'>{js}</div>"
            f"<h4 class='af-s'>관리 묶음마다 이것만 보세요</h4><ul class='af-g'>{gs}</ul>"
            "<h4 class='af-s'>놓치기 쉬운 것</h4><ul class='af-b'>" + "".join(f"<li>{r(b)}</li>" for b in A.get("blind") or []) + "</ul>"
            f"<h4 class='af-s'>우리 예측은 맞았나 <small>{f'확인 {len(done)}건 중 맞음 {hit}건' if done else '아직 확인된 예측 없음'}</small></h4>"
            + _table(["이렇게 봤습니다", "확인일", "결과"], cs))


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
           ".af-bar i{display:block;height:100%;background:#14b8a6}.af-warn{color:#d97706}"
           ".af-k{color:#6d5bd0;font-weight:700}.af-h{font-size:clamp(20px,2.4vw,27px);line-height:1.4;margin:2px 0 6px;word-break:keep-all}.af-s{margin:20px 0 8px;padding-top:10px;border-top:2px solid currentColor;font-size:16px}.af-s small{font-weight:400;font-size:12px;opacity:.75}"
           ".af-j{display:grid;gap:16px 26px;grid-template-columns:repeat(auto-fit,minmax(min(100%,290px),1fr));word-break:keep-all}.af-j h4{font-size:17px;line-height:1.42;margin:0 0 6px}.af-j p{margin:0 0 7px}"
           ".af .f0-ch,.af-j .f0-ch{display:flex;flex-wrap:wrap;gap:4px;font-size:12px}.af-j .f0-ch span{background:#6d5bd022;border-radius:6px;padding:2px 8px;font-weight:600}.af-j .f0-ch i{font-style:normal;opacity:.6}"
           ".af-g{list-style:none;margin:0;padding:0}.af-g li{display:grid;grid-template-columns:110px 1fr 1.2fr auto;gap:4px 14px;align-items:center;padding:7px 0;border-bottom:1px solid #8883;font-size:14px;word-break:keep-all}.af-b{margin:0;padding-left:18px}"
           ".af-2 .af-b{margin:0 0 7px}.af-me li{grid-template-columns:110px 1fr 110px 220px}.af-me li[hidden]{display:none}.af-me li.ok{opacity:.6}.af-me li.ok span:nth-child(2){text-decoration:line-through}.af-ck{display:flex;gap:6px;justify-content:flex-end}.af-ck button{font:inherit;font-size:13px;min-height:36px;padding:4px 12px;border-radius:18px;border:1px solid #8886;background:transparent;color:inherit;cursor:pointer}.af-ck button[aria-pressed=true]{background:#5b4bb5;border-color:#5b4bb5;color:#fff}.af-ck button:disabled{opacity:.5;cursor:default}.af-cg li{grid-template-columns:130px 1fr 1.2fr}.af-d{margin:18px 0}.af-d summary{cursor:pointer;min-height:40px;display:flex;align-items:center;font-weight:700}@media(max-width:760px){.af-ck{justify-content:flex-start}.af-g li,.af-me li,.af-cg li{grid-template-columns:1fr auto}.af-g li span{grid-column:1/-1}.af-g li .af-go{grid-row:1;grid-column:2}}</style>")
    bridge = ("<p>↕ 두 사슬이 만나는 곳: <b>생태계 대학·강단 → 성장 4 강사 무대</b> · "
              "<b>생태계 샘포트 → 성장 6 서비스·회원</b> · <b>생태계 발굴 ↔ KPI 발굴·성장</b></p>")

    def wide(x):
        return x.replace("class='af-box'", "class='af-box af-wide'", 1)

    return (css + "<h3>0. 전체흐름</h3>" + _weekly()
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
