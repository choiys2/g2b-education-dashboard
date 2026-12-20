#!/usr/bin/env python3
"""📘 월간 경영 패스포트 (사용자 지시 2026-12-20, 시안 7) — 관리 › 경영 판단 › KPI 칸 안 탭.

매달 한 호를 '여권'처럼 넘겨 본다: 표지 + 6장
  №01 이번 달 한 줄 · №02 KPI 진척 · №03 선순환 7고리 · №04 판세·경쟁 · №05 결정·약속 · №06 다음 달 약속
규칙 기반(0 AI 호출·외부 요청 없음). 내부 자료(KPI 목표·실적, 연결고리 입력, 기록장)는 관리 탭(암호화) 안에서만 쓴다.
 - KPI·연결고리·경쟁사: 배포 때 이 모듈이 계산해 페이지 조각(HTML)으로 만든다(관리 비밀번호로 암호화되는 관리 탭 안).
 - 결정·약속: 기록장(D1, 암호문)을 이 브라우저에서 관리 비밀번호로 풀어 채운다(window.mpFill, notesInit 이 호출).
화면 동작(넘김·탭·월 전환)은 dashboard_template.html 의 window.mpInit.
"""
import html
import json
import re
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
H = HERE / "history"
E = lambda s: html.escape(str(s if s is not None else ""))  # noqa: E731

CH = [  # (번호, 이름, 장 색, 글자색)
    ("01", "이번 달 한 줄", "#f6c945", "#14151a"),
    ("02", "KPI 진척", "#4c63f2", "#ffffff"),
    ("03", "선순환 7고리", "#ff7a7a", "#14151a"),
    ("04", "판세·경쟁", "#3fcf9b", "#0d1f18"),
    ("05", "결정·약속", "#6d4ce0", "#ffffff"),
    ("06", "다음 달 약속", "#ffd96a", "#2a1d00"),
]


def _mrz(txt):
    s = "P<VSI<<" + re.sub(r"[^A-Z0-9]+", "<", txt.upper())
    return (s + "<" * 44)[:44]


def _jl(name):
    out = []
    try:
        for ln in (H / name).read_text(encoding="utf-8").splitlines():
            try:
                out.append(json.loads(ln))
            except ValueError:
                pass
    except OSError:
        pass
    return out


def _safe(fn, default):
    try:
        return fn()
    except Exception as ex:  # noqa: BLE001 — 한 장의 오류가 칸 전체를 막지 않게
        print(f"[경고] monthly_passport {getattr(fn, '__name__', 'fn')}: {type(ex).__name__}: {str(ex)[:100]}")
        return default


# ── 달 목록·공개 통계(daily_stats) ─────────────────────────────
def _stats():
    return sorted((r for r in _jl("daily_stats.jsonl") if r.get("date")), key=lambda r: r["date"])


def _months(today):
    ms = sorted({r["date"][:7] for r in _stats()} | {today.isoformat()[:7]})
    return ms[-3:]


def _prev(mk):
    y, m = int(mk[:4]), int(mk[5:])
    return f"{y - 1}-12" if m == 1 else f"{y}-{m - 1:02d}"


def _next(mk):
    y, m = int(mk[:4]), int(mk[5:])
    return (f"{y + 1}-01", 1) if m == 12 else (f"{y}-{m + 1:02d}", m + 1)


def _delta(mk):
    """그 달 마지막 기록 - 지난달 마지막 기록(없으면 그 달 첫 기록)."""
    rows = _stats()
    mine = [r for r in rows if r["date"][:7] == mk]
    if not mine:
        return None
    pv = [r for r in rows if r["date"][:7] == _prev(mk)]
    base = pv[-1] if pv else mine[0]
    last = mine[-1]
    out = {}
    for k in ("g2b_total_detail", "ai_rows_count", "own_pipeline_total", "g2b_notice_latest_month"):
        a, b = last.get(k), base.get(k)
        if isinstance(a, (int, float)) and isinstance(b, (int, float)):
            out[k] = (a, a - b)
    out["_ref"] = base["date"]
    out["_last"] = last["date"]
    return out


def _events(mk):
    rows = [r for r in _jl("competitor_events.jsonl") if str(r.get("first_seen") or r.get("d") or "").startswith(mk)]
    by = {}
    for r in rows:
        by[r.get("company") or "기타"] = by.get(r.get("company") or "기타", 0) + 1
    return rows, sorted(by.items(), key=lambda kv: -kv[1])


# ── 내부 자료(비공개 저장소) ─────────────────────────────────
def _kpi(today):
    import core_kpi as ck
    D = ck._pj("strategy_room/core_kpi_2027.json")
    if not D:
        return None
    qn = ck._quarter(today)
    act = D.get("actual") or {}
    pts = {"S": 110, "A": 100, "B": 90, "C": 80, "D": 70}
    rows, wsum, wscore, rsum = [], 0, 0.0, 0.0
    for k in D["kpis"]:
        a = act.get(str(k["no"])) or {}
        v, tgt = a.get("value"), k["target"]
        exp = (k.get("q") or [None] * 4)[qn - 1] if qn and k.get("q") else None
        pct, g = None, None
        if v is not None and tgt:
            base = exp or tgt
            pct = max(0, min(130, v / base * 100)) if k["mode"] != "loss" else (100 if v >= tgt else 60)
            if k["mode"] == "table":
                g = ck._grade_table(v, k["grade"]) if qn == 4 else ck._grade_rate(pct)
            elif k["mode"] == "loss":
                g = "A" if v >= tgt else "C"
            else:
                g = ck._grade_rate(pct)
            wsum += k["w"]
            wscore += pts[g] * k["w"]
            rsum += min(pct, 120) * k["w"]
        rows.append((k["name"], pct, g))
    if not wsum:
        return dict(rows=rows, score=None, grade=None, rate=None, n_ok=0, n=len(rows), qn=qn)
    sc = wscore / wsum
    grade = "S" if sc >= 105 else "A" if sc >= 95 else "B" if sc >= 85 else "C" if sc >= 75 else "D"
    return dict(rows=rows, score=sc, grade=grade, rate=rsum / wsum, n_ok=sum(1 for _n, p, _g in rows if p is not None and p >= 85), n=len(rows), qn=qn)


# ── 쪽 조립 ─────────────────────────────────────────────────
def _pg(n, left, right):
    c = CH[n]
    return {"t": f"№ {c[0]}", "n": c[1], "c": c[2], "i": c[3], "L": left, "R": right}


def _pill(n, en):
    return f"<span class='pill'>№ {CH[n][0]} · {en}</span>"


def _foot(txt):
    return f"<div class='foot'>{E(_mrz(txt))}</div>"


def _ask(sym, html_):
    return f"<div class='ask'><span>{E(sym)}</span><div>{html_}</div></div>"


def _nopage(n, en, mk):
    L = f"{_pill(n, en)}<div class='big'>–</div><p class='bigs'>이 달의 보관본 없음</p><p class='sub'>이 장은 ‘지금’ 상태를 보여 주는 장이라 지난 호에는 없습니다. 다음 호부터 매월 말에 보관합니다.</p>{_foot('NO<ARCHIVE<' + mk)}"
    R = "<h3>보관본 없음</h3><div class='rs'>NOT ARCHIVED</div><div class='ask'><span>i</span><div>지난 달의 KPI·고리 상태는 그 달에 저장해 두지 않았습니다. 이번 달 호를 기준으로 봐 주세요.</div></div>"
    return L, R


def build(sec=None):
    sec = sec or (lambda t, d, b: f"<section class='panel'><p class='panel-title'>{t}</p><p class='panel-desc'>{d}</p>{b}</section>")
    today = date.today()
    cur = today.isoformat()[:7]
    months = _months(today)
    nodes = _safe(lambda: __import__("flow_chain").nodes(), [])
    kpi = _safe(lambda: _kpi(today), None)
    rival = _safe(lambda: __import__("insight_plus").rival_pred(today), [])
    qs = _safe(lambda: __import__("insight_plus")._questions(), [])
    weak = (next((x for x in nodes if x["st"] == "bad"), None) or next((x for x in nodes if x["st"] == "warn"), None)) if nodes else None
    okn = sum(1 for x in nodes if x["st"] == "ok")

    data = {"cur": cur, "months": [], "pages": {}}
    for mk in months:
        live = mk == cur
        y, m = int(mk[:4]), int(mk[5:])
        nk, nm = _next(mk)
        dl = _delta(mk)
        evs, bycomp = _events(mk)
        pages = []

        # №01 이번 달 한 줄
        lines = []
        if live and nodes:
            lines.append(f"<b>{E(nodes[0]['t'])}</b> — {E(nodes[0]['k'])}")
            if weak:
                lines.append(f"가장 약한 고리는 <b>‘{E(weak['t'])}’</b> — {E(weak['do'])}")
        if dl:
            parts = []
            for k, lab in (("g2b_notice_latest_month", "이번 달 공고"), ("ai_rows_count", "AI·디지털 사업"), ("g2b_total_detail", "추적 공고")):
                if k in dl:
                    parts.append(f"{lab} {dl[k][0]:,}건({'▲' if dl[k][1] > 0 else '▼' if dl[k][1] < 0 else '＝'}{abs(dl[k][1]):,})")
            if parts:
                lines.append("시장: " + " · ".join(parts[:3]) + f" <span style='opacity:.6'>({E(dl['_ref'][5:])}→{E(dl['_last'][5:])})</span>")
        if not lines:
            lines.append("데이터 준비 중")
        if live and kpi and kpi["rate"] is not None:
            big, bigs, sub = f"{kpi['rate']:.0f}", "이번 달 목표 달성률 %", f"핵심 KPI {kpi['n']}개 중 {kpi['n_ok']}개 목표 부근 이상(입력된 것 기준)"
            seal = f"<div class='seal'><span>이달의<b>{E(kpi['grade'])}</b>예상 등급</span></div>"
        elif live and nodes:
            big, bigs, sub = str(okn), "양호한 고리 (7고리 중)", "KPI 실적이 입력되기 전에는 선순환 고리 상태로 한 달을 요약합니다."
            seal = ""
        else:
            big, bigs, sub, seal = "–", "지난 호", "공개 통계로 본 그 달의 변화입니다.", ""
        L = f"{_pill(0, 'THIS MONTH')}<div class='big'>{E(big)}</div><p class='bigs'>{E(bigs)}</p><p class='sub'>{E(sub)}</p>{_foot(f'MGMT<{y}<{m:02d}')}"
        R = "<h3>이번 달 3줄 요약</h3><div class='rs'>MONTHLY BRIEF · " + f"{m:02d}</div>" + "".join(_ask(str(i + 1), x) for i, x in enumerate(lines[:3])) + seal
        pages.append(_pg(0, L, R))

        # №02 KPI
        if live and kpi:
            g = kpi["grade"]
            qtxt = "2027 시작 전 — 1분기(3월) 누적 목표부터 판정" if kpi["qn"] == 0 else f"2027 {kpi['qn']}분기 진행 중"
            L = f"{_pill(1, 'CORE KPI')}<div class='big'>{E(g or '–')}</div><p class='bigs'>예상 등급 (D~S)</p><p class='sub'>{E(qtxt)}</p>{_foot('GRADE<' + (g or 'NA'))}"
            bars = ""
            for nm, pct, gg in kpi["rows"]:
                if pct is None:
                    bars += f"<div class='bar'><span>{E(nm)}</span><i></i><span>대기</span></div>"
                else:
                    col = "#b3261e" if pct < 50 else "#d99a0b" if pct < 85 else "#0d7a4a"
                    bars += f"<div class='bar'><span>{E(nm)}</span><i><b style='width:{min(100, pct):.0f}%;--c2:{col}'></b></i><span>{pct:.0f}%</span></div>"
            R = f"<h3>핵심 KPI {kpi['n']}개</h3><div class='rs'>PROGRESS</div>{bars}" + (f"<div class='seal' style='background:radial-gradient(circle at 32% 26%,#eef,#8aa0ff 60%,#3d55d8);box-shadow:0 6px 10px -4px #0007,0 0 0 4px #b9c5ff;color:#fff'><span>목표 부근<b>{kpi['n_ok']}/{kpi['n']}</b>달성</span></div>" if kpi["rate"] is not None else "")
            pages.append(_pg(1, L, R))
        elif live:
            L = f"{_pill(1, 'CORE KPI')}<div class='big'>–</div><p class='bigs'>데이터 준비 중</p>{_foot('KPI<NA')}"
            pages.append(_pg(1, L, "<h3>핵심 KPI</h3><div class='rs'>PROGRESS</div><div class='ask'><span>i</span><div>데이터 준비 중</div></div>"))
        else:
            pages.append(_pg(1, *_nopage(1, "CORE KPI", mk)))

        # №03 7고리
        if live and nodes:
            wn = weak["n"] if weak else "–"
            L = f"{_pill(2, 'FLYWHEEL')}<div class='big'>{E(wn)}</div><p class='bigs'>가장 약한 고리<br>‘{E(weak['t']) if weak else '없음'}’</p><p class='sub'>" + " → ".join((f"<b>{E(x['n'])} {E(x['t'])}</b>" if weak and x is weak else f"{E(x['n'])} {E(x['t'])}") for x in nodes) + f"</p>{_foot('WEAKEST<LINK<' + wn)}"
            st_cls = {"bad": "weak", "warn": "mid", "ok": "", "none": "mid"}
            chain = "".join(f"<div class='lk {st_cls.get(x['st'], '')}'>{E(x['n'])} {E(x['t'])}<b>{E(str(x['k'])[:26])}</b></div>" for x in nodes)
            R = f"<h3>고리별 상태</h3><div class='rs'>7 LINKS · {m:02d}</div><div class='chain'>{chain}</div>" + (f"<p class='sub' style='color:#4b4a42;margin-top:14px'><b>다음 행동</b> · {E(weak['do'])}</p>" if weak else "")
            pages.append(_pg(2, L, R))
        elif live:
            pages.append(_pg(2, f"{_pill(2, 'FLYWHEEL')}<div class='big'>–</div><p class='bigs'>데이터 준비 중</p>", "<h3>고리별 상태</h3><div class='ask'><span>i</span><div>데이터 준비 중</div></div>"))
        else:
            pages.append(_pg(2, *_nopage(2, "FLYWHEEL", mk)))

        # №04 판세·경쟁
        sub = " · ".join(f"{c} {n}건" for c, n in bycomp[:3]) or "이 달 기록된 변화 없음"
        L = f"{_pill(3, 'MARKET')}<div class='big'>{len(evs)}</div><p class='bigs'>경쟁사 변화 건수</p><p class='sub'>{E(sub)}</p>{_foot(f'RIVAL<MOVES<{len(evs)}')}"
        asks = ""
        if live and rival:
            nr = sum(len(g.get("items", [])) for g in rival)
            top = rival[0]
            asks += _ask("A", f"작년 이맘때 경쟁사 계약 → <b>90일 안 재발주 후보 {nr}곳</b> (참여 가능한 입찰만 모수) · 1위 {E(top['comp'])}")
        for i, r in enumerate(evs[:2]):
            asks += _ask("BC"[i], f"<b>{E(r.get('company') or '')}</b> — {E((r.get('title') or '')[:46])}")
        if live and nodes:
            asks += _ask("D", f"교육청 접점: {E(nodes[0]['k'])} — 2027 업무계획 공개 시기에 맞춘 제안 주제 매칭")
        if not asks:
            asks = "<div class='ask'><span>i</span><div>데이터 준비 중</div></div>"
        R = f"<h3>다음 수 읽기</h3><div class='rs'>RIVAL NEXT MOVE</div>{asks}<span class='stamp g'>참여 가능만</span><span class='stamp y'>해석 주의</span>"
        pages.append(_pg(3, L, R))

        # №05 결정·약속(기록장은 브라우저에서 채움)
        qh = "".join(_ask("?", E(q[1])) for q in qs[:2]) if qs else "<div class='ask'><span>?</span><div>데이터 준비 중</div></div>"
        L = f"{_pill(4, 'DECISIONS')}<div class='big' data-mp-n>–</div><p class='bigs'>이달에 내린 결정</p><p class='sub' data-mp-sub>기록장(암호문)을 이 브라우저에서 풀어 가져옵니다.</p>{_foot(f'DECIDED<{y}<{m:02d}')}"
        R = f"<h3>도장 찍은 결정</h3><div class='rs'>DECISION LOG</div><div data-mp-dec><p class='mp-s'>기록장을 불러오는 중…</p></div><h3 style='margin-top:16px;font-size:20px'>다음 판단 질문</h3>{qh}"
        pages.append(_pg(4, L, R))

        # №06 다음 달 약속
        fb = ""
        if live and nodes:
            for x in [x for x in nodes if x["st"] in ("bad", "warn")][:3]:
                fb += _ask(x["n"], f"{E(x['do'])} <span class='mp-s'>· 고리 {E(x['t'])}</span>")
        if not fb:
            fb = "<div class='ask'><span>i</span><div>데이터 준비 중</div></div>"
        L = f"{_pill(5, 'NEXT')}<div class='big' style='font-size:clamp(70px,9vw,110px);letter-spacing:-3px;line-height:.95'>SHIP<br>IN {nm}월?</div><p class='sub'>다음 달 반드시 끝낼 3가지에 도장을 찍습니다.</p>{_foot(f'NEXT<{nk}<COMMIT')}"
        R = f"<h3>{nm}월 약속 3가지</h3><div class='rs'>COMMITMENTS</div><div data-mp-pend data-mp-fb='1'>{fb}</div><div class='seal'><span>{y}<b>{m}월</b>완료 도장</span></div>"
        pages.append(_pg(5, L, R))

        data["months"].append({"k": mk, "label": f"{y}.{m:02d}", "cur": live, "next": nk})
        data["pages"][mk] = pages

    blob = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    body = (CSS + "<div class='mpp' data-mp tabindex='0' role='region' aria-label='월간 경영 패스포트 — 좌우 방향키로 장을 넘깁니다'>"
            "<div class='mp-top'><b>📘 월간 경영 패스포트</b><div class='mp-mon' role='group' aria-label='호 선택'></div></div>"
            "<div class='mp-tabs' role='group' aria-label='장 이동'></div>"
            "<div class='mp-scene'><button type='button' class='mp-arw p' aria-label='이전'>‹</button><button type='button' class='mp-arw n' aria-label='다음'>›</button><div class='mp-book'></div></div>"
            "<div class='mp-tip'>← → 방향키·스와이프·탭으로 넘깁니다 · 결정·약속은 기록장(관리 비밀번호)에서 이 브라우저가 읽어 옵니다</div>"
            f"<script type='application/json' class='mp-data'>{blob}</script></div>")
    return sec("📘 월간 경영 패스포트", "매월 한 호를 여권처럼 넘겨 봅니다. KPI·선순환 고리·경쟁 동향은 지금 상태에서, 결정·약속은 기록장에서 가져옵니다(외부 AI 미사용).", body)


CSS = """<style>
.mpp{--gold:#ffd96a;position:relative;border-radius:26px;overflow:hidden;padding:14px 12px 16px;isolation:isolate;color:#e8ecfa;outline:none;font-family:"Malgun Gothic","Apple SD Gothic Neo",system-ui,sans-serif;
 background:radial-gradient(ellipse 60% 50% at 50% 40%,#ffffff1c,#0000 70%),repeating-linear-gradient(0deg,#e6c36a1f 0 1px,#0000 1px 44px),repeating-linear-gradient(90deg,#e6c36a1f 0 1px,#0000 1px 44px),linear-gradient(160deg,#16244d,#0b1230);box-shadow:inset 0 2px 0 #ffffff22,0 16px 30px -16px #000}
.mpp *,.mpp *:before,.mpp *:after{box-sizing:border-box}
.mpp:focus-visible{box-shadow:0 0 0 3px #ffd96a}
.mp-top{display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;font-size:12.5px;padding:0 6px}.mp-top b{font-size:14px}
.mp-mon{display:flex;gap:6px;overflow-x:auto;scrollbar-width:none;max-width:100%;min-width:0}
.mp-mon button{border:0;border-radius:99px;padding:7px 12px;min-height:36px;font:inherit;font-size:12px;font-weight:800;background:#ffffff1c;color:#dbe3ff;cursor:pointer;white-space:nowrap}
.mp-mon button.on{background:var(--gold);color:#2a1d00}
.mp-tabs{display:flex;gap:7px;justify-content:safe center;margin:10px 0 -2px;position:relative;z-index:3;overflow-x:auto;scrollbar-width:none;align-items:flex-end;min-height:60px}
.mp-tab{flex:none;width:96px;min-height:48px;padding:8px 6px 6px;border:0;border-radius:10px 10px 0 0;background:#f3eedf;border-top:6px solid var(--c);font:inherit;font-size:12px;font-weight:800;color:#1b1d26;cursor:pointer;transform:translateY(8px);transition:transform .25s}
.mp-tab small{display:block;font-size:11.5px}.mp-tab.on{background:var(--c);color:var(--i);min-height:56px;transform:none}
.mpp button:focus-visible{outline:3px solid #fff;outline-offset:-3px}
.mp-scene{perspective:2400px;padding:8px 54px 4px;position:relative;z-index:2}
.mp-book{position:relative;display:grid;grid-template-columns:1fr 1fr;min-height:470px;border-radius:24px;padding:7px;background:linear-gradient(160deg,#3a54a6,#142a73 58%,#0b1a52);box-shadow:0 30px 36px -18px #000,inset 0 2px 0 #ffffff44;transition:transform .5s,opacity .35s;transform-style:preserve-3d}
.mp-book.sw{opacity:0;transform:rotateY(-7deg) translateX(-16px)}
.mpp .pg{position:relative;padding:22px 26px 20px;display:flex;flex-direction:column;overflow:hidden;min-width:0}
.mpp .pg.l{background:var(--c);color:var(--i);border-radius:18px 3px 3px 18px}
.mpp .pg.r h3,.mpp .pg.r .ask,.mpp .pg.r p{color:#1b1d26}.mpp .pg.r{background:radial-gradient(ellipse at 80% 20%,#fffdf6,#0000 65%),#f1eee2;color:#1b1d26;border-radius:3px 18px 18px 3px;overflow:auto}
.mpp .pg:after{content:"";position:absolute;top:0;bottom:0;width:34px;pointer-events:none}.mpp .pg.l:after{right:0;background:linear-gradient(270deg,#0003,#0000)}.mpp .pg.r:after{left:0;background:linear-gradient(90deg,#0003,#0000)}
.mp-stitch{position:absolute;left:calc(50% - 2px);top:16px;bottom:16px;width:4px;background:repeating-linear-gradient(180deg,#f1eee2 0 12px,#0000 12px 24px);z-index:3}
.mpp .pill{align-self:flex-start;font-family:Consolas,"Courier New",monospace;font-size:10.5px;font-weight:900;letter-spacing:1.4px;border-radius:99px;padding:3px 11px;background:var(--i);color:var(--c)}
.mpp .big{color:inherit;font-family:Impact,"Arial Narrow","Malgun Gothic",sans-serif;font-size:clamp(110px,15vw,170px);line-height:.88;font-weight:900;letter-spacing:-5px;margin:12px 0 0 -4px;transform:scaleX(.84);transform-origin:left}
.mpp .bigs{color:inherit;font-size:20px;line-height:1.4;font-weight:800;margin:6px 0 0;word-break:keep-all}
.mpp .sub{color:inherit;font-size:13px;opacity:.88;margin-top:6px;line-height:1.5}
.mpp .foot{margin-top:auto;padding-top:14px;font-family:Consolas,"Courier New",monospace;font-size:10px;letter-spacing:.8px;opacity:.65;word-break:break-all}
.mpp h3{margin:0;font-size:25px;font-weight:900;line-height:1.2;word-break:keep-all;color:inherit}
.mpp .rs{font-family:Consolas,"Courier New",monospace;font-size:10.5px;letter-spacing:1.6px;color:#6d6a5c;margin:3px 0 12px}
.mpp .bar{display:grid;grid-template-columns:110px 1fr 44px;gap:8px;align-items:center;font-size:12.5px;font-weight:800;margin:7px 0}
.mpp .bar i{display:block;height:12px;border-radius:7px;background:#14151a1f;overflow:hidden}.mpp .bar i b{display:block;height:100%;border-radius:7px;background:var(--c2)}.mpp .bar span:last-child{text-align:right}
.mpp .chain{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;margin-top:4px}
.mpp .lk{--s:#dff7e6;padding:10px 8px;text-align:center;font-size:11.5px;font-weight:800;border-radius:12px;background:var(--s);border:1px dashed #14151a44;line-height:1.3;word-break:keep-all}
.mpp .lk b{display:block;font-size:12.5px;margin-top:3px;font-weight:900}
.mpp .lk.mid{--s:#fff1c9}.mpp .lk.weak{--s:#ffd1d1;border:2px solid #8e1616}
.mpp .stamp{display:inline-block;border:3px solid #b3261e;color:#b3261e;font-weight:900;border-radius:8px;padding:4px 12px;transform:rotate(-6deg);font-size:15px;letter-spacing:1px;margin:4px 8px 4px 0;background:#fff4;font-family:Impact,"Arial Narrow","Malgun Gothic",sans-serif}
.mpp .stamp.g{border-color:#0d7a4a;color:#0d7a4a}.mpp .stamp.y{border-color:#a56a00;color:#a56a00}
.mpp .ask{display:flex;gap:10px;align-items:flex-start;padding:9px 0;border-top:1px dashed #14151a33;font-size:13px;line-height:1.45;font-weight:700}
.mpp .ask:first-of-type{border-top:0}.mpp .ask>span{flex:none;width:26px;height:26px;border-radius:50%;display:grid;place-items:center;background:#14151a;color:#ffd96a;font-weight:900;font-size:12px}
.mpp .mp-s{font-size:12px;color:#6d6a5c;font-weight:600}
.mpp .seal{position:absolute;right:20px;bottom:18px;width:88px;height:88px;border-radius:50%;display:grid;place-items:center;text-align:center;font-size:11px;font-weight:900;color:#3a2600;transform:rotate(-8deg);background:radial-gradient(circle at 32% 26%,#fff3b8,#e6b43a 60%,#a97814);box-shadow:0 6px 10px -4px #0007,0 0 0 4px #f3d27a,0 0 18px #ffd96a88}
.mpp .seal b{display:block;font-size:20px;font-family:Impact,sans-serif}
.mpp .cover{grid-column:1/-1;border-radius:18px;min-height:456px;display:flex;flex-direction:column;align-items:center;text-align:center;padding:26px;color:#d7defa;position:relative;overflow:hidden;
 background:url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='200' height='200'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='.55' numOctaves='3' seed='7'/><feColorMatrix values='0 0 0 0 .05 0 0 0 0 .08 0 0 0 0 .3 0 0 0 .85 0'/></filter><rect width='100%' height='100%' filter='url(%23n)'/></svg>"),linear-gradient(150deg,#18295f,#0c1740 55%,#070d2a)}
.mpp .cover:after{content:"";position:absolute;inset:12px;border:1px solid #e6c36a88;border-radius:12px;pointer-events:none}
.mpp .cover h2{margin:10px 0 0;font-family:Impact,"Arial Narrow","Malgun Gothic",sans-serif;font-size:36px;letter-spacing:1px;background:linear-gradient(180deg,#fff3c4,#f2bd44 55%,#b9821a);-webkit-background-clip:text;background-clip:text;color:transparent;text-transform:uppercase;line-height:1.05}
.mpp .cover .ht{font-size:130px;font-weight:900;font-family:Impact,sans-serif;line-height:.9;margin-top:12px;color:transparent;-webkit-background-clip:text;background-clip:text;background-image:radial-gradient(circle,#ffe9a8 0 36%,#0000 40%),linear-gradient(135deg,#fff,#e6b43a);background-size:9px 9px,100% 100%;background-blend-mode:multiply}
.mpp .cover .go{margin-top:auto;border:0;border-radius:99px;padding:12px 26px;font:inherit;font-weight:900;background:linear-gradient(180deg,#ffe39a,#f2b83a);color:#3b2605;cursor:pointer;min-height:46px;box-shadow:0 5px 0 #9a6a0b;position:relative;z-index:1}
.mp-arw{position:absolute;top:50%;width:46px;height:46px;margin-top:-23px;border-radius:50%;border:0;background:#222a;color:#fff;font-size:22px;font-weight:900;cursor:pointer;z-index:5}.mp-arw.p{left:6px}.mp-arw.n{right:6px}.mp-arw[disabled]{opacity:.3;cursor:default}
.mp-tip{text-align:center;font-size:12px;opacity:.75;margin-top:8px;position:relative;z-index:3}
@media (max-width:760px){.mp-top{flex-wrap:wrap}.mp-mon button{padding:6px 10px;font-size:11.5px}.mp-tabs{justify-content:flex-start;padding:0 6px}.mp-scene{padding:8px 0 40px}.mp-book{grid-template-columns:1fr}.mpp .pg.l{border-radius:18px 18px 3px 3px;min-height:300px}.mpp .pg.r{border-radius:3px 3px 18px 18px}.mp-stitch{display:none}.mpp .big{font-size:110px}.mp-arw{top:auto;bottom:-2px;margin:0;width:42px;height:42px}.mp-tab{width:86px}.mpp .chain{grid-template-columns:repeat(2,1fr)}.mpp .bar{grid-template-columns:86px 1fr 40px}}
@media (prefers-reduced-motion:reduce){.mp-book,.mp-tab{transition:none}}
</style>"""


if __name__ == "__main__":
    out = build()
    print(len(out))
