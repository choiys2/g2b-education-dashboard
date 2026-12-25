#!/usr/bin/env python3
"""관리 › 경영 판단 '🎯 Core KPI·데이터 흐름' (사용자 지시 2026-12-16).

두 칸:
  build(sec)      — 🎯 Core KPI 진척판: 2027 교원연수 Core KPI 의 분기 누적 목표·실적·예상 등급.
                    목표·실적은 비공개 strategy_room/core_kpi_2027.json(내부 자료, 실적은 채팅 → Claude 갱신).
  build_flow(sec) — 🧭 데이터 흐름·해석: Core 선순환(현장 신호 → 사람 발굴 → 콘텐츠 → 연결 → 현장 사업 → 제안 → 성과)에
                    대시보드 자료를 단계별로 걸고, 단계마다 지금 숫자·해석·다음 행동·자료 신선도·이어지는 KPI를 한 장에.
규칙 기반(0 AI 호출·외부 요청 없음). 내부 판단이 들어간 화면이라 관리 탭에만 싣는다.
"""
import html
import json
import os
import re
from collections import Counter
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
H = HERE / "history"
E = lambda s: html.escape(str(s if s is not None else ""))


def _private():
    env = os.environ.get("PRIVATE_DATA_DIR", "").strip()
    for d in ([Path(env)] if env else []) + [HERE / "_private", HERE / "private.local", HERE.parent / "vs-insight-private"]:
        if d.is_dir():
            return d
    return None


def _pj(rel, default=None):
    p = _private()
    try:
        return json.loads((p / rel).read_text(encoding="utf-8")) if p else default
    except (OSError, ValueError):
        return default


def _j(name, default=None):
    try:
        return json.loads((H / name).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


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


PANE_LAB = {"edu": "교육청 인사이트", "pulse": "교사 커뮤니티", "sido1": "시도 한 장", "ipool": "우리 강사 지도", "cwatch": "크리에이터·블로거",
            "comp": "경쟁사 변화", "plan": "2027 계획", "samall": "샘몰 SET", "b2c": "B2C 전략", "mkt": "마케팅 보드",
            "rebuy": "재구매 후보", "sales": "영업 도구", "studio": "제안서 스튜디오", "decide": "결정 보드", "notes": "기록장",
            "exec": "경영 종합", "cpl": "콘텐츠 손익"}


def _btn(pane):
    return (f"<button type='button' class='ck-go' onclick=\"admPane('{E(pane)}')\">{E(PANE_LAB.get(pane, pane))} →</button>")


CSS = ("<style>.ck{font-size:13px}.ck .grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:10px}"
       ".ck .c{border:1px solid var(--border);border-radius:10px;padding:11px 13px;background:var(--surface)}"
       ".ck .c h5{margin:0 0 4px;font-size:13.5px}.ck .m{color:var(--muted);font-size:12px}"
       ".ck .bar{height:7px;border-radius:9px;background:var(--surface-2);overflow:hidden;margin:6px 0 4px}"
       ".ck .bar i{display:block;height:100%;background:#0f6cbd}.ck .bar i.ex{background:#94a3b8}"
       ".ck .g{display:inline-block;min-width:22px;text-align:center;border-radius:6px;padding:1px 6px;font-weight:700;font-size:12px;color:#fff}"
       ".ck .gS{background:#7c3aed}.ck .gA{background:#0e7a6e}.ck .gB{background:#0f6cbd}.ck .gC{background:#d97706}.ck .gD{background:#dc2626}.ck .g_{background:#94a3b8}"
       ".ck table{width:100%;border-collapse:collapse;font-size:12.6px}.ck td,.ck th{padding:5px 7px;border-bottom:1px solid var(--border);text-align:left;vertical-align:top}"
       ".ck .ck-go{font-size:11.5px;padding:2px 8px;border:1px solid var(--border);border-radius:999px;background:var(--surface-2);cursor:pointer;margin:2px 4px 0 0}"
       ".ck ul{margin:4px 0 0;padding-left:18px;line-height:1.6}"
       ".ck .st{font-size:11.5px}.ck .old{color:#dc2626}</style>")


# ---------- 공통: 시기 ----------
def _quarter(today):
    """2027 기준 현재 분기(0=시작 전, 1~4)."""
    if today.year < 2027:
        return 0
    if today.year > 2027:
        return 4
    return (today.month - 1) // 3 + 1


def _grade_table(v, g):
    """g = [D 이하 경계, C, B, A, S 이상] — 엑셀 평가 테이블 그대로."""
    if v >= g[4]:
        return "S"
    if v >= g[3]:
        return "A"
    if v >= g[2]:
        return "B"
    if v >= g[1]:
        return "C"
    return "D"


def _grade_rate(r):
    return "S" if r >= 110 else "A" if r >= 100 else "B" if r >= 85 else "C" if r >= 70 else "D"


# ---------- 🎯 KPI 진척판 ----------
def _signals():
    """KPI 별 '자동 참고 신호'(공개 자료 기반, 실적이 아니라 준비 상태를 보는 숫자)."""
    s = {}
    try:
        pool = json.loads((HERE / "static_data/instructor_pool_seed.json").read_text(encoding="utf-8"))
        tr = Counter(r.get("track") for r in pool.get("rows", []))
        s[5] = f"강사풀 핵심 {tr.get('핵심(우리)', 0)} · 활동 {tr.get('활동', 0)} · 육성 후보 {tr.get('육성 후보', 0)}명 · 연구회 {len(pool.get('groups', []))}곳"
    except (OSError, ValueError):
        pass
    cat = (_j("competitor_course_catalog.json") or {}).get("companies", {})
    if cat:
        s[3] = " · ".join(f"{k} {v.get('count') or len(v.get('courses', []))}" for k, v in cat.items()) + "과정(공개 목록)"
    tb = _jl("training_bids.jsonl")
    d30 = (date.today() - timedelta(days=30)).isoformat()
    if tb:
        r = [x for x in tb if (x.get("d") or "") >= d30]
        s[4] = f"최근 30일 연수 입찰 {len(r)}건 · {sum(x.get('a') or 0 for x in r) / 1e8:.1f}억"
    op = _jl("order_plans.jsonl")
    if op:
        k = [x for x in op if "2027" in (x.get("t") or "") and re.search(r"연수|역량강화|교원", x.get("t") or "")]
        s[8] = f"2027 발주계획 중 연수·역량강화 {len(k)}건 — 역제안 창"
    s[9] = "이 대시보드·기록장·자동 수집이 AX 사례 후보(절감 시간 기록 필요)"
    return s


def build(sec=None):
    sec = sec or (lambda t, d, b: f"<section class='panel'><p class='panel-title'>{t}</p><p class='panel-desc'>{d}</p>{b}</section>")
    D = _pj("strategy_room/core_kpi_2027.json")
    if not D:
        return sec("🎯 Core KPI 진척판", "", "<p>데이터 준비 중</p>")
    today = date.today()
    qn = _quarter(today)
    act = D.get("actual") or {}
    sig = _signals()
    cards, wsum, wscore = [], 0, 0.0
    pts = {"S": 110, "A": 100, "B": 90, "C": 80, "D": 70}
    for k in D["kpis"]:
        no = k["no"]
        a = act.get(str(no)) or {}
        v = a.get("value")
        tgt = k["target"]
        exp = (k.get("q") or [None] * 4)[qn - 1] if qn and k.get("q") else None
        g = "_"
        if v is not None:
            if k["mode"] == "table":
                g = _grade_table(v, k["grade"]) if qn == 4 else _grade_rate(v / exp * 100 if exp else 100)
            elif k["mode"] == "rate":
                g = _grade_rate(v / (exp or tgt) * 100)
            elif k["mode"] == "loss":
                g = "A" if v >= tgt else "C"
            elif k["mode"] == "people":
                v2 = a.get("value2") or 0
                e1, e2 = (exp or tgt), ((k.get("q2") or [0] * 4)[qn - 1] if qn else k.get("target2")) or 0
                g = _grade_rate((min(v / e1, 1.2) * 70 + (min(v2 / e2, 1.2) if e2 else 1) * 30) if e1 else 100)
            wsum += k["w"]
            wscore += pts[g] * k["w"]
        pct = max(0, min(100, (v / tgt * 100) if (v is not None and tgt and k["mode"] != "loss") else 0))
        val = ("입력 대기" if v is None else f"{v:,}{k['unit']}" + (f" · 강단 {a.get('value2', 0)}명" if k["mode"] == "people" else ""))
        tline = f"{tgt:,}{k['unit']}" + (f" + 강단 {k['target2']}명" if k.get("target2") else "")
        qline = (" · ".join(f"{i + 1}Q {x:,}" for i, x in enumerate(k["q"]))) if k.get("q") else "연간 판정"
        cards.append(
            f"<div class='c'><h5><span class='g g{g}'>{'–' if g == '_' else g}</span> {no}. {E(k['name'])}</h5>"
            f"<div class='m'>{E(k['kind'])} · {E(k['owner'])} · 가중 {k['w']}% · 26 기준 {E(k['base'])}</div>"
            f"<div class='bar'><i style='width:{pct:.0f}%'></i></div>"
            f"<div><b>{E(val)}</b> / 목표 {E(tline)}" + (f" <span class='m'>(이번 분기까지 {exp:,})</span>" if exp is not None else "") + "</div>"
            f"<div class='m'>분기 누적: {E(qline)}</div><div class='m'>{E(k.get('note', ''))}</div>"
            + (f"<div class='m'>📎 실적 근거: {E(a.get('note'))} ({E(a.get('as_of'))})</div>" if a.get("note") else "")
            + (f"<div class='m'>🔎 준비 신호: {E(sig[no])}</div>" if sig.get(no) else "")
            + "</div>")
    est = f"{wscore / wsum:.0f}점(입력된 {wsum}% 기준)" if wsum else "실적 입력 전"
    when = "2027년 시작 전 — 1분기(3월) 누적 목표부터 판정" if qn == 0 else f"2027 {qn}분기 진행 중"
    head = (f"<div class='c' style='margin-bottom:10px'><b>미션</b> — {E(D.get('mission'))}<br><span class='m'>원칙: {E(D.get('principle'))} · "
            f"{E(D.get('version'))} · 기준 {E(D.get('as_of'))} · {E(when)} · 예상 가중 점수 {E(est)}</span></div>")
    rv = ("<div class='c' style='margin-top:10px'><h5>🛠️ 1차본 보완 메모</h5><ul>" + "".join(f"<li>{E(x)}</li>" for x in D.get("review_notes", [])) + "</ul></div>") if D.get("review_notes") else ""
    body = CSS + "<div class='ck'>" + head + "<div class='grid'>" + "".join(cards) + "</div>" + rv + "</div>"
    return sec("🎯 Core KPI 진척판", f"2027 교원연수 Core KPI {len(D['kpis'])}개의 분기 누적 목표 대비 실적과 예상 등급(D~S). 실적은 채팅으로 알려 주시면 갱신합니다.", body)


# ---------- 🧭 데이터 흐름·해석 ----------
TPK = {"ai": "AI·에듀테크", "credit": "고교학점제", "career": "진로", "humanities": "독서·인문", "history": "역사",
       "science": "과학", "math": "수학", "rights": "교권", "care": "생활지도·상담", "basic": "기초학력·문해력",
       "lesson": "수업·평가", "neulbom": "늘봄", "inclusive": "통합·다문화", "safety": "안전·보건",
       "citizen": "생태·시민", "leader": "학급경영·성장", "subject": "교과 수업", "parent": "학부모"}  # naver_signals.TOPIC_NAME 과 같게
THEMES = [("한국사", r"한국사|역사"), ("진로·진학", r"진로|진학|학업설계"), ("문해력·독서", r"문해|독서"),
          ("AI·에듀테크", r"AI|인공지능|에듀테크|디지털"), ("코딩·SW·바이브", r"코딩|바이브|SW|소프트웨어|정보교육|피지컬"),
          ("서논술형·평가", r"논술|서술형|구술|평가"), ("기초학력·코칭", r"기초학력|학습코칭|경계선|난독"), ("교과서 활용", r"교과서")]


def _fresh(name):
    """자료 파일의 기준일(문자열)과 경과 일수."""
    d = None
    if name.endswith(".jsonl"):
        rows = _jl(name)[-300:]
        ds = [str(x.get(k) or "")[:10] for x in rows for k in ("d", "date", "first_seen") if x.get(k)]
        ds = [x for x in ds if re.match(r"\d{4}-\d\d-\d\d", x)]
        d = max(ds) if ds else None
    else:
        j = _j(name) or {}
        for k in ("generated", "date", "captured_date", "as_of", "collected_at", "updated"):
            if isinstance(j, dict) and j.get(k):
                d = str(j[k])[:10]
                break
    if not d:
        return "?", None
    try:
        return d, (date.today() - date.fromisoformat(d)).days
    except ValueError:
        return d, None


def _theme_gap():
    cat = (_j("competitor_course_catalog.json") or {}).get("companies", {})
    if not cat:
        return [], {}
    tot = {k: max(1, len(v.get("courses", []))) for k, v in cat.items()}
    rows = []
    for nm, rx in THEMES:
        c = {k: sum(1 for x in v.get("courses", []) if re.search(rx, x.get("title") or "")) for k, v in cat.items()}
        rows.append((nm, c))
    return rows, tot


def build_flow(sec=None):
    sec = sec or (lambda t, d, b: f"<section class='panel'><p class='panel-title'>{t}</p><p class='panel-desc'>{d}</p>{b}</section>")
    today = date.today()
    d30, d60, d90 = [(today - timedelta(days=n)).isoformat() for n in (30, 60, 90)]

    # A 현장 신호
    sig = _jl("edu_office_signals.jsonl")
    s30 = [x for x in sig if (x.get("d") or "") >= d30]
    tp = Counter(t for x in s30 for t in (x.get("tp") or []))
    plan_n = sum(1 for x in s30 if x.get("plan"))
    pulse = _j("teacher_pulse.json") or {}
    ptp = [(t.get("k"), t.get("n")) for t in ((pulse.get("trend") or {}).get("tp") or [])][:3]
    # E 현장 사업
    tb = _jl("training_bids.jsonl")
    b30 = [x for x in tb if (x.get("d") or "") >= d30]
    b60 = [x for x in tb if d60 <= (x.get("d") or "") < d30]
    cc = _jl("competitor_contracts.jsonl")
    c90 = Counter(x.get("competitor") for x in cc if (x.get("date") or "") >= d90)
    wins = _jl("competitor_wins.jsonl")
    # B 사람
    try:
        pool = json.loads((HERE / "static_data/instructor_pool_seed.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        pool = {}
    tr = Counter(r.get("track") for r in pool.get("rows", []))
    sido_core = Counter(r.get("sido") for r in pool.get("rows", []) if r.get("track") in ("핵심(우리)", "활동"))
    empty_sido = [s for s in ["서울", "부산", "대구", "인천", "광주", "대전", "울산", "세종", "경기", "강원", "충북", "충남", "전북", "전남", "경북", "경남", "제주"] if sido_core.get(s, 0) == 0]
    # C 콘텐츠
    gap, tot = _theme_gap()
    ours = "비바샘연수원"
    gaps = []
    for nm, c in gap:
        rv = max((v for k, v in c.items() if k != ours), default=0)
        gaps.append((nm, c.get(ours, 0), rv, rv - c.get(ours, 0)))
    gaps.sort(key=lambda x: -x[3])
    newc = [x for x in _jl("competitor_new_courses.jsonl") if (x.get("first_seen") or "") >= d30]
    # D 연결
    ns = _j("naver_signals.json") or {}
    share = {}
    for k, v in (ns.get("share") or {}).items():
        vals = [x for d, x in (v or {}).items() if d >= d30] if isinstance(v, dict) else []
        share[k] = sum(vals) / len(vals) if vals else 0
    # F 제안
    op = _jl("order_plans.jsonl")
    op27 = [x for x in op if "2027" in (x.get("t") or "") and re.search(r"연수|역량강화|교원", x.get("t") or "")]
    ideas_pv = _pj("strategy_room/needs_ideas.json") or {}
    ideas = (ideas_pv.get("items") or []) if isinstance(ideas_pv, dict) else (ideas_pv or [])

    def fr(*names):
        out = []
        for n in names:
            d, age = _fresh(n)
            cls = " class='old'" if (age is not None and age > 8) else ""
            out.append(f"<span{cls}>{E(n.split('.')[0])} {E(d)}" + (f"({age}일)" if age is not None else "") + "</span>")
        return "<div class='st m'>📂 " + " · ".join(out) + "</div>"

    top_gap = gaps[0] if gaps else None
    # G 성과 문장은 비공개 KPI 자료에서만 만든다(공개 코드에 내부 목표 숫자를 적지 않음)
    K = _pj("strategy_room/core_kpi_2027.json") or {}
    kk = {k["no"]: k for k in K.get("kpis", [])}
    if kk.get(1):
        q = kk[1].get("q") or []
        h1 = (q[1] / q[3] * 100) if len(q) == 4 and q[3] else None
        g_num = f"매출 목표 {kk[1]['target']:,}{kk[1]['unit']} ({kk[1].get('note', '')})" + (f" · 영업이익 {kk[2]['target']:,}{kk[2]['unit']} 이내" if kk.get(2) else "")
        g_why = "앞 단계(A~F)가 돌아야 하반기 매출이 나옵니다." + (f" 상반기 누적 목표는 연간의 {h1:.1f}%라 숫자보다 '선행 지표'(사람·연결·제안)를 먼저 봐야 합니다." if h1 else "")
    else:
        g_num, g_why = "데이터 준비 중", "KPI 자료가 연결되면 표시됩니다."
    stages = [
        ("A", "현장 신호", "2셀", [4, 8],
         f"교육청 기사 30일 {len(s30)}건(계획 공개 {plan_n}) · 상위 주제 " + ", ".join(f"{TPK.get(k, k)} {n}" for k, n in tp.most_common(3))
         + (" · 교사 커뮤니티 " + ", ".join(f"{k} {n}" for k, n in ptp) if ptp else ""),
         "교육청이 말하는 주제와 교사가 말하는 주제가 겹치는 곳이 '먼저 제안'할 자리입니다.",
         "겹치는 주제 1개를 골라 2셀 지역 현안 메모 → 1셀 과정 기획 요청",
         ["edu", "pulse", "sido1"], fr("edu_office_signals.jsonl", "teacher_pulse.json")),
        ("B", "사람 발굴", "1셀", [5],
         f"강사풀 핵심 {tr.get('핵심(우리)', 0)} · 활동 {tr.get('활동', 0)} · 육성 후보 {tr.get('육성 후보', 0)} · 1회 {tr.get('1회', 0)}명"
         + (f" · 핵심·활동 강사 없는 시도 {len(empty_sido)}곳({', '.join(empty_sido[:5])}{'…' if len(empty_sido) > 5 else ''})" if empty_sido else ""),
         f"육성 후보 {tr.get('육성 후보', 0)}명이 이미 있어 '발굴'보다 '강단 투입'이 병목이 되기 쉽습니다. 1회 강사 {tr.get('1회', 0)}명은 재초대 풀입니다.",
         "육성 후보 중 빈 시도 강사부터 샘크·실시간 연수 무대 1회 배정",
         ["ipool", "cwatch"], fr("teacher_makers.json")),
        ("C", "콘텐츠(주제)", "1셀", [3],
         ("공개 과정 수 " + " · ".join(f"{k} {v}" for k, v in tot.items()) if tot else "과정 목록 준비 중")
         + (f" · 경쟁사 신규 30일 {len(newc)}개" if newc else ""),
         (f"2027 중점 주제 중 '{top_gap[0]}'의 격차가 가장 큽니다(우리 {top_gap[1]} vs 경쟁 최다 {top_gap[2]})." if top_gap and top_gap[3] > 0 else "중점 주제 격차 데이터 준비 중"),
         "격차 상위 2개 주제를 과정 개발 계획의 상반기 슬롯과 맞춰 보기",
         ["comp", "plan"], fr("competitor_course_catalog.json", "competitor_new_courses.jsonl")),
        ("D", "연결(교과서·서비스·몰)", "1·2셀", [6, 7],
         ("검색 점유(30일 평균) " + " · ".join(f"{k} {v:.1f}" for k, v in sorted(share.items(), key=lambda x: -x[1])) if share else "검색 점유 준비 중"),
         "연수 → 비바샘 서비스 → 몰로 이어지는 동선은 아직 숫자로 잡히지 않습니다. '연수 이수자 중 서비스 사용' 한 숫자를 미리 정해 두는 것이 연결 KPI 의 근거가 됩니다.",
         "연결 활동을 유형별 담당자와 분기에 배치",
         ["samall", "b2c", "mkt"], fr("naver_signals.json")),
        ("E", "현장 사업(입찰·수주)", "2셀", [4, 1],
         f"연수 입찰 30일 {len(b30)}건 {sum(x.get('a') or 0 for x in b30) / 1e8:.1f}억(직전 30일 {len(b60)}건) · 연수원 계약 90일(우리 포함) "
         + ", ".join(f"{k} {n}" for k, n in c90.most_common(3)) + f" · 경쟁사 낙찰 기록 {len(wins)}건",
         ("12월~2월은 다음 해 위탁 공고가 몰리는 창입니다. " if today.month in (12, 1, 2) else "")
         + "용역 매출 축소를 전제로 한 계획이므로 '참여 가능한 건만 골라 이기기'가 매출과 KPI 4를 함께 지킵니다.",
         "재구매 후보·이번 주 접촉 10곳에서 KPI 4의 1분기 후보를 확정",
         ["rebuy", "sales", "comp"], fr("training_bids.jsonl", "competitor_contracts.jsonl")),
        ("F", "제안(역제안·사업 모델)", "2셀", [8],
         f"2027 발주계획 중 연수·역량강화 {len(op27)}건 · 1쪽 기획서 {len(ideas)}건(비공개)",
         "발주계획에 이미 올라온 과제는 공고 전에 모델을 들고 가는 '역제안' 대상입니다. 공고가 나온 뒤면 경쟁입니다.",
         "발주계획 상위 2건에 1셀 콘텐츠·강사 묶음으로 제안서 초안(제안서 스튜디오)",
         ["studio", "decide", "notes"], fr("order_plans.jsonl")),
        ("G", "성과(매출·이익)", "Core", [1, 2, 9],
         g_num, g_why,
         "월간통마다 KPI 진척판 실적 갱신(채팅) → 등급 추정 확인",
         ["exec", "cpl"], ""),
    ]
    # 가장 약한 단계: 자료 신선도 경고 + 숫자 0 근사
    weak = []
    if not share:
        weak.append("D")
    if len(op27) == 0:
        weak.append("F")
    if empty_sido and len(empty_sido) >= 6:
        weak.append("B")
    our = next((v for k, v in share.items() if "비바샘" in k), None)
    big = {"A": f"기사 {len(s30):,}건", "B": f"빈 시도 {len(empty_sido)}곳" if "B" in weak else f"후보 {tr.get('육성 후보', 0)}명",
           "C": f"격차 {top_gap[3]}개" if top_gap and top_gap[3] > 0 else "–", "D": f"점유 {our:.1f}" if our is not None else "–",
           "E": f"입찰 {len(b30)}건", "F": f"발주 {len(op27)}건",
           "G": f"{kk[1]['actual']:,}{kk[1]['unit']}" if kk.get(1) and kk[1].get("actual") is not None else "–"}  # 목표는 설명에만, 원에는 실적만
    import ring_diagram as rd
    ring = rd.ring("ckRing", [dict(
        n=a, t=n.split("(")[0], v=big[a], st="bad" if a in weak else "none" if big[a] == "–" else "ok",
        body=(f"<p style='color:var(--ink-2)'>{E(n)} · {E(cell)} · KPI {', '.join(map(str, kp))}</p><p><b>{E(num)}</b></p><p>{E(why)}</p>"
              f"<dl><dt>다음 행동</dt><dd><b>{E(nxt)}</b></dd></dl><div style='margin-top:8px'>" + "".join(_btn(p) for p in panes) + "</div>" + frh))
        for a, n, cell, kp, num, why, nxt, panes, frh in stages], "Core 선순환",
        "신호를 보고 사람과 콘텐츠를 키워 제안하고, 성과가 다시 현장으로 이어집니다",
        {"ok": "자료 있음", "bad": "끊김", "none": "실적 입력 전"})
    gtab = ""
    if gaps:
        names = list(tot)
        gtab = ("<div class='c' style='margin-top:10px'><h5>🧩 2027 중점 주제 × 연수원 공개 과정 수(제목 기준)</h5><table><thead><tr><th>주제</th>"
                + "".join(f"<th>{E(k)}</th>" for k in names) + "<th>격차</th></tr></thead><tbody>"
                + "".join(f"<tr><td>{E(nm)}</td>" + "".join(f"<td>{c}</td>" for c in [dict(gap)[nm].get(k, 0) for k in names])
                          + f"<td>{'<b>' + str(g) + '</b>' if g > 0 else g}</td></tr>" for nm, _o, _r, g in gaps)
                + "</tbody></table><div class='m'>격차 = 경쟁 최다 − 우리. 제목 키워드 집계라 근사치입니다.</div></div>")
    diag = []
    if top_gap and top_gap[3] > 0:
        diag.append(f"콘텐츠: '{top_gap[0]}' 격차 {top_gap[3]}과정 — KPI 3 상반기 슬롯 후보")
    if b30 or b60:
        diag.append(f"현장 사업: 연수 입찰 최근 30일 {len(b30)}건(직전 {len(b60)}건) — {'늘어나는' if len(b30) > len(b60) else '줄어드는' if len(b30) < len(b60) else '비슷한'} 흐름")
    diag.append(f"사람: 육성 후보 {tr.get('육성 후보', 0)}명 · 빈 시도 {len(empty_sido)}곳 — KPI 5는 '강단 투입' 설계가 관건")
    if op27:
        diag.append(f"제안: 2027 발주계획 연수 {len(op27)}건 — 공고 전 역제안(KPI 8) 창이 열려 있음")
    ideas_html = ("<div class='c' style='margin-top:10px'><h5>💡 이 흐름에서 바로 나오는 아이디어</h5><ul>"
                  + (f"<li><b>주제 공백 과정</b>: '{E(top_gap[0])}'·'{E(gaps[1][0])}'를 1셀 과정 개발 상반기 슬롯에 먼저 배치 → KPI 3·6</li>" if len(gaps) > 1 else "")
                  + "<li><b>빈 시도 강사 육성</b>: 육성 후보·찐 교사 블로거로 빈 시도 강사 1명씩 → 2셀 지역 제안 때 '그 지역 강사' 카드 → KPI 5·4</li>"
                  + f"<li><b>발주계획 역제안 묶음</b>: 연수 발주계획 {len(op27)}건 중 우리 주제와 겹치는 2건에 '온·오프+컨설팅' 모델 → KPI 8</li>"
                  + "<li><b>연수 → 서비스 동선 1숫자</b>: 연수 이수자 중 비바샘 서비스(샘퀴즈·샘보드) 사용 비율을 분기 1회 확인 → KPI 6, 컴퍼니 LTV 과제 연계</li>"
                  + "<li><b>교사 관심 × 교육청 주제 교집합</b>: 두 신호가 겹치는 주제로 실시간 연수 1회 시험 → 반응 좋으면 블렌디드 모델로 교육청 제안 → KPI 4·8</li>"
                  + "<li><b>AX 사례화</b>: 이 대시보드의 자동 수집·브리핑이 줄인 시간을 월 1회 기록 → KPI 9(효과 측정 보고서)</li></ul></div>")
    body = (CSS + "<div class='ck'><div class='c' style='margin-bottom:10px'><b>Core 선순환</b> — 현장에서 신호를 보고(2셀) 사람·콘텐츠를 발굴해(1셀) "
            "비상 서비스와 연결하고 교육청·학교에 제안합니다. 빨간 단계는 자료나 사람이 비어 흐름이 끊긴 곳이고, 원에서 단계를 누르면 해석과 다음 행동이 나옵니다." + ring
            + "<b>이번 달 흐름 진단</b><ul>" + "".join(f"<li>{E(x)}</li>" for x in diag) + "</ul></div>"
            + gtab + ideas_html + "</div>")
    return sec("🧭 데이터 흐름·해석", "대시보드의 자료를 Core 선순환 단계(현장 신호 → 사람 → 콘텐츠 → 연결 → 현장 사업 → 제안 → 성과)로 꿰어 지금 숫자·해석·다음 행동과 이어지는 KPI를 봅니다. 날짜가 빨간 자료는 8일 넘게 갱신되지 않은 것입니다.", body)


if __name__ == "__main__":
    print(len(build()), len(build_flow()))
