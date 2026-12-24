#!/usr/bin/env python3
"""점검 리포트: proposal.json × spec.json × render_report → qa_report.json + 점검리포트 PDF.

  python -m proposal_studio.qa <proposal.json> <spec.json> <출력폴더> [--theme story]

점검(심각도 H=제출 불가 수준, M=감점 위험, L=다듬기):
  목차 누락(H) · 필수 요구사항 키워드 누락(H) · 쪽수 한도 초과(H) · 빈칸/자리표시(H) · 금지 표현·구조(H)
  수치 불일치(H) · 페이지 넘침(H) · 배점 대비 분량 부족(M) · 모호한 표현(M) · 이미지 자리(L)
준비도 점수 = 100 - 8·H - 3·M - 1·L (최저 0). 사람 판단(전략 품질)은 점수에 넣지 않는다.
"""
import json
import re
import sys
from pathlib import Path

from . import render

PLACEHOLDER = re.compile(r"0000|○○|XX|TODO|TBD|\?\?|＊＊|미정\)|\[확인\]|\[작성\]")
# AI 티 문체(한국어 윤문 규칙 중 제안서 개조식에 맞는 것만, 2026-12-12)
STYLE = [
    ("번역투", re.compile(r"에\s*대해서?|[을를]\s*통(해|하여)|에\s*있어서?|[와과]\s*관련하여|되어진|[을를]\s*가지고\s*있")),
    ("과장어", re.compile(r"혁신적|획기적|압도적|파격적|극대화|시너지|패러다임|원스톱|초격차")),
    ("AI 관용구", re.compile(r"결론적으로|시사하는\s*바|주목할\s*만|본질적으로|핵심적으로|지금이야말로|할\s*때다|이를\s*통해|나아가|아울러|더욱이")),
    ("가능 표현", re.compile(r"할\s*수\s*있(음|다|습니다)")),
    ("장식", re.compile(r"[\U0001F300-\U0001FAFF\u2600-\u27BF]|—")),
]
VAGUE = re.compile(r"(할|될|있을)\s*수도\s*있|가능하다|가능할 것|고려하고\s*있|검토\s*(중|예정)|노력하겠|추진할 예정|최대한|가급적|필요시")
SEV_W = {"H": 8, "M": 3, "L": 1}


def _texts(x):
    if isinstance(x, str):
        yield x
    elif isinstance(x, dict):
        for k, v in x.items():
            if k not in ("type", "src", "icon", "cols", "widths", "center", "ratio", "height", "on", "alt"):
                yield from _texts(v)
    elif isinstance(x, list):
        for v in x:
            yield from _texts(v)


def _prose(pages):
    """문체 점검용 글: 설문지(form) 문항과 큰따옴표 인용(학생·교사 말)은 뺀다. 2026-12-13"""
    keep = [{**pg, "blocks": [b for b in pg.get("blocks", []) if b.get("type") != "form"]} for pg in pages]
    return re.sub(r'"[^"\n]{1,80}"|“[^”\n]{1,80}”', "", "\n".join(_texts(keep)))


def _has(kw, text):
    """띄어쓰기 차이는 무시하고 찾는다('과업 범위' = '과업범위')."""
    return bool(re.search(kw, text) or re.search(kw.replace(" ", ""), re.sub(r"\s+", "", text)))


def _blocks(bl):
    for b in bl:
        yield b
        if b.get("type") == "columns":
            for col in b.get("cols", []):
                yield from _blocks(col)


def _texts_list(secs_or_pages):
    """logic_check 용: 절/쪽 목록 → 글 조각 목록"""
    return [t for x in secs_or_pages for t in _texts(x)]


def sections(doc):
    out = []
    for ci, ch in enumerate(doc["chapters"]):
        for si, sec in enumerate(ch["sections"]):
            sid = sec.get("id") or f"{ci + 1}.{si + 1}"
            pages = sec.get("pages", [])
            out.append({"id": sid, "title": sec["title"], "chapter": ch["title"], "pages": len([p for p in pages if not p.get("evidence")]),
                        "evidence": len([p for p in pages if p.get("evidence")]), "text": "\n".join(_texts(pages)), "prose": _prose(pages),
                        "noimg": sum(1 for p in pages for b in _blocks(p.get("blocks", [])) if b.get("type") == "images" for im in b.get("items", []) if not im.get("src"))})
    return out


def check(doc, spec, rr=None, plan=None):
    secs = sections(doc)
    by_id = {s["id"]: s for s in secs}
    alltext = "\n".join(s["text"] for s in secs) + "\n" + "\n".join(_texts(doc.get("summary", [])))
    issues = []

    def add(sev, cat, msg, where=""):
        issues.append({"sev": sev, "cat": cat, "msg": msg, "where": where})

    # 1) 목차 대응
    matrix = []
    for t in spec.get("toc", []):
        s = by_id.get(t["id"]) or next((x for x in secs if re.sub(r"\s", "", t["title"]) in re.sub(r"\s", "", x["title"])), None)
        ok = bool(s and s["pages"])
        matrix.append([t["id"], t["title"], s["title"] if s else "-", str(s["pages"] if s else 0), "반영" if ok else "누락"])
        if not ok:
            add("H", "목차", f"RFP 작성 목차 '{t['id']} {t['title']}' 이(가) 없거나 비어 있음", t["id"])
        for kw in t.get("must", []):
            if s and not _has(kw, s["text"]):
                add("H", "요구사항", f"'{t['title']}' 에 필수 작성 내용 '{kw}' 이(가) 안 보임", t["id"])
    # 2) 필수 요구사항
    for m in spec.get("must", []):
        scope = "\n".join(by_id[i]["text"] for i in m.get("sections", []) if i in by_id) or alltext
        miss = [k for k in m.get("keywords", []) if not _has(k, scope)]
        if miss:
            add("H", "요구사항", f"{m['text']} — 근거 문구 없음: {', '.join(miss)}", ",".join(m.get("sections", [])))
    # 3) 쪽수
    body = (rr or {}).get("outputs", {}).get("body", {})
    ev_pages = sum(s["evidence"] for s in secs)
    if spec.get("page_limit") and body:
        counted = body.get("pages", 0) - ev_pages
        if counted > spec["page_limit"]:
            add("H", "규격", f"본문 {counted}쪽 > 한도 {spec['page_limit']}쪽(증빙 {ev_pages}쪽 제외 후)")
    emp = body.get("empty", [])
    if emp:
        add("M" if len(emp) >= 5 else "L", "디자인", f"아래가 25% 넘게 빈 쪽 {len(emp)}개({', '.join(str(e['i']) + '쪽 ' + str(e['pct']) + '%' for e in emp[:6])}{'…' if len(emp) > 6 else ''}) — 사진·표·사례로 채우거나 앞뒤 쪽과 합치기")
    for o in body.get("overflow", []):
        add("H", "디자인", f"{o['i']}쪽 내용이 페이지 밖으로 {o['px']}px 넘침", o.get("sid", ""))
    # 3-1) 같은 블록 구성 반복·근거 없는 쪽(레이아웃, 2026-12-12)
    from proposal_studio.render import DIAGRAM_TYPES, EVIDENCE_TYPES
    evb = {"table", "kpis", "images", "process", "gantt", "org", "lesson", "kv", "stats"} | set(DIAGRAM_TYPES) | EVIDENCE_TYPES
    prev, run_n = None, 0
    for ch in doc.get("chapters", []):
        for sec in ch.get("sections", []):
            for pg in [x for x in sec.get("pages", []) if not x.get("evidence")]:
                ty = [b.get("type") for b in pg.get("blocks", [])]
                sig = ">".join(map(str, ty))
                run_n = run_n + 1 if sig and sig == prev else 0
                prev = sig
                if run_n == 2:
                    add("M", "레이아웃", f"같은 블록 구성({'·'.join(map(str, ty[:4]))}…)이 3쪽 넘게 이어짐 — 표·사진·도식 쪽을 섞기", sec.get("id", ""))
            bare = [pg.get("heading") or "" for pg in sec.get("pages", []) if not pg.get("evidence") and pg.get("blocks") and not any(b.get("type") in evb for b in pg["blocks"])]
            if bare:
                add("L", "근거", f"표·수치·도식·사진 없는 쪽 {len(bare)}개({', '.join(bare[:3])}{'…' if len(bare) > 3 else ''})", sec.get("id", ""))
    # 3-2) 논리·도식 점검(2026-12-20): 승부 메시지 반복·평가항목 대응·근거 없는 주장·도식 유형 추천
    try:
        from . import logic_check
        logic_check.run(doc, spec, plan, secs, add, _texts_list, evb, set(DIAGRAM_TYPES))
    except Exception as e:  # noqa: BLE001 — 새 점검 오류가 기존 점검을 막지 않게
        print(f"[논리 점검 건너뜀] {type(e).__name__}: {str(e)[:80]}")
    # 3-3) 쪽 품질(2026-12-20): 꼬리표 제목·서술 과다·감사 쪽·막연한 수식어
    try:
        from . import page_quality
        page_quality.run(doc, add, _texts_list)
    except Exception as e:  # noqa: BLE001
        print(f"[쪽 품질 점검 건너뜀] {type(e).__name__}: {str(e)[:80]}")
    # 3-4) 승부 메시지·근거 없는 주장(2026-12-23, playbook §18-4·§19)
    try:
        from . import win_check
        win_check.run(doc, add)
        win_check.structure(doc, add)
        from . import human_gap
        human_gap.run(doc, add)
        from . import coverage
        coverage.run(doc, spec, add)
        _ev = spec.get("evidence_cards")
        if _ev:
            from . import evidence
            evidence.check(doc, _ev, add)
        _md = spec.get("model")
        if _md:
            from . import model as _model
            _model.check(doc, _model.load(_md), add)
    except Exception as e:  # noqa: BLE001
        print(f"[승부 메시지 점검 건너뜀] {type(e).__name__}: {str(e)[:80]}")
    # 4) 빈칸·금지·모호
    for s in secs:
        for m in set(PLACEHOLDER.findall(s["text"])):
            add("H", "빈칸", f"자리표시 '{m}' 남아 있음", s["id"])
        if spec.get("vague_banned", True):
            hits = {k: len(rx.findall(s.get("prose", s["text"]))) for k, rx in STYLE}
            tot = sum(hits.values())
            if tot:
                add("M" if tot >= 5 else "L", "문체", "AI 티 표현 " + str(tot) + "건(" + ", ".join(f"{k} {v}" for k, v in hits.items() if v) + ") — 'Claude 검수' 또는 윤문 규칙(플레이북 12)으로 고침", s["id"])
            for m in sorted(set(x.group(0) for x in VAGUE.finditer(s["text"]))):
                add("M", "표현", f"모호한 표현 '{m}' — RFP상 '불가능'으로 간주될 수 있음", s["id"])
        if s["noimg"]:
            add("L", "이미지", f"실제 이미지 없이 자리만 있는 칸 {s['noimg']}개", s["id"])
    QTY = re.compile(r"\d[\d,\.]*\s*(%|명|개교|개|회|건|억|만|천|원|점|시간|차시|분|일|주|개월|배|단계|권역|종)")
    for s in secs:
        if s["pages"] and len(QTY.findall(s["text"])) < 3 * min(s["pages"], 3) and not PLACEHOLDER.search(s["text"]):
            add("M", "계량화", f"근거 수치가 적음({len(QTY.findall(s['text']))}개) — 목표·규모·기간을 숫자로", s["id"])
    AI_TELL = [(r"Win Theme|Key Point|STRATEGY\s*\d|STEP\s*\d|WIN\s*\d|Takeaway|Insight", "영문 라벨"),
               (r"[\U0001F300-\U0001FAFF\u2600-\u27BF]", "이모지"),
               (r"단순(히|한)?\s*\S+(이|가)\s*아닌|을 넘어|를 넘어", "'~가 아닌/~를 넘어' 대구"),
               (r"혁신적|획기적|극대화|시너지|패러다임|게임 ?체인저", "상투적 수식어")]
    for s in secs:
        for rx, name in AI_TELL:
            n = len(re.findall(rx, s["text"]))
            if n >= (1 if name in ("영문 라벨", "이모지") else 3):
                add("M", "AI 문체", f"{name} {n}회 — 사람이 쓴 제안서 문체로 바꾸기(플레이북 8장)", s["id"])
        if s["pages"] and s["text"].count("**") / 2 > 4 * s["pages"]:
            add("L", "AI 문체", "굵게 강조가 너무 많음(쪽당 4개 초과)", s["id"])
    # 끝맺음 단조로움: 사람 제작 기준본은 '~함'이 드물다(독서 32회/121쪽, 비상 2024 18회/145쪽). 2026-12-13
    for s_ in secs:
        ends = [x.strip() for x in re.split(r"[\n]", s_["text"]) if len(x.strip()) >= 12 and re.search(r"[가-힣]$", x.strip())]
        if len(ends) >= 8:
            ham = sum(1 for x in ends if re.search(r"(함|됨|임)$", x))
            if ham / len(ends) > 0.45:
                add("M", "AI 문체", f"문장 끝 '~함·~됨·~임'이 {round(ham * 100 / len(ends))}% — 명사형(운영·확보)·수치 끝맺음, 절 도입은 '~하겠습니다' 약속 문단으로 섞기", s_["id"])
    allpg = [pg for ch in doc.get("chapters", []) for sec in ch.get("sections", []) for pg in sec.get("pages", []) if not pg.get("evidence")]
    if len(allpg) >= 8:
        leadn = sum(1 for pg in allpg if pg.get("blocks") and pg["blocks"][0].get("type") == "lead")
        if leadn / len(allpg) > 0.6:
            add("M", "레이아웃", f"쪽 {leadn}/{len(allpg)}개가 같은 '요약 상자'로 시작 — 절 첫 쪽에만 두고 나머지는 주장 띠(tagbar)·표·사진으로 시작")
    for f in spec.get("forbid", []):
        for s in secs:
            if re.search(f["pattern"], s["text"]):
                add("H", "금지", f"{f['why']} — '{f['pattern']}' 표현 발견", s["id"])
    # 5) 수치 일관성
    for n in spec.get("numbers", []):
        vals = {}
        for s in secs:
            for m in re.finditer(n["pattern"], s["text"]):
                vals.setdefault(m.group(1).replace(",", ""), []).append(s["id"])
        bad = {v: w for v, w in vals.items() if str(n["value"]) != v}
        if bad:
            add("H", "수치", f"{n['label']}: RFP 기준 {n['value']}{n.get('unit', '')} 인데 다른 값 사용 — "
                + "; ".join(f"{v}{n.get('unit', '')}({','.join(sorted(set(w)))})" for v, w in bad.items()))
    # 6) 배점 대비 분량 — 여러 평가 항목이 한 절을 나눠 쓰면 그 절 쪽수를 배점 비율로 나눠 센다(중복 집계 방지)
    evs = [e for e in spec.get("eval", []) if e.get("sections")]
    sec_pts = {}
    for e in evs:
        for i in e["sections"]:
            sec_pts[i] = sec_pts.get(i, 0) + e["points"] / len(e["sections"])
    total_pts = sum(e["points"] for e in evs) or 1
    counted = sum(by_id[i]["pages"] for i in sec_pts if i in by_id) or 1
    alloc = []
    for e in evs:
        pg = sum(by_id[i]["pages"] * (e["points"] / len(e["sections"])) / sec_pts[i] for i in e["sections"] if i in by_id)
        want = counted * e["points"] / total_pts
        alloc.append([e["item"], f"{e['points']}점", f"{pg:.1f}", f"{want:.1f}"])
        if pg < want * 0.6:
            add("M", "분량", f"'{e['item']}'({e['points']}점) 분량 {pg:.1f}쪽 — 배점 비례 권장 {want:.1f}쪽의 60% 미만")
    score = max(0, 100 - sum(SEV_W[i["sev"]] for i in issues))
    allp = [pg for ch in doc["chapters"] for sec in ch["sections"] for pg in sec.get("pages", [])]
    done = sum(1 for pg in allp if not PLACEHOLDER.search("\n".join(_texts(pg))))
    progress = round(done * 100 / len(allp)) if allp else 0
    cnt = {k: sum(1 for i in issues if i["sev"] == k) for k in "HML"}
    return {"score": score, "progress": progress, "pages_done": done, "pages_total": len(allp), "count": cnt, "issues": issues, "matrix": matrix, "alloc": alloc,
            "pages": body.get("pages"), "page_limit": spec.get("page_limit")}


def report_doc(doc, spec, q):
    sevname = {"H": "높음", "M": "중간", "L": "낮음"}
    rows = [[sevname[i["sev"]], i["cat"], i["msg"], i["where"]] for i in sorted(q["issues"], key=lambda i: "HML".index(i["sev"]))]
    pages, chunk = [], 22
    first = {"stitle": "점검 요약", "chlabel": "점검 리포트", "heading": "제출 준비도", "icon": "✓", "blocks": [
        {"type": "kpis", "items": [{"value": str(q["score"]), "unit": "점", "label": "준비도 점수", "note": "100 − 8×높음 − 3×중간 − 1×낮음"},
                                   {"value": str(q.get("progress", 0)), "unit": "%", "label": "작성 진행률", "note": f"완성 {q.get('pages_done', 0)}/{q.get('pages_total', 0)}쪽"},
                                   {"value": str(q["count"]["H"]), "unit": "건", "label": "높음(제출 전 필수 수정)"},
                                                                      {"value": f"{q['pages'] or '-'}", "unit": f"/{q['page_limit'] or '-'}쪽", "label": "본문 쪽수/한도"}]},
        {"type": "callout", "title": "읽는 법", "text": "점수는 **형식 요건**만 봅니다. 전략의 설득력·차별성은 장별 승인 때 사람이 판단합니다."},
        {"type": "table", "title": "RFP 작성 목차 대응표", "head": ["RFP 목차", "항목", "제안서 절", "쪽", "상태"], "rows": q["matrix"], "center": [0, 3, 4]} if q["matrix"] else {"type": "spacer"},
        {"type": "table", "title": "배점 대비 분량", "head": ["평가 항목", "배점", "현재 쪽수", "배점 비례 권장"], "rows": q["alloc"], "center": [1, 2, 3]} if q["alloc"] else {"type": "spacer"},
    ]}
    pages.append(first)
    for i in range(0, max(len(rows), 1), chunk):
        pages.append({"stitle": "발견 사항", "chlabel": "점검 리포트", "heading": f"발견 사항 ({i + 1}~{min(i + chunk, len(rows))} / {len(rows)})", "icon": "!",
                      "blocks": [{"type": "table", "head": ["심각도", "분류", "내용", "위치"], "rows": rows[i:i + chunk] or [["-", "-", "발견 사항 없음", "-"]],
                                  "widths": ["9%", "10%", "68%", "13%"], "center": [0, 1, 3]}]})
    meta = dict(doc["meta"], cover_label="점검 리포트")
    return {"meta": meta, "chapters": [], "summary": pages}


def run(doc_path, spec_path, out, tid=None):
    doc = json.loads(Path(doc_path).read_text(encoding="utf-8"))
    spec = json.loads(Path(spec_path).read_text(encoding="utf-8"))
    tid = tid or doc["meta"].get("theme") or "story"
    out = Path(out)
    rrp = out / f"render_report_{tid}.json"
    rr = json.loads(rrp.read_text(encoding="utf-8")) if rrp.exists() else None
    pp = Path(doc_path).parent / "plan.json"
    plan = json.loads(pp.read_text(encoding="utf-8")) if pp.exists() else None
    q = check(doc, spec, rr, plan)
    (out / "qa_report.json").write_text(json.dumps(q, ensure_ascii=False, indent=1), encoding="utf-8")
    html, _ = render.render_html(report_doc(doc, spec, q), "summary", tid)
    hp = out / f"점검리포트_{tid}.html"
    hp.write_text(html, encoding="utf-8")
    render.to_pdf(hp, hp.with_suffix(".pdf"))
    return q


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) < 3:
        sys.exit(__doc__)
    opt = dict(zip(a[3::2], a[4::2]))
    q = run(a[0], a[1], a[2], opt.get("--theme"))
    print(json.dumps({"score": q["score"], "progress": q["progress"], "count": q["count"]}, ensure_ascii=False))
    for i in q["issues"][:40]:
        print(f"[{i['sev']}] {i['cat']} {i['where']}: {i['msg']}")
