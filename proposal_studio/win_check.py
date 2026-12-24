"""승부 메시지·근거·연결 점검(2026-12-23) — playbook §18-4·§19. 규칙 기반, AI 호출 0.

qa.check 가 run() 을 호출한다. 단독 실행: python3 -m proposal_studio.win_check <proposal.json> [spec.json]
→ ① 평가항목→평가자 질문 표 ② 제목만 읽기 흐름 ③ 반대 질문 5개 점검 을 글로 출력.

점검(add(sev, cat, msg, where)):
- 승부 메시지 두 질문의 자동 근사: 쪽 머리 문장(lead·tagbar·headbar)이
  (a) 80자 초과 (b) 회사가 주어('당사는·본 제안사는')이고 발주처 혜택이 안 보임 (c) 숫자·고유명사·기한이 하나도 없음(경쟁사도 똑같이 말할 수 있음) → 낮음
- 근거 없는 주장: '풍부한 경험·전문성을 보유·최고 수준…' 이 있는 쪽에 실적·수치·출처가 없음 → 중간
- 점검 대상이 아닌 쪽: evidence(부록) 쪽, 표지·목차
"""
import re

CLAIM_BLOCKS = ("lead", "tagbar", "headbar")
VISUAL = {"fig", "table", "kpis", "process", "gantt", "cycle", "pyramid", "venn", "roadmap", "funnel", "hub", "bars", "donut", "band", "steps", "vflow", "numcards", "tracks", "members", "versus", "arch", "pair", "board", "matrix", "org", "svg"}
PROSE = {"bullets", "p", "callout", "note", "summary", "lead", "text", "para"}
SELF = re.compile(r"^\s*(\[[^\]]*\]\s*)?(당사|본\s*제안사|제안사|비상교육|저희)(는|가|의|만의)?\b")
BENEFIT = re.compile(r"교사|선생님|학생|연수생|교육청|발주|1,?000|줄|높|낮|단축|막|지켜|덜|바로|한 번에|남|돌아")
BOAST = re.compile(r"풍부한\s*(경험|노하우)|높은\s*전문성|전문성을\s*(보유|갖)|최고\s*수준|업계\s*(최고|1위)|탁월한|우수한\s*(역량|인력)|보유하고\s*있")
PROOF = re.compile(r"\d|실적|출처|기준|건|명|%|근거|인가|인증|계약")
NUMLIKE = re.compile(r"\d|[가-힣A-Za-z]{2,}\s*(년|월|일|주|차시|회|개|명|건|%)")

# 평가항목 이름 → 평가자 질문(§19-1). 이름에 키워드가 들어 있으면 해당 질문 묶음을 붙인다.
Q = [
    (r"이해|배경|필요", ["발주처의 문제를 우리보다 정확히 짚었나", "무엇을 해결하려는 사업인지 한 문장으로 말할 수 있나", "기존 방식·선례의 한계는 무엇인가"]),
    (r"설계|전략|방법|계획|운영|수행", ["기존 방식과 무엇이 다른가", "발주처가 이 제안을 선택해야 하는 이유는", "실제로 수행할 수 있다는 근거는", "비용·일정은 현실적인가"]),
    (r"인력|조직|강사|전문", ["누가 하는가(이름·경력·역할)", "결원·교체 시 어떻게 대응하나", "같은 일을 해 본 근거는"]),
    (r"실적|경험", ["비슷한 규모·구조의 일을 해 봤나", "그 결과를 숫자로 확인할 수 있나"]),
    (r"성과|평가|사후|효과", ["끝난 뒤 무엇이 달라졌는지 어떻게 확인하나", "만족도 말고 변화를 보여 주는 지표는", "누가 언제 확인하나"]),
    (r"안전|보안|개인정보|위험", ["사고·유출이 나면 누가 어떻게 움직이나", "미리 막는 장치는 무엇인가"]),
    (r"가격|예산|비용|산출", ["산정 기준을 다시 계산할 수 있나", "품질에 영향이 없는 비목부터 줄였나"]),
]
COUNTER = [
    ("이 결론과 다른 가능성은 없나", r"대안|다른\s*방식|비교|선례|한계"),
    ("조건이 달라져도 실행되나", r"위험|지연|대응|예비|결원|교체|연기"),
    ("문서 안 자료만으로 숫자를 다시 계산할 수 있나", r"산정|계산|기준|합계|=|×"),
    ("실제로 누가 책임지나", r"책임|담당|PM|총괄|사무국"),
    ("일정이 늦어지면 어떻게 대응하나", r"지연|연기|보완|재편성|예비"),
]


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


def _plain(t):
    return re.sub(r"[*=_]{2,}", "", str(t or "")).strip()


def head_line(pg):
    """쪽의 첫 주장 문장(없으면 빈 문자열)."""
    for b in pg.get("blocks", []):
        if b.get("type") in CLAIM_BLOCKS:
            return _plain(b.get("text") or b.get("title") or b.get("body") or "")
    return ""


def _pages(doc):
    for ch in doc.get("chapters", []):
        for sec in ch.get("sections", []):
            for pg in sec.get("pages", []):
                if not pg.get("evidence"):
                    yield sec.get("id", ""), pg


def questions_for(item):
    out = []
    for kw, qs in Q:
        if re.search(kw, item or ""):
            for q in qs:
                if q not in out:
                    out.append(q)
    return out or ["이 항목에서 평가자가 확인하려는 것은 무엇인가", "그 근거는 어느 쪽에 있나"]


def run(doc, add):
    for sid, pg in _pages(doc):
        head = (pg.get("heading") or "").strip()
        if "(이어서)" in head or "양식" in head:
            continue
        line = head_line(pg)
        body = "\n".join(_texts([b for b in pg.get("blocks", []) if b.get("type") not in CLAIM_BLOCKS]))
        if line:
            if len(line) > 80:
                add("L", "승부 메시지", f"'{head}' 머리 문장이 {len(line)}자 — 한 문장·80자 안으로(길면 읽히지 않음)", sid)
            if SELF.match(line) and not BENEFIT.search(line):
                add("M", "승부 메시지", f"'{head}' 머리 문장이 회사 중심 — 발주처 혜택을 먼저, 특징은 뒤에('교사가 ○○하게 된다 — ○○ 덕분')", sid)
            if not NUMLIKE.search(line) and not re.search(r"[「『“\"]", line):
                add("L", "승부 메시지", f"'{head}' 머리 문장에 숫자·기한·규모가 없음 — 경쟁사도 똑같이 말할 수 있는지 점검", sid)
        if BOAST.search(body) and not PROOF.search(re.sub(BOAST, "", body)):
            add("M", "근거 없는 주장", f"'{head}' 에 자랑형 문구가 있는데 실적·수치·출처가 없음 — 주장 바로 뒤에 근거를", sid)
        # 표 해설(§20-4): 표·도식이 2개 이상인데 서술(bullets·p·callout·note·summary)이 하나도 없음
        kinds = [b.get("type") for b in pg.get("blocks", [])]
        vis = sum(1 for k in kinds if k in VISUAL)
        prose = sum(1 for k in kinds if k in PROSE)
        if vis >= 2 and prose == 0:
            add("L", "표 해설", f"'{head}' 표·도식 {vis}개인데 설명 문단이 없음 — 표 아래 3~5문장으로 '왜 이렇게 설계했나·발주처에 무엇이 남나'", sid)


def _tables(doc):
    for sid, pg in _pages(doc):
        for b in pg.get("blocks", []):
            if b.get("type") == "table":
                yield sid, pg, b


def structure(doc, add):
    """벤치마크 §21 구조 점검: 단계별 성공·위험 표 / 이전-이번 변화표 / 강좌 핵심질문·방법 비율 / 이수 대책 근거 / 추가 제안."""
    heads = [(sid, " ".join(str(c) for c in (b.get("head") or []))) for sid, pg, b in _tables(doc)]
    alltext = "\n".join(_texts(doc.get("chapters", [])))
    if not any("성공" in h and "위험" in h for _, h in heads):
        add("M", "단계별 위험", "단계(기간)별 '성공 조건 / 위험' 표가 없음 — 이해 장에 두면 '어디서 사고가 나는지 아는 회사'로 읽힘(playbook §21-1)", "")
    if not any(re.search(r"이전|선행|앞선|전년|기존", h) and "이번" in h for _, h in heads):
        add("L", "변화표", "이전(선행) 사업 대비 이번 공고의 변화표가 없음 — 발주처가 바꾼 것을 읽었다는 증거(§21-1)", "")
    course = [(sid, b) for sid, pg, b in _tables(doc) if any("핵심질문" in str(c) for c in (b.get("head") or []))]
    if not course:
        add("L", "강좌 상세", "강좌(묶음)별 '핵심질문·연수방법 비율·분반·자료' 표가 없음(§21-4)", "")
    else:
        for sid, b in course:
            rows = " ".join(" ".join(map(str, r)) for r in b.get("rows", []))
            if "%" not in rows:
                add("L", "강좌 상세", "강좌 표에 연수방법 비율(%)이 없음 — 강의·실습·토의 비율을 숫자로", sid)
    if re.search(r"이수율", alltext) and not any("사유" in h for _, h in heads):
        add("L", "이수 대책 근거", "이수율 목표는 있는데 '지난 사업 사유 → 대책' 표가 없음 — 데이터에서 대책을 끌어낼 것(§21-3)", "")
    if not any("추가 제안" in (pg.get("heading") or "") for _, pg in _pages(doc)):
        add("L", "추가 제안", "평가표 밖 가산 가치를 모으는 '추가 제안' 쪽이 없음(§21-7)", "")


def title_flow(doc):
    """제목만 읽기 흐름: [(절 번호, 쪽 제목, 머리 문장)]"""
    return [(sid, (pg.get("heading") or "").strip(), head_line(pg)) for sid, pg in _pages(doc)]


def counter_check(doc):
    allt = "\n".join(_texts(doc.get("chapters", [])))
    return [(q, bool(re.search(rx, allt))) for q, rx in COUNTER]


def report(doc, spec=None):
    L = ["# 승부 메시지·근거·연결 점검", ""]
    if spec and spec.get("eval"):
        L += ["## ① 평가항목 → 평가자 질문", ""]
        for e in spec["eval"]:
            L.append(f"- **{e.get('item')}** ({e.get('points', '?')}점) → 절 {', '.join(e.get('sections', []))}")
            for q in questions_for(e.get("item")):
                L.append(f"  - {q}?")
        L.append("")
    L += ["## ② 제목만 읽기 흐름 (문제 → 방향 → 방법 → 근거 → 결과가 이어지는가)", ""]
    for sid, h, line in title_flow(doc):
        L.append(f"- [{sid}] {h}" + (f" — {line}" if line else " — (머리 문장 없음)"))
    L += ["", "## ③ 반대 질문 5개", ""]
    for q, ok in counter_check(doc):
        L.append(f"- {'✔' if ok else '✘ 답이 문서에서 안 보임'} {q}")
    return "\n".join(L)


if __name__ == "__main__":
    import json
    import sys
    d = json.load(open(sys.argv[1], encoding="utf-8"))
    s = json.load(open(sys.argv[2], encoding="utf-8")) if len(sys.argv) > 2 else None
    print(report(d, s))
