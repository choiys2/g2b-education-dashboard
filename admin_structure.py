#!/usr/bin/env python3
"""
'관리' 탭 - 대시보드가 실제로 돌아가는 로직 구조(소스 → 수집 → 분석 → 화면)와 실행 상태.

- deploy.yml 을 직접 읽어 실행 순서·스크립트·쓰는 시크릿 '이름'·시간 상한을 뽑는다(코드와 화면이 어긋나지 않게).
- history/*status*.json 으로 소스별 마지막 수집일·건수·오류를 붙인다.
- 결과 HTML 조각은 combine_dashboard.py 가 GitHub Secret ADMIN_PASSWORD 로 따로 암호화해 싣는다
  (대시보드 비밀번호만으로는 열리지 않음). 시크릿이 없으면 내용은 아예 싣지 않는다.
- 시크릿 값·개인정보는 다루지 않는다(시크릿은 이름만 표시).
"""
import base64
import html
import html as html_mod
import json
import os
import re
from datetime import date, datetime, timedelta
from pathlib import Path

HERE = Path(__file__).parent
ITER = 250_000

# ---------------------------------------------------------------- 계보(소스 → 수집 → 분석 → 탭)
SOURCES = [
    ("g2b", "나라장터 입찰·낙찰·사전규격", "조달청 OpenAPI", "G2B_SERVICE_KEY"),
    ("cntr", "조달청 계약정보(수의 포함)", "조달청 OpenAPI", "G2B_SERVICE_KEY"),
    ("neis", "NEIS 학교·AI 중점·선도학교", "NEIS·odcloud", "NEIS_KEY · ODCLOUD_KEY"),
    ("sinfo", "학교알리미 교원·학생 수", "학교알리미 OpenAPI", "SCHOOLINFO_KEY"),
    ("edufin", "지방교육재정알리미 세입·세출", "eduinfo OpenAPI", "EDUINFO_KEY"),
    ("kosis", "KOSIS 교육재정", "KOSIS OpenAPI", "KOSIS_KEY"),
    ("eduweb", "교육청 수의계약 공개(K-에듀파인)", "교육청 홈페이지(robots 허용분)", "-"),
    ("comp", "경쟁사 강좌·홈페이지·재무", "공개 웹·금융위 공시", "G2B_SERVICE_KEY"),
    ("sheet", "구글시트 운영·영업소통·타사DT", "Sheets API(서비스계정)", "GOOGLE_SHEETS_SA_JSON"),
    ("tour", "관광공사 연수·숙박 시설", "KorService2", "TOUR_API_KEY"),
    ("wx", "기상청 단기예보", "VilageFcst", "G2B_SERVICE_KEY"),
    ("news", "조간 브리핑(언론 취재)", "briefings/*.json", "-"),
    ("gemini", "무료 AI(요약·분석·초안)", "Workers AI·Groq", "CLOUDFLARE_API_TOKEN · GROQ_API_KEY"),
]
# 수집 스크립트: (id, 이름, 파일, 읽는 소스, 저장 위치, 분석 모듈)
COLLECT = [
    ("c_g2b", "입찰·낙찰 수집", "run_pipeline.py · g2b_full_export.py", ["g2b"], "live/full_live.json", ["m_mkt", "m_comp"]),
    ("c_topic", "연수 입찰 누적", "training_topics.py", ["g2b"], "history/training_bids.jsonl", ["m_mkt", "m_viz"]),
    ("c_cntr", "계약정보 누적", "competitor_contract_export.py", ["cntr"], "history/competitor_contracts.jsonl", ["m_comp", "m_ops", "m_viz"]),
    ("c_compwin", "경쟁사 낙찰 매트릭스", "competitor_g2b_export.py", ["g2b"], "live/competitor_g2b_export.json", ["m_comp"]),
    ("c_neis", "학교·선도학교", "neis_full_export.py", ["neis"], "live/neis_full_export.json", ["m_school"]),
    ("c_sinfo", "교원·학생 수", "schoolinfo_export.py", ["sinfo"], "history/schoolinfo_market.json", ["m_school", "m_ops"]),
    ("c_edufin", "시도 세입·세출", "eduinfo_export.py", ["edufin"], "history/eduinfo_finance.json", ["m_ops"]),
    ("c_kosis", "교육재정 규모", "kosis_edu_finance.py", ["kosis"], "live/kosis_edu_finance.json", ["m_ops"]),
    ("c_eduweb", "학교·교육청 수의계약", "edu_contracts.py", ["eduweb"], "history/edu_contracts.jsonl", ["m_school", "m_viz"]),
    ("c_comp", "강좌·이벤트·재무", "competitor_*_scrape.py · finance", ["comp"], "history/competitor_*.json", ["m_comp", "m_b2s"]),
    ("c_pipe", "운영DT(사업 84건)", "own_pipeline_export.py", ["sheet"], "live/own_pipeline_export.json", ["m_ops", "m_viz"]),
    ("c_comms", "영업소통DT(숫자만)", "pipeline_comms.py", ["sheet"], "live/pipeline_comms.json", ["m_ops"]),
    ("c_banner", "타사DT 배너", "banner_market.py", ["sheet"], "live/banner_market.json", ["m_ops"]),
    ("c_tour", "연수 장소", "tour_export.py", ["tour"], "history/tour_venues.json", ["m_ops"]),
    ("c_wx", "날씨", "weather_export.py", ["wx"], "live/weather.json", ["m_ops"]),
    ("c_news", "브리핑 지면·API", "build_news_briefing.py · news_api_export.py", ["news"], "live/news · live/api/news", ["m_ai", "m_viz"]),
    ("c_ai", "AI 요약·분석·초안", "news_ai · rfp_analysis · ai_insights · exec_story · ai_drafts · recruit_copy", ["gemini", "g2b"], "history/*_last.json · rfp_analysis.jsonl", ["m_ai"]),
]
MODULES = [
    ("m_mkt", "시장·발주 분석", "training_topics · early_warning · analytics"),
    ("m_comp", "경쟁 분석", "content_gap · bundle_products · competitor_*"),
    ("m_school", "학교 수요 분석", "b2s_demand · b2s_board · edu_contracts.build"),
    ("m_ops", "영업·운영 분석", "ops_insights(A·C·E·F) · pipeline_comms · banner_market"),
    ("m_b2s", "상품·콘텐츠 기획", "b2s_board · content_gap"),
    ("m_ai", "AI 해석", "gemini_client(대체 모델·재시도)"),
    ("m_viz", "경영 요약·시각화 집계", "exec_summary · viz_data"),
]
TABS = [
    ("exec", "경영 종합", ["m_viz", "m_ai", "m_ops"]), ("g2bfull", "나라장터 종합", ["m_mkt", "m_comp", "m_ai"]),
    ("market", "시장 분석", ["m_mkt", "m_ops", "m_viz"]), ("g2b", "AI·에듀테크 발주", ["m_mkt"]),
    ("school", "학교단위 발주", ["m_school", "m_viz"]), ("leading", "AI 중점·선도학교", ["m_school"]),
    ("competitor", "경쟁사 연수 분석", ["m_comp", "m_viz"]), ("pipeline", "B2G영업", ["m_ops", "m_ai", "m_viz"]),
    ("b2s", "B2S·샘몰 기획", ["m_b2s", "m_school"]), ("network", "관계망", ["m_comp"]), ("beta", "베타 기능", ["m_viz"]),
]


def _j(path, default=None):
    try:
        return json.loads((HERE / path).read_text(encoding="utf-8"))
    except Exception:
        return default


def _lines(path):
    p = HERE / path
    return sum(1 for l in p.read_text(encoding="utf-8").splitlines() if l.strip()) if p.exists() else 0


def source_status(exec_sources=None):
    """소스별 (건수, 마지막 날짜, 상태, 메모)"""
    s = exec_sources or {}
    st = {}
    pipe, comms, ban = _j("history/pipeline_status.json", {}), _j("history/pipeline_comms_status.json", {}), _j("history/banner_market_status.json", {})
    edu, sinfo, tour = _j("history/eduinfo_status.json", {}), _j("history/schoolinfo_status.json", {}), _j("history/tour_status.json", {})
    ec, cc, ai = _j("history/edu_contracts_status.json", {}), _j("history/competitor_contracts_status.json", {}), _j("history/ai_insights_status.json", {})
    daily = [json.loads(l) for l in (HERE / "history/daily_stats.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()] if (HERE / "history/daily_stats.jsonl").exists() else []
    last = daily[-1] if daily else {}
    st["g2b"] = (s.get("g2b") or last.get("g2b_total_detail"), last.get("date"), "ok" if last else "wait", f"연수 입찰 누적 {_lines('history/training_bids.jsonl'):,}건")
    st["cntr"] = (_lines("history/competitor_contracts.jsonl"), cc.get("date"), "ok" if cc.get("status") == "ok" else "warn", f"최근 {cc.get('days', '-')}일 재조회")
    st["neis"] = (s.get("neis"), None, "ok" if s.get("neis") else "wait", "")
    st["sinfo"] = (sinfo.get("market_schools"), sinfo.get("date"), "warn" if sinfo.get("error_count") else "ok", f"오류 {sinfo.get('error_count', 0)}건" if sinfo.get("error_count") else "")
    fin = (edu.get("finance") or {})
    st["edufin"] = (fin.get("sido"), edu.get("date"), "ok" if fin.get("sido") else ("warn" if fin.get("error") else "wait"),
                    f"{(fin.get('years') or ['-'])[0]}~{(fin.get('years') or ['-'])[-1]}" if fin.get("years") else (fin.get("error") or ""))
    st["kosis"] = (None, None, "ok", "")
    st["eduweb"] = (ec.get("total"), ec.get("date"), "ok" if ec.get("total") else "wait",
                    " · ".join(f"{k} {'robots' if (v or {}).get('skipped') else (v or {}).get('rows', '-')}" for k, v in ec.items() if k in ("jbe", "sen", "pen", "gne")))
    st["comp"] = (s.get("catalog"), None, "ok" if s.get("catalog") else "wait", "")
    st["sheet"] = (pipe.get("rows"), pipe.get("date"), "ok" if pipe.get("rows") and not pipe.get("error") else "warn",
                   f"운영 {pipe.get('rows', '-')} · 소통 {comms.get('rows', '-')} · 타사 {ban.get('rows', '-')}")
    st["tour"] = (tour.get("places"), (tour.get("at") or "")[:10], "ok" if tour.get("places") else "wait", f"오류 {len(tour.get('errors') or [])}건" if tour.get("errors") else "")
    st["wx"] = (s.get("weather"), None, "ok" if s.get("weather") else "wait", "")
    files = sorted((HERE / "briefings").glob("20*.json"))
    st["news"] = (len(files), files[-1].stem if files else None, "ok" if files else "wait", "")
    st["gemini"] = (s.get("gemini"), ai.get("date"), "ok" if ai.get("ok") else "warn", "" if ai.get("ok") else "마지막 호출 실패 → 이전 해석본 사용")
    return st


def parse_workflow(path=".github/workflows/deploy.yml"):
    """deploy.yml 단계 목록: 이름·실행 스크립트·시크릿 이름·시간 상한·실패 허용"""
    txt = (HERE / path).read_text(encoding="utf-8")
    steps, cur = [], None
    for line in txt.splitlines():
        m = re.match(r"\s*-\s+name:\s*(.+)$", line)
        if m:
            cur = {"name": m.group(1).strip(), "scripts": [], "secrets": [], "timeout": None, "soft": False, "if": ""}
            steps.append(cur)
            continue
        if not cur:
            continue
        for sc in re.findall(r"python\s+([\w./-]+\.py)", line):
            if sc not in cur["scripts"]:
                cur["scripts"].append(sc)
        for sec in re.findall(r"secrets\.([A-Z0-9_]+)", line):
            if sec not in cur["secrets"]:
                cur["secrets"].append(sec)
        m = re.search(r"timeout-minutes:\s*(\d+)", line)
        if m:
            cur["timeout"] = int(m.group(1))
        if "continue-on-error: true" in line:
            cur["soft"] = True
        m = re.search(r"^\s+if:\s*(.+)$", line)
        if m:
            cur["if"] = m.group(1).strip()
    cron = re.findall(r'cron:\s*"([^"]+)"', txt)
    return [s for s in steps if s["scripts"] or s["secrets"] or "커밋" in s["name"] or "deploy" in s["name"].lower()], cron


# ---------------------------------------------------------------- 렌더링
E = html.escape
COL = {"ok": "#10b981", "warn": "#f59e0b", "wait": "#94a3b8", "err": "#ef4444"}


def diagram(st):
    cols = [("데이터 소스", [(sid, lab, f"{via} · 키 {key}") for sid, lab, via, key in SOURCES]),
            ("수집 스크립트 → 저장", [(cid, lab, f"{f} → {store}") for cid, lab, f, _, store, _ in COLLECT]),
            ("분석 모듈", [(mid, lab, sub) for mid, lab, sub in MODULES]),
            ("대시보드 탭", [("t_" + tid, lab, "") for tid, lab, _ in TABS])]  # 탭 id 는 소스 id 와 겹칠 수 있어 접두어
    W, rowh, top = 1240, 40, 34
    xs, ws = [10, 330, 690, 990], [270, 300, 250, 220]
    H = top + max(len(c[1]) for c in cols) * rowh + 10
    pos = {}
    for ci, (_, nodes) in enumerate(cols):
        gap = (H - top - 10) / len(nodes)
        for ni, (nid, _, _) in enumerate(nodes):
            y = top + ni * gap + (gap - 32) / 2
            pos[nid] = (xs[ci], y, ws[ci])
    edges = []
    for cid, _, _, srcs, _, mods in COLLECT:
        edges += [(s, cid) for s in srcs] + [(cid, m) for m in mods]
    for tid, _, mods in TABS:
        edges += [(m, "t_" + tid) for m in mods]
    out = [f'<svg viewBox="0 0 {W} {H}" style="width:100%;min-width:1000px;height:auto;display:block;font-family:inherit;">']
    for ci, (title, _) in enumerate(cols):
        out.append(f'<text x="{xs[ci]}" y="16" font-size="12" fill="var(--muted)" font-weight="700">{E(title)}</text>')
    for a, b in edges:
        if a not in pos or b not in pos:
            continue
        x1, y1, w1 = pos[a]
        x2, y2, _ = pos[b]
        x1, y1, y2 = x1 + w1, y1 + 16, y2 + 16
        mx = (x1 + x2) / 2
        out.append(f'<path d="M{x1:.0f},{y1:.0f} C{mx:.0f},{y1:.0f} {mx:.0f},{y2:.0f} {x2:.0f},{y2:.0f}" fill="none" stroke="var(--muted)" stroke-width="1.2" opacity=".45"/>')
    for ci, (_, nodes) in enumerate(cols):
        for nid, lab, sub in nodes:
            x, y, w = pos[nid]
            stt = st.get(nid, (None, None, None, ""))[2] if ci == 0 else None
            stroke = COL.get(stt) if stt else ("var(--accent)" if ci == 3 else "var(--border)")
            fill = "color-mix(in srgb, var(--accent) 10%, var(--surface))" if ci == 2 else "var(--surface-2)"
            cnt = st.get(nid, (None,))[0] if ci == 0 else None
            attr = f' data-goto="{nid[2:]}" style="cursor:pointer;"' if ci == 3 else ""
            tip = sub + (f" · 상태 {stt}" if stt else "")
            out.append(f'<g{attr}><title>{E(tip)}</title><rect x="{x}" y="{y:.0f}" width="{w}" height="32" rx="7" fill="{fill}" stroke="{stroke}" stroke-width="{2 if stt or ci == 3 else 1}"/>'
                       f'<text x="{x + 10}" y="{y + 15:.0f}" font-size="12" font-weight="700" fill="var(--ink)">{E(lab[:24])}</text>'
                       f'<text x="{x + 10}" y="{y + 27:.0f}" font-size="9.5" fill="var(--muted)">{E((f"{cnt:,}건 · " if isinstance(cnt, int) and cnt else "") + sub)[:46]}</text></g>')
    out.append("</svg>")
    return "".join(out)


def live_board():
    """V1 업무 플로우 실시간 현황: 지금 각 단계에 있는 일의 수(시트·운영DT 기준)"""
    so = _j("live/sheets_ops.json", {}) or {}
    pipe = (_j("live/own_pipeline_export.json", {}) or {}).get("records", [])
    comms = _j("live/pipeline_comms.json", {}) or {}
    conv = comms.get("conversion") or {}
    c, b, st, bl = so.get("contents") or {}, so.get("bids") or {}, so.get("settle") or {}, so.get("blended") or {}
    stc = (c.get("stages") or {})
    status = {}
    for r in pipe:
        k = str(r.get("status") or "미정").strip()[:8]
        status[k] = status.get(k, 0) + 1
    run = sum(v for k, v in status.items() if re.search(r"진행|운영|모집|확정|계약", k))
    done = sum(v for k, v in status.items() if re.search(r"완료|종료", k))
    flags = st.get("flags") or {}
    low = sum(1 for r in bl.get("rows", []) if (r.get("ready") or 0) < 50)
    lanes = [
        ("연수(콘텐츠) 개발", [("제작·준비", stc.get("제작·준비")), ("심사 중", stc.get("심사 중")), ("인증 완료", stc.get("인증 완료")),
                           ("오픈 예정", stc.get("오픈 예정")), ("서비스 중", stc.get("서비스 중"))]),
        ("B2G 판매", [("소통 기관", conv.get("orgs")), ("입찰 검토", b.get("n")), ("입찰 참여", b.get("joined")), ("수주", b.get("won")),
                    ("운영 중", run), ("종료", done), ("정산 경보", sum(flags.values()) if flags else 0)]),
        ("오프라인 연수", [("준비 사업", bl.get("n")), ("준비율 50% 미만", low)]),
        ("B2C·학교 판매", [("매출 과정", len([r for r in c.get("rows", []) if (r.get("total") or 0) > 0]) or None)]),
    ]
    cell = lambda lab, v, warn=False: (f'<div style="flex:1;min-width:110px;padding:8px 10px;border-radius:8px;border:1px solid {"#ef4444" if warn and v else "var(--border)"};'
                                       f'background:var(--surface-2);"><div style="font-size:11.5px;color:var(--muted);">{E(lab)}</div>'
                                       f'<div class="num" style="font-size:20px;font-weight:800;">{"-" if v in (None, "") else f"{v:,}"}</div></div>')
    rows = "".join(f'<div style="display:flex;gap:8px;align-items:stretch;margin:8px 0;flex-wrap:wrap;"><div style="width:130px;font-weight:800;font-size:13px;padding-top:8px;">{E(n)}</div>'
                   + '<span style="color:var(--muted);align-self:center;">→</span>'.join(cell(l, v, "경보" in l or "미만" in l) for l, v in cells) + "</div>" for n, cells in lanes)
    note = f"기준: 시트 {E(so.get('fetched') or '-')} 조회 · 운영DT {len(pipe)}건"
    return rows + f'<p class="tt-note">{note}. 빨간 테두리는 조치가 필요한 칸입니다. 단계 정의는 아래 업무 플로우 표와 같습니다.</p>'


def quick_links(plan=False):
    """관리 탭 바로가기: GitHub Secret ADMIN_LINKS 에서만 읽는다(공개 저장소에 주소를 남기지 않기 위해).
    형식: 한 줄에 하나, '이름|주소' 또는 주소만. 이름에 '2027'·'경영계획'이 들어간 링크(공동 편집 앱)는 2027 경영계획 칸(plan=True)에 둔다."""
    rows = []
    for line in os.environ.get("ADMIN_LINKS", "").splitlines():
        line = line.strip()
        if not line:
            continue
        name, _, url = line.rpartition("|") if "|" in line else ("", "", line)
        url = url.strip()
        if re.match(r"^https://", url) and bool(re.search(r"2027|경영\s?계획", name)) == plan:
            rows.append((name.strip() or url, url))
    if not rows:
        return ""
    items = "".join(f'<a href="{E(u)}" target="_blank" rel="noopener noreferrer" style="display:inline-block;padding:8px 14px;border-radius:8px;'
                    f'border:1px solid var(--border);background:var(--surface-2);font-weight:800;text-decoration:none;">{E(n)} ↗</a>' for n, u in rows)
    return ('<section class="panel"><div class="panel-head"><div><p class="panel-title">' + ("2027 경영계획 공동 편집" if plan else "바로가기") + '</p>'
            '<p class="panel-desc">' + ("계획 수치를 함께 고치는 화면(새 창으로 열림, 링크가 있는 사람만 접근)" if plan else "관리자 전용 외부 화면(새 창으로 열림)") + '</p></div></div>'
            f'<div style="display:flex;gap:10px;flex-wrap:wrap;">{items}</div></section>')


def _safe_ns(fn, sec):
    """네이버 신호 4종(2026-12-13) — 오류가 관리 탭을 막지 않게."""
    try:
        return getattr(__import__("naver_signals"), fn)(sec)
    except Exception as e:  # noqa: BLE001
        print(f"[경고] naver_signals.{fn} 실패: {type(e).__name__}: {str(e)[:120]}")
        return ""


def _safe_build(mod, sec):
    try:
        return __import__(mod).build(sec)
    except Exception as e:  # 한 칸 오류가 관리 탭 전체를 막지 않게
        print(f"[경고] {mod} 실패: {type(e).__name__}: {str(e)[:120]}")
        return ""


def _safe_ck_flow(sec):
    try:
        return __import__("core_kpi").build_flow(sec)
    except Exception as e:  # noqa: BLE001
        print(f"[경고] core_kpi.build_flow 실패: {type(e).__name__}: {str(e)[:120]}")
        return ""


def _safe_wb(fn, sec):
    try:
        return getattr(__import__("work_boost"), fn)(sec)
    except Exception as e:  # noqa: BLE001
        print(f"[경고] work_boost.{fn} 실패: {type(e).__name__}: {str(e)[:120]}")
        return ""


def _safe_radar(sec):
    try:
        return __import__("flow_chain").build_radar(sec)
    except Exception as e:  # noqa: BLE001
        print(f"[경고] 대형 사업 레이더 실패: {type(e).__name__}: {str(e)[:120]}")
        return ""


def _safe_part(sec):
    try:
        return __import__("flow_chain").build_partners(sec)
    except Exception as e:  # noqa: BLE001
        print(f"[경고] 컨소 파트너 실패: {type(e).__name__}: {str(e)[:120]}")
        return ""


def _safe_cs(fn, sec):
    try:
        return getattr(__import__("creator_stage"), fn)(sec)
    except Exception as e:  # noqa: BLE001
        print(f"[경고] creator_stage.{fn} 실패: {type(e).__name__}: {str(e)[:120]}")
        return ""


def _safe_ip(fn, sec):
    try:
        return getattr(__import__("insight_plus"), fn)(sec)
    except Exception as e:  # noqa: BLE001
        print(f"[경고] insight_plus.{fn} 실패: {type(e).__name__}: {str(e)[:120]}")
        return ""


def _safe_comp(sec):
    try:
        return __import__("mkt_trends").comp_charts(sec)
    except Exception as e:  # noqa: BLE001
        print(f"[경고] 경쟁사 활동 추이 실패: {type(e).__name__}: {str(e)[:120]}")
        return ""


def _live_tiles():
    """앱 홈 큰 타일에 띄울 숫자(관리 암호문 안에만). 실패한 항목은 비운다."""
    out = {}
    try:
        p2 = __import__("plan2027")
        P = p2.load_plan()
        if P:
            c = p2.chan(P)
            tot = sum(v["plan"] for v in c.values())
            g = sum(c[k]["plan"] for k in p2.B2G_KEYS)
            out["exec"] = (p2.eok(tot), f"2027 계획 매출 · B2G {p2.pct(g, tot)}")
            out["plan"] = ("", f"계획 {p2.eok(tot)}")
    except Exception:
        pass
    try:
        out["aiops"] = ("", f"{len(__import__('ai_ops').TOOLS)}종")
    except Exception:
        pass
    try:
        D = __import__("content_pl_admin").load() or {}
        n = len(D.get("courses") or [])
        if n:
            out["cpl"] = (f"{n}개", f"과정 손익 · {D.get('as_of') or ''} 누적")
    except Exception:
        pass
    try:
        cv = __import__("workflows").coverage()
        n = sum(w["n"] for w in cv)
        lk = sum(w["auto"] + w["part"] for w in cv)
        out["sys"] = ("", f"업무 {n}단계 · 화면 연결 {lk / n * 100:.0f}%" if n else "")
    except Exception:
        pass
    out.setdefault("actions", ("", "마감 순 할 일 · 누르면 바로 이동"))
    out.setdefault("exec", ("", "실적 · 계획 · 셀별 실행안"))
    out.setdefault("decide", ("", "결정 대기 · 결정 후보"))
    return out


def build_html(exec_sources=None):
    st = source_status(exec_sources)
    steps, cron = parse_workflow()
    now = (datetime.utcnow() + timedelta(hours=9)).strftime("%Y-%m-%d %H:%M")
    badge = lambda s: f'<span style="display:inline-block;padding:1px 8px;border-radius:999px;font-size:11.5px;font-weight:700;background:color-mix(in srgb, {COL.get(s, "#94a3b8")} 18%, transparent);color:{COL.get(s, "#94a3b8")};">{ {"ok": "정상", "warn": "주의", "wait": "대기", "err": "오류"}.get(s, s or "-") }</span>'
    src_rows = "".join(
        f"<tr><td><b>{E(lab)}</b><div style='font-size:11.5px;color:var(--muted);'>{E(via)}</div></td><td><code>{E(key)}</code></td>"
        f"<td class='num'>{'' if not isinstance(st[sid][0], int) else f'{st[sid][0]:,}'}</td><td>{E(str(st[sid][1] or '-'))}</td><td>{badge(st[sid][2])}</td><td style='font-size:12px;'>{E(st[sid][3] or '')}</td></tr>"
        for sid, lab, via, key in SOURCES)
    phase = lambda n: ("수집" if re.search(r"수집|export|누적|fetch|스크레이핑|날씨|장소|알리미|수의계약|소통|배너|파이프라인|KOSIS|재무", n) else
                       "AI" if re.search(r"AI|Gemini", n) else "조합·산출" if re.search(r"조합|보고|캘린더|PDF|지면|JSON|히스토리|건전성", n) else "배포")
    step_rows = "".join(
        f"<tr><td class='num'>{i + 1}</td><td>{E(phase(s['name']))}</td><td>{E(s['name'])}</td><td style='font-size:12px;'><code>{E(' · '.join(s['scripts']) or '-')}</code></td>"
        f"<td style='font-size:12px;'>{E(', '.join(s['secrets']) or '-')}</td><td class='num'>{s['timeout'] or '-'}</td><td>{'계속' if s['soft'] else '<b>중단</b>'}</td></tr>"
        for i, s in enumerate(steps))
    hist = [("training_bids.jsonl", "연수 입찰 12개월"), ("competitor_contracts.jsonl", "계약정보"), ("edu_contracts.jsonl", "학교·교육청 수의계약"),
            ("daily_stats.jsonl", "일일 지표"), ("rfp_analysis.jsonl", "제안요청서 AI 분석"), ("news_ai.jsonl", "브리핑 AI 요약"), ("competitor_new_courses.jsonl", "경쟁사 신규 강좌")]
    hist_rows = "".join(f"<tr><td><code>history/{E(f)}</code></td><td>{E(d)}</td><td class='num'>{_lines('history/' + f):,}</td></tr>" for f, d in hist)
    sched = [("매일 06:00", "대시보드 수집·분석·배포 (deploy.yml, cron " + ", ".join(cron) + ")"),
             ("매일 05:40", "조간 브리핑 발행 루틴 → news.yml 이 지면·위젯만 갱신"),
             ("매주 월 06:00", "경쟁사 강좌 카탈로그 전체 수집 (course_catalog.yml)"),
             ("수시", "API 키 빠른 점검 (key_test.yml, .github/key_test_trigger 변경 시)"),
             ("main 푸시", "코드 변경 즉시 전체 재배포(대기 중 실행은 최신 1건만 남김)")]
    guards = [("수집 실패 격리", "단계마다 continue-on-error·시간 상한 — 한 소스 장애가 전체를 막지 않음"),
              ("빈 데이터 배포 차단", "check_g2b_health.py: 나라장터 수집량이 임계치 미만이면 배포 생략(어제 화면 유지)"),
              ("AI 장애 대비", "gemini_client: 503이면 대체 모델 즉시 전환, 429는 모델 교체, 스크립트별 시간 상한, 실패 시 마지막 성공본"),
              ("개인정보", "시트는 화이트리스트 열만 읽음, 영업자 익명화, 소통은 숫자만, 수의계약 상대자 이름 미저장"),
              ("키 보호", "API 키는 GitHub Secret 에만, 로그 마스킹, 코드·history 에 미기록"),
              ("대표 전용", "경영 종합·AI 해석·초안·경쟁사 변화 감지 데이터는 관리 비밀번호 암호문(OWNER)에만 실음 — 직원 화면 소스에도 없음"),
              ("계획 수치", "2027 경영계획은 비공개 저장소 strategy_room/plan_2027.json(채팅으로 갱신, 없으면 Secret PLAN_2027_JSON)에서만 읽어 이 관리 탭 암호문 안에만 실음(history·브리핑·공개 화면 미기록)"),
              ("개인 앱스토어", "개인 앱 주소는 비공개 저장소 config/personal_apps.json 에만 두고, https + 허용 도메인만 이 관리 탭 암호문 안에 새 창(noopener noreferrer) 링크로 실음"),
              ("주간보고·브리프 팩", "주간보고는 비공개 저장소(PRIVATE_DATA_REPO)에서 배포 때만 내려받아 이 관리 탭 암호문 안에만 싣고, 내 일정(my_schedule)·내 주간업무보고(my_weekly)도 같은 저장소에서 읽고, 경영 브리프 팩은 exec_pack/ 에만 씀(공개 저장소·사이트·history 미기록)"),
              ("경영 실적", "손익·이수자 합계는 Secret MGMT_JSON 에서만 읽어 이 관리 탭 암호문 안에만 실음(개인 정보 없음, 공개 화면 미기록)"),
              ("기록장(D1)", "관리 탭 📝 기록장의 결정·기획서·영업 메모는 브라우저에서 관리 비밀번호로 암호화한 암호문만 Cloudflare D1 에 저장(이메일 로그인 뒤, 서버도 내용을 못 읽음). 무료 한도 안: 하루 쓰기 300건 상한"),
              ("접근 통제", "검색 차단(noindex) + 대시보드 비밀번호(AES-256-GCM) + 관리 탭 별도 비밀번호"),
              ("외부 사이트 예절", "robots.txt 확인 후 허용 경로만, 요청 간 0.6~1초 간격, S2B 는 자동 수집 안 함")]
    css = "<style>.adm table{width:100%;border-collapse:collapse;font-size:13px;} .adm th,.adm td{padding:7px 8px;border-bottom:1px solid var(--border);text-align:left;vertical-align:top;} .adm th{color:var(--muted);font-weight:700;font-size:12px;} .adm .num{text-align:right;font-variant-numeric:tabular-nums;} .adm h4{margin:22px 0 8px;font-size:15px;} .adm code{font-size:11.5px;}</style>"
    sec = lambda t, d, body: f'<section class="panel"><div class="panel-head"><div><p class="panel-title">{t}</p><p class="panel-desc">{d}</p></div></div>{body}</section>'
    try:
        plan_html = __import__("plan2027").build_html(sec)
    except Exception as e:  # 계획 섹션 오류가 관리 탭 전체를 막지 않게
        print(f"[경고] 2027 경영계획 섹션 실패: {type(e).__name__}: {str(e)[:120]}")
        plan_html = ""
    panes = [("home", "🏠 앱 홈"), ("flow", "🔗 연결고리 한 장"), ("pano", "🗞️ 오늘의 판세"), ("msgs", "📌 지시·방향 기록"), ("notes", "📝 기록장"), ("exec", "경영 종합"), ("decide", "결정 보드"), ("weekly", "주간보고"), ("schedule", "내 일정"), ("actions", "이번 주 할 일"), ("comp", "경쟁사 변화"), ("edu", "교육청 인사이트"), ("strat", "27 전략실"), ("samall", "샘몰 SET 후보"), ("b2c", "B2C 매출 전략"), ("branch", "총판 성적표"), ("tb3", "3년차 교과서"), ("sales", "영업 도구"), ("rebuy", "🔁 재구매 후보"), ("partners", "🤝 컨소 파트너"), ("mkt", "마케팅 보드"), ("ga4", "📈 연수원 방문·유입"), ("aiops", "AI 업무 도구"), ("cpl", "콘텐츠 손익"), ("plan", "2027 경영계획"), ("cgplan", "🏢 CG 셀별 계획"), ("passport", "📘 월간 패스포트"), ("kpi", "🎯 Core KPI 진척판"), ("dflow", "🧭 데이터 흐름·해석"), ("ledger", "📅 시계열 원장"), ("sys", "시스템 구조"), ("intel", "🧠 전략 인텔리전스"), ("vizm", "📊 시장 지도·재정"), ("salesx", "📈 영업 분석"), ("vizx", "🎨 경영 시각화"), ("qa", "🛡️ 품질 점검"), ("board", "🎭 가상 이사회"), ("usage", "📊 사용 KPI"), ("tseg", "👩‍🏫 교사 세그먼트"), ("member", "👥 회원 분석(매출)"), ("orgw", "🏛️ 교사단체 해석"), ("snsw", "📱 SNS 핵심 계정"), ("cwatch", "🛰️ 크리에이터 생태계 움직임"), ("tinf", "📣 교사 블로거 발굴"), ("ipool", "🎓 우리 강사 지도"), ("sbv2", "🌉 샘브릿지 ver2"), ("pulse", "📡 커뮤니티 동향"), ("sido1", "🗺️ 시도 한 장"), ("bud27", "💰 2027 예산 해석"), ("authors", "📚 교과서 저자"), ("studio", "📝 제안서 스튜디오"), ("apps", "⭐ 개인 앱스토어"), ("keys", "🔑 키 상태판"), ("cfops", "☁️ 클라우드 운영")]
    # 두 단계 메뉴(사용자 결정 2026-11-24: A 업무 흐름형 · 왼쪽 세로 메뉴 · 연계 바로가기) — 묶음(1단) → 칸(2단)
    # 메뉴(사용자 결정 2026-11-24 수정: CP 그룹 보기와 같은 구조) — 위 줄 묶음 카드(1단) → 아래 줄 칸 버튼(2단) + 홈 '메뉴 구조도'
    ADM_GROUPS = [("☀️", "오늘", "#d97706", ["flow", "pano", "actions", "schedule", "weekly"]),
                  ("🧭", "경영 판단", "#0f6cbd", ["kpi", "dflow", "ledger", "msgs", "notes", "exec", "decide", "plan", "cgplan", "bud27", "board", "vizx"]),
                  ("🔭", "시장·정책", "#4f8cff", ["sido1", "intel", "edu", "vizm", "strat", "comp"]),
                  ("🤝", "B2G·B2S 영업", "#10b981", ["rebuy", "partners", "sales", "studio", "salesx", "branch", "tb3", "authors"]),
                  ("👤", "회원·상품 B2C", "#8b5cf6", ["member", "tseg", "b2c", "cpl", "samall", "mkt", "ga4"]),
                  ("🏛️", "교사 생태계", "#ef4444", ["ipool", "sbv2", "cwatch", "pulse", "orgw", "snsw"]),
                  ("⚙️", "운영", "#64748b", ["aiops", "qa", "usage", "keys", "cfops", "sys", "apps"])]
    # E1(2026-12-11 승인 '모두 처리'): 비슷한 칸을 한 메뉴로 묶고 칸 안 탭으로 전환(41→27). 옛 칸 이름도 그대로 열린다.
    MERGE = {"actions": ("🗓️ 할 일·일정", ["actions", "schedule"]),
             "msgs": ("📌 지시·기록장", ["msgs", "notes"]),
             "exec": ("경영 종합·시각화", ["exec", "vizx"]),
             "plan": ("2027 계획·예산", ["plan", "cgplan", "bud27"]),
             "kpi": ("🎯 KPI·패스포트·흐름·원장", ["passport", "kpi", "dflow", "ledger"]),
             "sido1": ("🗺️ 시도·시장 지도", ["sido1", "vizm"]),
             "strat": ("27 전략실·인텔", ["strat", "intel"]),
             "sales": ("영업 도구·분석", ["sales", "salesx"]),
             "tb3": ("3년차 교과서·저자", ["tb3", "authors"]),
             "member": ("👥 회원·교사 세그먼트", ["member", "tseg"]),
             "b2c": ("B2C 전략·샘몰", ["b2c", "samall"]),
             "pulse": ("🏛️ 교사 생태계 한 칸", ["pulse", "orgw", "snsw"]),
             "cwatch": ("🛰️ 크리에이터·교사 블로거", ["cwatch", "tinf"]),
             "mkt": ("📣 마케팅·연수원 방문", ["mkt", "ga4"]),
             "qa": ("🛡️ 품질·사용 KPI", ["qa", "usage"]),
             "sys": ("시스템·키·클라우드", ["sys", "keys", "cfops"])}
    HOST_OF = {m: h for h, (_, ms) in MERGE.items() for m in ms}
    TIER = {"오늘": "매일", "시장·정책": "이번 주", "B2G·B2S 영업": "이번 주", "교사 생태계": "이번 주",
            "경영 판단": "월·분기", "회원·상품 B2C": "월·분기", "운영": "월·분기"}  # 2026-12-11 컨설팅⑤: 읽는 주기 3층
    lab_of = dict(panes)
    grouped = {k for *_, ks in ADM_GROUPS for k in ks} | {"home"}
    rest = [k for k, _ in panes if k not in grouped]  # 새 칸이 생기면 '운영'에 자동 포함
    if rest:
        ic, gn, gc, ks = ADM_GROUPS[-1]
        ADM_GROUPS[-1] = (ic, gn, gc, ks + rest)
    ADM_GROUPS = [(ic, gn, gc, [k for k in ks if k in lab_of]) for ic, gn, gc, ks in ADM_GROUPS]
    MLAB = {h: lab for h, (lab, _) in MERGE.items()}
    nav_lab = {k: MLAB.get(k, lab_of[k]) for k in lab_of}
    ADM_GROUPS = [(ic, gn, gc, [k for k in ks if HOST_OF.get(k, k) == k]) for ic, gn, gc, ks in ADM_GROUPS]
    gbtn = "".join(f"<button type='button' class='adm-gc' data-g='{gi}' style='--gc:{gc}' aria-pressed='false' onclick='admGroup({gi})'>"
                   f"<b>{gi + 1}. {ic} {gn}</b><small>{len(ks)}칸 · {TIER.get(gn, '')}</small></button>"
                   for gi, (ic, gn, gc, ks) in enumerate(ADM_GROUPS))
    subs = "".join(f"<div class='adm-sub' data-g='{gi}' style='--gc:{gc}' hidden>"
                   + "".join(f"<button type='button' data-pane='{k}' aria-pressed='false' onclick='admPane(\"{k}\")'>{nav_lab[k]}</button>" for k in ks)
                   + "</div>" for gi, (ic, gn, gc, ks) in enumerate(ADM_GROUPS))
    nav = ("<nav class='adm-cp adm-tabs' aria-label='관리 메뉴' data-host='" + html_mod.escape(json.dumps(HOST_OF, ensure_ascii=False)) + "'><div class='adm-grow'>"
           "<button type='button' class='adm-gc adm-home' data-pane='home' style='--gc:#475569' aria-pressed='true' onclick='admPane(\"home\")'>"
           "<b>🧭 0. 전체흐름</b><small>위치·가치사슬·KPI</small></button>" + gbtn + "</div>" + subs
           + "<div class='adm-crumb' id='admCrumb'>관리 › 🧭 0. 전체흐름</div></nav>")
    # 홈 맨 위 구조도: 묶음 → 칸 전체를 한 장에(누르면 그 칸으로)
    adm_map = ("<section class='adm-map' aria-label='관리 메뉴 구조도'><div class='adm-map-root'>🔒 관리 <small>%d묶음 · %d칸 — 칸 이름을 누르면 바로 열립니다</small></div><div class='adm-map-g'>"
               % (len(ADM_GROUPS), sum(len(g[3]) for g in ADM_GROUPS))
               + "".join(f"<div class='adm-map-c' style='--gc:{gc}'><button type='button' class='adm-map-h' onclick='admGroup({gi})'>{gi + 1}. {ic} {gn}<small>{len(ks)} · {TIER.get(gn, '')}</small></button>"
                         + "".join(f"<button type='button' class='adm-map-i' onclick='admPane(\"{k}\")'>{nav_lab[k]}</button>" for k in ks) + "</div>"
                         for gi, (ic, gn, gc, ks) in enumerate(ADM_GROUPS))
               + "</div></section>")
    links_bar = "<div class='adm-links' id='admLinks' hidden></div>"
    try:
        mg = __import__("mgmt_owner")
        M = mg.load()
        mg_exec, mg_comp, mg_settle = mg.build_exec(sec, M), mg.build_comp3(sec, M), mg.build_settle(sec)
    except Exception as e:  # 경영 실적 섹션 오류가 관리 탭 전체를 막지 않게
        print(f"[경고] 경영 실적 섹션 실패: {type(e).__name__}: {str(e)[:120]}")
        mg, M = None, None
        mg_exec = mg_comp = mg_settle = ""
    extra = {"weekly": "", "budget": "", "roles": "", "plan27": "", "long": ""}
    if mg:
        pipe = _j("live/own_pipeline_export.json", {}) or {}
        for k, fn in (("weekly", lambda: mg.build_weekly(sec, M, pipe)), ("budget", lambda: mg.build_budget_map(sec)),
                      ("roles", lambda: mg.build_roles(sec, M, pipe)), ("plan27", lambda: mg.build_plan27(sec, M)), ("long", lambda: mg.build_longterm(sec, M))):
            try:
                extra[k] = fn()
            except Exception as e:  # 한 섹션 오류가 나머지를 막지 않게
                print(f"[경고] 관리 탭 {k} 섹션 실패: {type(e).__name__}: {str(e)[:120]}")
    try:
        weekly_html = __import__("owner_weekly").build(sec)
    except Exception as e:  # 주간보고 섹션 오류가 관리 탭 전체를 막지 않게
        print(f"[경고] 주간보고 섹션 실패: {type(e).__name__}: {str(e)[:120]}")
        weekly_html = ""
    blocks = {}
    for k, mod in (("targets", "owner_targets"), ("decide", "owner_decisions")):
        try:
            blocks[k] = __import__(mod).build(sec)
        except Exception as e:  # 한 섹션 오류가 관리 탭 전체를 막지 않게
            print(f"[경고] 관리 탭 {k} 섹션 실패: {type(e).__name__}: {str(e)[:120]}")
            blocks[k] = ""
    try:
        schedule_html = __import__("owner_schedule").build(sec)
    except Exception as e:  # 내 일정 섹션 오류가 관리 탭 전체를 막지 않게
        print(f"[경고] 내 일정 섹션 실패: {type(e).__name__}: {str(e)[:120]}")
        schedule_html = ""
    try:  # 교육청 인사이트(A5·A4)·수집 감시(B1)·사용 분석(B4) - 관리 탭 전용
        ai_mod = __import__("admin_insights")
        ins_edu, ins_ops = ai_mod.build_edu(sec), ai_mod.build_ops(sec)
    except Exception as e:  # 한 섹션 오류가 관리 탭 전체를 막지 않게
        print(f"[경고] 관리 탭 인사이트 섹션 실패: {type(e).__name__}: {str(e)[:120]}")
        ins_edu = ins_ops = ""
    try:  # 27 전략실(시장 판도→인사이트→2027 방향→셀별 실행→월별 점검) + 결정 후보(자동)
        sr = __import__("strategy_room")
        strat_html, cand_html = sr.build_strategy(sec), sr.build_candidates(sec)
    except Exception as e:  # 한 섹션 오류가 관리 탭 전체를 막지 않게
        print(f"[경고] 27 전략실 섹션 실패: {type(e).__name__}: {str(e)[:120]}")
        strat_html = cand_html = ""
    try:  # 샘몰 SET 후보(주제별 점수·Top 10 묶음안·공백) - 관리 탭 전용, CP 에는 원자료만
        samall_html = __import__("samall_set").build_admin(sec)
    except Exception as e:  # 한 섹션 오류가 관리 탭 전체를 막지 않게
        print(f"[경고] 샘몰 SET 후보 섹션 실패: {type(e).__name__}: {str(e)[:120]}")
        samall_html = ""
    try:  # B2C 매출 전략(실시간 핫토픽 심화 × AI 역량 3단계) - 관리 탭 전용
        b2c_html = __import__("b2c_strategy").build(sec)
    except Exception as e:  # 한 섹션 오류가 관리 탭 전체를 막지 않게
        print(f"[경고] B2C 매출 전략 섹션 실패: {type(e).__name__}: {str(e)[:120]}")
        b2c_html = ""
    try:  # 수행기관 × 지역·대학 연계 해석 - 관리 탭 전용(원자료는 CP 기업·대학 트렌드 탭)
        ow_html = __import__("org_watch").build_admin(sec)
    except Exception as e:  # 한 섹션 오류가 관리 탭 전체를 막지 않게
        print(f"[경고] 수행기관 분석 섹션 실패: {type(e).__name__}: {str(e)[:120]}")
        ow_html = ""
    try:  # 2027 지사 전략·KPI(권역별 지사장 회의) - 관리 탭 '총판 성적표' 아래, 원자료는 비공개 저장소
        bs27_html = __import__("branch_strategy27").build(sec)
    except Exception as e:  # 한 섹션 오류가 관리 탭 전체를 막지 않게
        print(f"[경고] 2027 지사 전략 섹션 실패: {type(e).__name__}: {str(e)[:120]}")
        bs27_html = ""
    try:  # 3년차 교과서(고등 선택과목 채택 결과·연수원 연계) - 관리 탭 전용, 원자료는 비공개 저장소
        tb3_html = __import__("textbook_y3").build(sec)
    except Exception as e:  # 한 섹션 오류가 관리 탭 전체를 막지 않게
        print(f"[경고] 3년차 교과서 섹션 실패: {type(e).__name__}: {str(e)[:120]}")
        tb3_html = ""
    try:  # 교원연수 2030 방향·셀별 2027 실행안 - 관리 탭 '경영 종합' 맨 위, 원자료는 비공개 저장소
        try:  # 운영 보드 8종(라이브·주제 추천·샘크 사다리·AX 파이프라인·중등 SET·90일 노출·채널·셀 간 연결)
            ob = __import__("ops_boards")
            ob_exec, ob_mkt, ob_hand, ob_act = ob.build_exec(sec), ob.build_mkt(sec), ob.build_handoff(sec), ob.build_actions(sec)
        except Exception as e:
            print(f"[경고] 운영 보드 섹션 실패: {type(e).__name__}: {str(e)[:120]}")
            ob_exec = ob_mkt = ob_hand = ob_act = ""
        tp_html = __import__("training_plan").build(sec, after_ops=ob_exec)
    except Exception as e:  # 한 섹션 오류가 관리 탭 전체를 막지 않게
        print(f"[경고] 교원연수 방향 섹션 실패: {type(e).__name__}: {str(e)[:120]}")
        tp_html = ""
        ob_mkt = ob_hand = ob_act = ""
    try:  # AI 업무 도구 13종(업무플로우 빈 단계·단계 사이·관리) - 관리 탭 전용
        aio = __import__("ai_ops")
        aiops_html, aio_act = aio.build(sec), aio.build_actions(sec)
    except Exception as e:
        print(f"[경고] AI 업무 도구 섹션 실패: {type(e).__name__}: {str(e)[:120]}")
        aiops_html = aio_act = ""
    try:  # 콘텐츠 손익(과정별 손익 참고 데이터의 원가·공헌이익) - 관리 탭 전용
        cpl_html = __import__("content_pl_admin").build(sec)
    except Exception as e:
        print(f"[경고] 콘텐츠 손익 섹션 실패: {type(e).__name__}: {str(e)[:120]}")
        cpl_html = ""
    try:  # 영업 도구(블렌디드 견적·수익 계산기) - 관리 탭 전용
        sales_html = __import__("training_plan").build_quote(sec)
    except Exception as e:
        print(f"[경고] 영업 도구 섹션 실패: {type(e).__name__}: {str(e)[:120]}")
        sales_html = ""
    ga = {"hot": "", "price": "", "delay": "", "order": ""}
    try:  # 고도화 4종(핫토픽 선점·가격 포지셔닝·지연 경보·발주 예측) - 관리 탭 전용
        gm = __import__("growth_alerts")
        for k, fn in (("hot", gm.hot_alert), ("price", gm.price_position), ("delay", gm.delay_alert), ("order", gm.order_forecast)):
            try:
                ga[k] = fn(sec)
            except Exception as e:  # 한 섹션 오류가 나머지를 막지 않게
                print(f"[경고] 관리 탭 {k} 섹션 실패: {type(e).__name__}: {str(e)[:120]}")
    except Exception as e:  # noqa: BLE001
        print(f"[경고] growth_alerts 로드 실패: {type(e).__name__}")
    bodies = {}  # 칸별 본문 — 맨 위 '이 칸 해석' 카드 비교용(admin_guide)

    def pane(k, body, on=False):
        bodies[k] = body
        h = HOST_OF.get(k)
        if h:  # 묶인 칸: 맨 위에 칸 안 탭
            body = ("<div class='adm-in' role='group' aria-label='" + MLAB[h] + " 안 탭'>"
                    + "".join(f"<button type='button' data-in='{m}' aria-pressed='{str(m == k).lower()}' onclick='admPane(\"{m}\")'>{lab_of.get(m, m)}</button>"
                              for m in MERGE[h][1] if m in lab_of) + "</div>" + body)
        return f"<div class='adm-pane' data-pane='{k}'{'' if on else ' hidden'}><!--ADMG:{k}-->{body}</div>"
    actions = ('<section class="panel"><div class="panel-head"><div><p class="panel-title">이번 주 할 일</p>'
               '<p class="panel-desc">모집 경보 · 재계약 접촉 · 청구 누락 · 입찰 결과 미기재 · 집합연수 준비를 마감 순으로. 누르면 해당 화면으로 이동합니다(관리자 전용).</p></div></div>'
               '<div id="admActions"></div></section>')
    comp = sec("경쟁사 변화 감지 (대표 전용)", "경쟁사 홈페이지 이벤트·신규 과정·나라장터 계약을 매일 비교해 새로 생긴 것만 모았습니다. 신호별 대응안을 함께 붙였습니다.",
               '<div id="admComp"><p style="color:var(--muted);font-size:13px;">데이터를 불러오는 중이거나 아직 수집 전입니다.</p></div>')
    sys_html = (""
            + sec("데이터 연계 다이어그램 (상세)", f"소스 → 수집 스크립트(저장 위치) → 분석 모듈 → 화면. 소스 테두리 색 = 마지막 실행 상태(초록 정상·주황 주의·회색 대기). 상자에 마우스를 올리면 스크립트·저장 파일·키 이름이 보이고, 오른쪽 탭을 누르면 이동합니다. 생성 {now} KST",
                  f'<div style="overflow-x:auto;">{diagram(st)}</div>')
            + sec("업무 플로우 실시간 현황", "지금 각 업무 단계에 몇 건이 있는지(콘텐츠DT·입찰DT·정산관리·26운영(블렌디드)·운영DT·영업소통DT).", live_board())
            + sec("업무 플로우 × 시스템 연계", "연수개발 · B2G 판매 · B2C·학교 판매 · 오프라인 연수 4개 업무 플로우를 단계별로 옮기고, 각 단계에서 쓰는 대시보드 화면과 아직 시스템 밖인 부분(갭)을 붙였습니다. 화면 쪽 패널 제목 옆 '업무' 배지도 같은 연계표에서 나옵니다.",
                  __import__("workflows").render())
            + sec("소스별 실행 상태", "마지막 수집일·건수·상태. 키는 GitHub Secret 이름만 표시합니다.",
                  f"<div class='tbl-wrap'><table><thead><tr><th>소스</th><th>키(시크릿 이름)</th><th class='num'>건수</th><th>마지막</th><th>상태</th><th>메모</th></tr></thead><tbody>{src_rows}</tbody></table></div>")
            + sec("배포 파이프라인 실행 순서", "deploy.yml 을 그대로 읽은 결과입니다(코드가 바뀌면 이 표도 자동으로 바뀝니다). '계속' = 실패해도 다음 단계 진행, '중단' = 실패 시 배포 중단.",
                  f"<div class='tbl-wrap'><table><thead><tr><th class='num'>#</th><th>구분</th><th>단계</th><th>스크립트</th><th>시크릿</th><th class='num'>상한(분)</th><th>실패 시</th></tr></thead><tbody>{step_rows}</tbody></table></div>")
            + sec("누적 데이터(history/)", "매일 배포 끝에 저장소로 커밋되는 누적 파일과 현재 행 수.",
                  f"<div class='tbl-wrap'><table><thead><tr><th>파일</th><th>내용</th><th class='num'>행</th></tr></thead><tbody>{hist_rows}</tbody></table></div>")
            + sec("실행 일정 · 안전장치", "",
                  "<div style='display:grid;grid-template-columns:repeat(auto-fit,minmax(360px,1fr));gap:16px;'>"
                  + "<div><h4>일정</h4><table><tbody>" + "".join(f"<tr><td style='white-space:nowrap;'><b>{E(a)}</b></td><td>{E(b)}</td></tr>" for a, b in sched) + "</tbody></table></div>"
                  + "<div><h4>안전장치</h4><table><tbody>" + "".join(f"<tr><td style='white-space:nowrap;'><b>{E(a)}</b></td><td>{E(b)}</td></tr>" for a, b in guards) + "</tbody></table></div></div>"))
    try:
        ah = __import__("app_home")
        apps = ah.personal_apps()
        home_html = ah.build({k: v for k, v in panes if k not in ("home", "apps")}, _live_tiles(), apps, ah.system_status())
        store_html = ah.build_store(apps)
    except Exception as e:  # 앱 홈 오류가 관리 탭 전체를 막지 않게(탭 줄은 그대로)
        print(f"[경고] 앱 홈 실패: {type(e).__name__}: {str(e)[:120]}")
        home_html = store_html = ""
    out_html = (css + '<div class="adm adm-2d">' + nav + '<div class="adm-main">' + links_bar
            + pane("home", _safe_build("admin_flow", sec) + adm_map + home_html, True)
            + pane("pano", _safe_wb("weekly_delta", sec) + _safe_build("daily_panorama", sec))
            + pane("msgs", _safe_build("owner_messages", sec))
            + pane("notes", _safe_build("notes_book", sec))
            + pane("exec", tp_html + blocks["targets"] + mg_exec + extra["weekly"] + extra["budget"] + '<div id="admExec"><p style="color:var(--muted);font-size:13px;">경영 종합을 불러오는 중입니다.</p></div>')
            + pane("decide", _safe_ip("questions", sec) + blocks["decide"] + cand_html + ob_hand)
            + pane("weekly", weekly_html)
            + pane("schedule", schedule_html)
            + pane("actions", _safe_wb("first5", sec) + _safe_wb("weekly_delta", sec) + _safe_wb("report_draft", sec) + ob_act + aio_act + actions + extra["roles"] + mg_settle + quick_links())
            + pane("comp", _safe_ns("build_share", sec) + _safe_ns("build_promo", sec) + _safe_ip("rival_next", sec) + _safe_comp(sec) + mg_comp + comp)
            + pane("flow", _safe_ip("monday", sec) + _safe_build("flow_chain", sec))
            + pane("partners", _safe_part(sec))
            + pane("cwatch", _safe_cs("build_watch", sec))
            + pane("tinf", _safe_build("teacher_influencer", sec))
            + pane("ipool", _safe_build("instructor_pool", sec))
            + pane("sbv2", _safe_build("sambridge_v2", sec))
            + pane("edu", _safe_build("season_watch", sec) + ga["order"] + ow_html + ins_edu)
            + pane("strat", ga["delay"] + _safe_build("ground_view", sec) + strat_html)
            + pane("samall", samall_html)
            + pane("b2c", b2c_html + ga["hot"] + ga["price"])
            + pane("branch", '<div id="admBranchScore"><p style="color:var(--muted);font-size:13px;">총판 성적표를 불러오는 중입니다.</p></div>' + bs27_html)
            + pane("tb3", _safe_ip("stage_balance", sec) + tb3_html)
            + pane("sales", sales_html)
            + pane("rebuy", _safe_wb("launch_pack", sec) + _safe_radar(sec) + _safe_build("rebuy_candidates", sec) + _safe_ip("contact_map", sec))
            + pane("mkt", _safe_build("mkt_trends", sec) + ob_mkt)
            + pane("ga4", _safe_build("ga4_view", sec))
            + pane("aiops", aiops_html)
            + pane("cpl", cpl_html)
            + pane("plan", quick_links(plan=True) + _safe_cs("build_plan", sec) + _safe_ns("build_sammade", sec) + extra["plan27"] + extra["long"] + f'<div id="admPlan">{plan_html}</div>')
            + pane("sys", f"<div id='admSys'></div>{ins_ops}{sys_html}")
            + pane("intel", _safe_build("strategy_intel", sec))
            + pane("vizm", _safe_build("cp_viz", sec))
            + pane("salesx", _safe_build("sales_analysis", sec))
            + pane("vizx", _safe_build("viz_more", sec))
            + pane("qa", _safe_build("quality_report", sec))
            + pane("board", _safe_build("board_room", sec))
            + pane("usage", _safe_build("usage_kpi", sec))
            + pane("keys", _safe_build("usage_report", sec) + _safe_build("key_status", sec))
            + pane("cfops", _safe_build("cf_ops", sec))
            + pane("cgplan", _safe_build("cg_plan", sec))
            + pane("passport", _safe_build("monthly_passport", sec))
            + pane("kpi", _safe_wb("kpi_lead", sec) + _safe_build("core_kpi", sec))
            + pane("dflow", _safe_ck_flow(sec))
            + pane("ledger", _safe_build("data_ledger", sec))
            + pane("tseg", _safe_build("teacher_segments", sec))
            + pane("member", _safe_build("member_view", sec))
            + pane("orgw", _safe_build("teacher_org_view", sec))
            + pane("snsw", _safe_build("sns_watch", sec))
            + pane("pulse", _safe_build("teacher_pulse_view", sec) + _safe_build("teacher_makers_view", sec))
            + pane("sido1", "<div class='sido1-host' data-mode='admin'><p class='n' style='color:var(--muted)'>시도를 고르면 발주·예산·학교·자사 실적·총판·교과서 채택·뉴스를 한 장으로 모읍니다.</p></div>")
            + pane("bud27", _safe_build("budget_view", sec))
            + pane("authors", _safe_build("textbook_authors", sec))
            + pane("studio", _safe_build("proposal_studio_view", sec))
            + pane("apps", store_html)
            + "</div></div>")
    try:  # 칸마다 맨 위 '🧭 이 칸 해석'(고정 설명 + 어제 대비 변화: 공개 칸은 AI 초안, 내부 칸은 규칙 문장)
        ag = __import__("admin_guide")
        for k, card in ag.cards(bodies, lab_of).items():
            out_html = out_html.replace(f"<!--ADMG:{k}-->", card, 1)
        out_html = ag.CSS + out_html
    except Exception as e:  # noqa: BLE001  - 해석 카드 오류가 관리 탭 전체를 막지 않게
        print(f"[경고] 관리 해석 카드 실패: {type(e).__name__}: {str(e)[:120]}")
    return re.sub(r"<!--ADMG:[a-z0-9]+-->", "", out_html)


def encrypted_blob(exec_sources=None):
    """ADMIN_PASSWORD 가 있으면 {s,i,c,n} 암호문, 없으면 None(내용 미게시)."""
    pw = os.environ.get("ADMIN_PASSWORD", "").strip()
    if not pw:
        return None
    try:
        return _encrypt(build_html(exec_sources), pw)
    except Exception as e:  # 암호화 실패가 대시보드 조합 전체를 막지 않게(내용은 싣지 않음)
        print(f"[경고] 관리 탭 암호화 실패: {str(e)[:120]}")
        return None


def encrypted_json(obj):
    """대표 전용 데이터(경영 종합·AI 해석·경쟁사 감지)를 관리 비밀번호로 암호화. 비밀번호가 없으면 None(미게시)."""
    pw = os.environ.get("ADMIN_PASSWORD", "").strip()
    if not pw:
        return None
    try:
        return _encrypt(json.dumps(obj, ensure_ascii=False, default=str), pw)
    except Exception as e:
        print(f"[경고] 대표 전용 데이터 암호화 실패: {str(e)[:120]}")
        return None


def _encrypt(text, pw):
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
    from security_check import SECRET
    import re as _re
    e = lambda b: base64.b64encode(b).decode()
    salt = os.urandom(16)
    key = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=ITER).derive(pw.encode())
    # 암호문(base64)은 무작위라 가끔 비밀값 패턴(예: AIza…)과 우연히 같은 글자열이 생겨 배포 전 보안 점검에 걸린다.
    # 점검은 그대로 두고, 그런 경우 새 IV 로 다시 암호화한다(내용·강도는 같음).
    for _ in range(20):
        iv = os.urandom(12)
        c = e(AESGCM(key).encrypt(iv, text.encode("utf-8"), None))
        if not any(_re.search(rx, c) for rx in SECRET.values()):
            break
    return {"s": e(salt), "i": e(iv), "c": c, "n": ITER}


if __name__ == "__main__":
    import sys
    out = sys.argv[1] if len(sys.argv) > 1 else "live/admin_preview.html"
    Path(out).write_text("<meta charset=utf-8>" + build_html(), encoding="utf-8")
    print("admin preview ->", out)
