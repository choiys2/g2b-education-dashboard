"""📌 지시·방향 기록 — 관리 탭 전용(사용자 결정 2026-12-10).

 - 원본: 비공개 저장소 strategy_room/messages.json (채팅으로 전달 → Claude 가 한 건씩 추가). 공개 저장소·history 에 본문을 쓰지 않는다.
 - 메시지마다 핵심어로 누적 공개 자료(입찰·발주계획·경쟁사·교육청·뉴스·대학)를 매일 다시 찾아 '관련 근거'를 붙인다.
 - '교원 대상 교육사업' 기회 지도: 유형별 수요 근거(건수·금액)와 우리·경쟁사 과정 수를 나란히 놓는다.
규칙 기반(AI 호출 0회). 외부 텍스트는 모두 이스케이프.
"""
import html
import json
import os
import re
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
H = HERE / "history"
KST = timezone(timedelta(hours=9))
E = html.escape

# '교원 대상 교육사업'으로 넓혔을 때의 사업 유형(제목 정규식)
OPP = [
    ("직무·자격연수 콘텐츠", "기존 본업", r"직무연수|자격연수|원격연수|학점|차시"),
    ("위탁 집합·블렌디드 운영", "운영 대행", r"집합연수|위탁\s?(운영|교육)|블렌디드|워크숍|캠프|숙식|시설\s?임차"),
    ("선도교원·리더 양성", "고단가 과정", r"선도\s?교원|핵심\s?교원|리더|수석교사|교감|교장|전문적\s?학습공동체|전학공"),
    ("컨설팅·코칭·수업나눔", "서비스형", r"컨설팅|코칭|멘토링|수업\s?나눔|장학|수업\s?공개|수업\s?혁신"),
    ("진단·평가·인증", "신규 수익원", r"진단|인증|자격증|검정|평가\s?(도구|문항|역량)|역량\s?평가"),
    ("교재·교구·학습준비물 연계", "그룹 시너지", r"교구|교재|학습\s?준비물|키트|교과서|도서"),
    ("AI·플랫폼·구독", "반복 매출", r"플랫폼|구독|AI\s?(도구|튜터|활용)|에듀테크|LMS|디지털\s?교과"),
    ("예비교원·대학 연계", "파이프라인", r"예비\s?교원|교대|교육대|사범|교원\s?양성|임용|신규\s?교사|신규\s?임용"),
    ("행사·포럼·공모전", "브랜드·접점", r"포럼|박람회|세미나|컨퍼런스|콘퍼런스|공모전|페스티벌|축제|성과\s?공유"),
    ("교원 회복·복지", "B2C 확장", r"힐링|치유|마음\s?건강|교원\s?회복|마음\s?회복|소진|번아웃|웰빙|교권\s?보호"),
    ("해외·국제 교류", "장기 옵션", r"해외|국제|글로벌|교류|연수단|K-?교육"),
]
TEACH = re.compile(r"교원|교사|교직원|선생님|직무|자격연수|교감|교장|장학|연수")
STOP = {"교원", "대상", "사업", "교육", "연수", "제공", "범위", "깊이", "다양", "기회", "역할", "부여", "확대", "새롭게", "정의", "통해"}


def today():
    return datetime.now(KST).date()


def _private():
    env = os.environ.get("PRIVATE_DATA_DIR", "").strip()
    for d in ([Path(env)] if env else []) + [HERE / "_private", HERE / "private.local"]:
        if d.is_dir():
            return d
    return None


def _json(p, d=None):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except Exception:
        return d


def _jsonl(name):
    try:
        return [json.loads(l) for l in (H / name).read_text(encoding="utf-8").splitlines() if l.strip()]
    except Exception:
        return []


def messages():
    d = _private()
    rows = _json(d / "strategy_room" / "messages.json", []) if d else []
    return sorted([r for r in rows or [] if isinstance(r, dict) and r.get("text")], key=lambda r: r.get("date", ""), reverse=True)


def _won(a):
    try:
        a = float(a)
    except Exception:
        return "-"
    return f"{a / 1e8:,.1f}억" if a >= 1e8 else f"{a / 1e4:,.0f}만"


def _https(u):
    return u if isinstance(u, str) and u.startswith("https://") else ""


def corpus(days=365):
    """누적 공개 자료를 한 줄씩(출처, 날짜, 제목, 링크, 금액)으로 편다."""
    since = (today() - timedelta(days=days)).isoformat()
    out = []
    for r in _jsonl("training_bids.jsonl"):
        out.append(("연수 입찰", r.get("d", ""), r.get("t", ""), r.get("u", ""), r.get("a")))
    for r in _jsonl("order_plans.jsonl"):
        out.append(("발주계획", r.get("d", ""), r.get("t", ""), "", r.get("a")))
    for r in _jsonl("competitor_new_courses.jsonl"):
        out.append(("경쟁사 신규 강좌", r.get("first_seen", ""), f"[{r.get('company', '')}] {r.get('title', '')}", r.get("url", ""), None))
    for r in _jsonl("competitor_events.jsonl"):
        out.append(("경쟁사 이벤트", r.get("first_seen", ""), f"[{r.get('company', '')}] {r.get('title', '')}", "", None))
    for r in _jsonl("org_watch.jsonl"):
        out.append(("경쟁사 수주", r.get("date", ""), f"[{r.get('org', '')}] {r.get('t', '')}", "", r.get("amount")))
    for r in _jsonl("competitor_wins.jsonl"):
        out.append(("경쟁사 수주", r.get("date", ""), f"[{r.get('competitor', '')}] {r.get('course', '')}", "", r.get("amount")))
    for r in _jsonl("edu_office_signals.jsonl"):
        dd = r.get("d", "")
        out.append(("교육청 소식", dd[:10] if re.match(r"\d{4}-", dd) else "", r.get("t", ""), r.get("u", ""), None))
    R = _json(H / "edutech_radar.json", {}) or {}
    for it in R.get("items") or []:
        out.append(("뉴스·정책", (it.get("date") or "")[:10], it.get("title", ""), it.get("orig") or it.get("url", ""), None))
    for k, v in ((_json(H / "partner_news.json", {}) or {}).get("items") or {}).items():
        for x in v.get("items") or []:
            out.append(("대학·기업 소식" if v.get("kind") == "univ" else "교육기업 소식", x.get("d", ""), x.get("t", ""), x.get("u", ""), None))
    return [r for r in out if r[2] and (not r[1] or r[1] >= since)]


def evidence(keywords, C, top=3):
    rx = re.compile("|".join(re.escape(k) for k in keywords if k), re.I) if keywords else None
    if not rx:
        return {}
    by = {}
    for src, d, t, u, a in C:
        if rx.search(t):
            by.setdefault(src, []).append((d, t, u, a))
    return {s: sorted(v, key=lambda x: x[0] or "", reverse=True) for s, v in by.items()}


def opp_map(C):
    cat = (_json(H / "competitor_course_catalog.json", {}) or {}).get("companies") or {}
    rows = []
    for name, kind, rx in OPP:
        r = re.compile(rx)
        hits = [x for x in C if r.search(x[2])]
        seen, dem = set(), []
        for x in hits:  # 입찰·발주만, 교원 대상만, 재공고·중복 한 번만
            if x[0] not in ("연수 입찰", "발주계획") or not TEACH.search(x[2]) or re.search(r"통학|버스|공사|설계용역|ERP|급식|청소|경비|임대차|물품|영어체험|학생\s?해외|어학연수", x[2]) or (re.search(r"학생|학부모|청소년|아동", x[2]) and not re.search(r"교원|교사|교직원", x[2])):
                continue
            key = re.sub(r"\(.*?\)|\s|재공고|새로공고|긴급|\d{4}\.?|년도?", "", x[2])[:40]
            if key not in seen:
                seen.add(key)
                dem.append(x)
        amt = sum(float(x[4] or 0) for x in dem)
        comp = Counter(x[0] for x in hits if x[0].startswith("경쟁사"))
        sig = sum(1 for x in hits if x[0] in ("교육청 소식", "뉴스·정책", "대학·기업 소식", "교육기업 소식"))
        own = sum(1 for c in (cat.get("비바샘연수원") or {}).get("courses") or [] if r.search(c.get("title") or ""))
        riv = max([sum(1 for c in (v.get("courses") or []) if r.search(c.get("title") or "")) for k, v in cat.items() if k != "비바샘연수원"] or [0])
        if dem and own == 0:
            tag = "수요 있음·우리 과정 없음"
        elif dem and riv > own * 2:
            tag = "수요 있음·경쟁사 우세"
        elif len(dem) >= 5:
            tag = "수요 큼"
        elif sig >= 5:
            tag = "관심 상승"
        else:
            tag = "탐색"
        rows.append({"name": name, "kind": kind, "dem": len(dem), "amt": amt, "comp": sum(comp.values()), "sig": sig, "own": own, "riv": riv, "tag": tag,
                     "ex": sorted(dem, key=lambda x: -(float(x[4] or 0)))[:2]})
    return sorted(rows, key=lambda r: (-r["amt"], -r["dem"]))


CSS = """<style>
.om-c{border:1px solid var(--border);border-left:4px solid #0f6cbd;border-radius:12px;padding:13px 15px;margin-bottom:12px}
.om-c .hd{display:flex;gap:8px;flex-wrap:wrap;align-items:baseline;font-size:12.5px;color:var(--muted)}
.om-c .hd b{color:inherit;font-size:13px}
.om-c blockquote{margin:8px 0;padding:8px 12px;border-left:3px solid var(--border);font-size:14px;line-height:1.7}
.om-kw{display:flex;flex-wrap:wrap;gap:5px;margin:6px 0}
.om-kw span{font-size:12px;padding:1px 8px;border-radius:999px;background:color-mix(in srgb,#0f6cbd 12%,transparent);color:#0f6cbd;font-weight:700}
.om-ev{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:8px;margin-top:8px}
.om-ev div{border:1px solid var(--border);border-radius:9px;padding:7px 10px;font-size:12.5px;line-height:1.55}
.om-ev ul{margin:3px 0 0;padding-left:16px}
.om-ev a{color:inherit;text-decoration:none;border-bottom:1px dotted var(--muted)}
.om-fu{font-size:13px;margin-top:8px}
.om-t{width:100%;border-collapse:collapse;font-size:12.8px}
.om-t th,.om-t td{padding:6px 7px;border-bottom:1px solid var(--border);text-align:left;vertical-align:top}
.om-t .n{text-align:right;font-variant-numeric:tabular-nums}
.om-tag{font-size:11.5px;font-weight:800;padding:1px 7px;border-radius:999px;white-space:nowrap}
</style>"""
TAGC = {"수요 있음·우리 과정 없음": "#b91c1c", "수요 있음·경쟁사 우세": "#c2410c", "수요 큼": "#0f6cbd", "관심 상승": "#0e7a6e", "탐색": "#64748b"}


def needs():
    d = _private()
    j = _json(d / "strategy_room" / "needs_ideas.json", {}) if d else {}
    return j if isinstance(j, dict) else {}


def _needs_html(O):
    j = needs()
    rows = [r for r in j.get("items") or [] if isinstance(r, dict) and r.get("need")]
    if not rows:
        return "<p style='color:var(--muted);font-size:13px'>데이터 준비 중</p>"
    tag = {r["name"]: r["tag"] for r in O}
    rows.sort(key=lambda r: (r.get("prio", "Z"), r.get("who", "")))
    tr = []
    for r in rows:
        u = _https(r.get("url"))
        ev = E(r.get("evidence", "")) + (f" <a href='{E(u)}' target='_blank' rel='noopener noreferrer'>원문</a>" if u else "")
        t = tag.get(r.get("opp"))
        tg = (f"<span class='om-tag' style='color:{TAGC[t]};background:color-mix(in srgb,{TAGC[t]} 12%,transparent)'>{E(t)}</span>") if t in TAGC else ""
        pc = "#b91c1c" if r.get("prio") == "A" else "#64748b"
        tr.append(f"<tr><td><b style='color:{pc}'>{E(r.get('prio', ''))}</b></td><td><b>{E(r.get('who', ''))}</b></td>"
                  f"<td>{E(r.get('need', ''))}<div style='font-size:11.5px;color:var(--muted);margin-top:3px'>{ev}</div></td>"
                  f"<td>{E(r.get('idea', ''))}</td><td>{E(r.get('opp', ''))}<div style='margin-top:3px'>{tg}</div></td></tr>")
    na = sum(1 for r in rows if r.get("prio") == "A")
    return (f"<p style='font-size:13px;margin:0 0 8px'>외부 니즈 <b>{len(rows)}건</b> · 우선 검토(A) <b>{na}건</b> · 기준일 {E(j.get('updated', ''))}</p>"
            "<div class='tbl-wrap'><table class='om-t'><thead><tr><th>등급</th><th>대상</th><th>니즈·근거</th><th>교원 대상 교육사업 아이디어</th><th>기회 유형·지도 신호</th></tr></thead><tbody>"
            + "".join(tr) + "</tbody></table></div>"
            "<p style='font-size:12px;color:var(--muted);margin:8px 0 0'>공개 보도·조사 수치를 인용했습니다. 조사 주체·표본은 원문을 확인하세요. "
            "오른쪽 신호는 위 사업 기회 지도의 같은 유형 판정입니다 — 'A + 수요 있음·우리 과정 없음'이 첫 기획 대상입니다.</p>")


PLAN_F = (("target", "🎯 대상·규모"), ("product", "📦 상품"), ("cost", "🧱 진입 비용"), ("channel", "🛣️ 판로"), ("timeline", "🗓️ 일정"), ("kpi", "📏 KPI"), ("risk", "⚠️ 리스크"))


STAGES = ("탐색", "기획", "제안", "수주")


def tracks(today=None):
    """기획서 실행 추적: (아이디어, 단계, 담당, 다음 날짜, 다음 할 일, 남은 일수) — 판세 '오늘 볼 것'도 이걸 쓴다."""
    from datetime import date as _d
    today = today or _d.today()
    out = []
    for r in needs().get("items") or []:
        t = r.get("track") if isinstance(r, dict) else None
        if isinstance(t, dict) and t.get("next"):
            try:
                left = (_d.fromisoformat(t["next"]) - today).days
            except ValueError:
                continue
            out.append((r.get("idea", ""), t.get("stage", ""), t.get("owner", ""), t["next"], t.get("next_action", ""), left))
    return sorted(out, key=lambda x: x[5])


def _stage_bar(st):
    return "<div style='display:flex;gap:3px;margin:6px 0'>" + "".join(
        f"<span style='flex:1;text-align:center;font-size:11px;padding:2px 0;border-radius:6px;"
        + ("background:#b91c1c;color:#fff;font-weight:800" if s == st else ("background:color-mix(in srgb,#b91c1c 15%,transparent)" if STAGES.index(s) < (STAGES.index(st) if st in STAGES else 0) else "background:var(--border)"))
        + f"'>{s}</span>" for s in STAGES) + "</div>"


def _plans_html(O):
    rows = [r for r in needs().get("items") or [] if isinstance(r, dict) and isinstance(r.get("plan"), dict)]
    if not rows:
        return "<p style='color:var(--muted);font-size:13px'>데이터 준비 중</p>"
    M = {r["name"]: r for r in O}
    cards = []
    for r in rows:
        pl, m = r["plan"], M.get(r.get("opp")) or {}
        live = (f"지도 현황(매일 갱신) — 입찰·발주 {m.get('dem', 0)}건 · {_won(m['amt']) if m.get('amt') else '-'} · 우리 과정 {m.get('own', 0)} · 경쟁사 최다 {m.get('riv', 0)} · {m.get('tag', '')}") if m else ""
        cards.append("<div class='om-c' style='border-left-color:#b91c1c'><div class='hd'><b>" + E(r.get("idea", "")) + "</b></div>"
                     + f"<div style='font-size:12px;color:var(--muted);margin:4px 0'>{E(r.get('who', ''))} · {E(r.get('opp', ''))}" + (f" · {E(live)}" if live else "") + "</div>"
                     + (lambda t: (_stage_bar(t.get("stage")) + f"<div style='font-size:12.5px;margin-bottom:6px'><b>담당</b> {E(t.get('owner', '-'))} · <b>다음</b> {E(t.get('next', '-'))} — {E(t.get('next_action', ''))}</div>") if t else "")(r.get("track") if isinstance(r.get("track"), dict) else None)
                     + "<table class='om-t'>" + "".join(f"<tr><th style='width:110px'>{lab}</th><td>{E(pl.get(k, '-'))}</td></tr>" for k, lab in PLAN_F) + "</table></div>")
    return ("<div style='display:grid;grid-template-columns:repeat(auto-fit,minmax(420px,1fr));gap:10px'>" + "".join(cards) + "</div>"
            "<p style='font-size:12px;color:var(--muted);margin:8px 0 0'>규모·비용 중 '추정'은 공개 수치 기반 가정입니다. 지도 현황 줄은 누적 자료로 매일 다시 계산됩니다.</p>")


def _li(d, t, u, a):
    u = _https(u)
    body = f"<a href='{E(u)}' target='_blank' rel='noopener noreferrer'>{E(t[:60])}</a>" if u else E(t[:60])
    tail = " · ".join(x for x in ((d or "")[5:], _won(a) if a else "") if x)
    return f"<li>{body}{(' <small>' + E(tail) + '</small>') if tail else ''}</li>"


def build(sec=None):
    sec = sec or (lambda t, d, b: f"<section class='panel'><p class='panel-title'>{t}</p><p class='panel-desc'>{d}</p>{b}</section>")
    M = messages()
    C = corpus()
    cards = []
    for m in M:
        kws = [k for k in (m.get("keywords") or []) if k and k not in STOP]
        ev = evidence(kws, C)
        evh = "".join(f"<div><b>{E(src)}</b> {len(v)}건<ul>" + "".join(_li(*x) for x in v[:3]) + "</ul></div>"
                      for src, v in sorted(ev.items(), key=lambda kv: -len(kv[1])))
        fu = m.get("follow") or []
        cards.append(
            "<div class='om-c'><div class='hd'><b>" + E(m.get("date", "")) + "</b>"
            + (f"<span>{E(m.get('from'))}</span>" if m.get("from") else "") + (f"<span>· {E(m.get('status'))}</span>" if m.get("status") else "")
            + (f"<span>· {E(m.get('title'))}</span>" if m.get("title") else "") + "</div>"
            + f"<blockquote>{E(m.get('text', ''))}</blockquote>"
            + ("<div class='om-kw'>" + "".join(f"<span>#{E(k)}</span>" for k in kws) + "</div>" if kws else "")
            + (f"<div class='om-fu'><b>후속 과제</b><ol>" + "".join(f"<li>{E(x)}</li>" for x in fu) + "</ol></div>" if fu else "")
            + (("<div style='font-size:12.5px;color:var(--muted);margin-top:6px'>관련 근거 — 누적 자료(최근 1년)에서 핵심어로 찾은 결과, 매일 다시 찾습니다.</div><div class='om-ev'>" + evh + "</div>") if evh else "")
            + "</div>")
    msg_html = "".join(cards) or "<p style='color:var(--muted);font-size:13px'>데이터 준비 중 — 받은 메시지를 채팅으로 전달하면 여기에 쌓입니다.</p>"

    O = opp_map(C)
    trs = "".join(
        f"<tr><td><b>{E(r['name'])}</b><div style='font-size:11.5px;color:var(--muted)'>{E(r['kind'])}</div></td>"
        f"<td class='n'>{r['dem']}</td><td class='n'>{_won(r['amt']) if r['amt'] else '-'}</td><td class='n'>{r['comp']}</td><td class='n'>{r['sig']}</td>"
        f"<td class='n'>{r['own']}</td><td class='n'>{r['riv']}</td>"
        f"<td><span class='om-tag' style='color:{TAGC[r['tag']]};background:color-mix(in srgb,{TAGC[r['tag']]} 12%,transparent)'>{E(r['tag'])}</span>"
        + ("<div style='font-size:11.5px;color:var(--muted);margin-top:3px'>" + E(" / ".join(f"{x[2][:28]} {_won(x[4])}" for x in r["ex"])) + "</div>" if r["ex"] else "")
        + "</td></tr>" for r in O)
    opp_html = ("<div class='tbl-wrap'><table class='om-t'><thead><tr><th>사업 유형</th><th class='n'>입찰·발주</th><th class='n'>금액</th><th class='n'>경쟁사 움직임</th>"
                "<th class='n'>정책·소식</th><th class='n'>우리 과정</th><th class='n'>경쟁사 최다</th><th>신호</th></tr></thead><tbody>" + trs + "</tbody></table></div>"
                "<p style='font-size:12px;color:var(--muted);margin:8px 0 0'>최근 1년 누적 자료의 제목을 유형별 핵심어로 분류한 근거 수입니다. 한 건이 여러 유형에 들 수 있고, 금액은 입찰·발주계획만 합산합니다. "
                "'수요 있음·우리 과정 없음'이 사업 기획자의 첫 검토 대상입니다.</p>")
    return (CSS + sec("📌 받은 지시·방향", f"채팅으로 전달한 메시지를 날짜순으로 쌓고, 핵심어로 누적 자료에서 관련 근거를 붙입니다. {len(M)}건", msg_html)
            + sec("🗺️ 사업 기회 지도 — '교원 대상 교육사업'으로 넓혀 보기", "연수 콘텐츠 밖으로 사업 범위를 넓혔을 때 유형별 수요(입찰·발주)·경쟁사 움직임·정책 신호와 우리·경쟁사 과정 수를 나란히 봅니다.", opp_html)
            + sec("🌐 사회 니즈 → 아이디어 — 예비교사·학교·학부모·수험생·사회", "우리 데이터 밖, 사회 전반에서 드러난 니즈를 교원 대상 교육사업 아이디어로 바꿔 사업 기회 유형에 연결했습니다.", _needs_html(O))
            + sec("📄 1쪽 기획서 — 바로 기획할 4건", "A 등급 + '수요 있음·우리 과정 없음' 겹치는 아이디어의 대상·상품·비용·판로·일정·KPI·리스크.", _plans_html(O)))


if __name__ == "__main__":
    out = HERE / "_om_preview.html"
    out.write_text("<meta charset='utf-8'><div style='--border:#ddd;--muted:#666;font-family:sans-serif;max-width:1200px;margin:auto'>" + build() + "</div>", encoding="utf-8")
    print("미리보기:", out)
