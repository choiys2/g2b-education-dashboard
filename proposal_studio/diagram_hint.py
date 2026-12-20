"""도식 유형 추천(2026-12-20, 2단계) — 글머리만 있는 쪽의 내용 구조를 보고 어울리는 도식 유형을 제안한다.
유형 이름은 render.DIAGRAM_TYPES·블록 type 과 같다. 규칙 기반(AI 0), 확정은 사람이 한다.
"""
import re

RULES = [  # (유형, 설명, 정규식) — 위에서부터 먼저 맞는 것
    ("cycle", "순환·환류 구조", re.compile(r"PDCA|환류|순환|선순환|개선\s*주기|피드백")),
    ("versus", "기존 대비 비교", re.compile(r"기존|현재\s*대비|비교|VS|vs|차별|개선\s*전")),
    ("roadmap", "시기별 일정", re.compile(r"\d\s*(월|분기|주차|개월)|상반기|하반기|\d\s*차\s*년|1Q|2Q|3Q|4Q|착수|종료")),
    ("steps", "단계·절차", re.compile(r"\d\s*단계|STEP|절차|순서|차시|프로세스|\d\)\s")),
    ("hub", "중심-연계 체계", re.compile(r"추진\s*체계|협력\s*체계|연계|허브|중심으로|지원단|협의체")),
    ("pyramid", "계층·단계적 목표", re.compile(r"계층|단계적\s*(목표|성장)|기초.*심화|기본.*확장")),
    ("donut", "비율 구성", re.compile(r"\d+\s*%.*\d+\s*%|비율|구성비|배분")),
    ("numcards", "핵심 수치 강조", re.compile(r"\d[\d,]*\s*(개교|명|회|건|억)")),
]
NEED = 2  # 글머리·문장이 이만큼은 있어야 추천


def _flat(b):
    out = []
    for it in b.get("items", []) or []:
        out.append(it if isinstance(it, str) else (it.get("text", "") + " " + it.get("sub", "")))
    if b.get("text"):
        out.append(b["text"])
    return " ".join(out)


def suggest(page):
    """쪽 하나 → (유형, 이유) 또는 None."""
    txt = " ".join(_flat(b) for b in page.get("blocks", []) if b.get("type") in ("bullets", "lead", "headbar", "tagbar", "note"))
    n_items = sum(len(b.get("items", []) or []) for b in page.get("blocks", []) if b.get("type") == "bullets")
    if len(txt) < 40 or n_items < NEED:
        return None
    for kind, why, rx in RULES:
        if rx.search(txt + " " + page.get("heading", "")):
            return kind, why
    return None


def suggest_doc(doc, evidence_like):
    """근거(표·도식 등)가 없는 쪽만 대상으로 [(절 id, 쪽 제목, 유형, 이유)]."""
    out = []
    for ch in doc.get("chapters", []):
        for sec in ch.get("sections", []):
            for pg in sec.get("pages", []):
                if pg.get("evidence") or any(b.get("type") in evidence_like for b in pg.get("blocks", [])):
                    continue
                s = suggest(pg)
                if s:
                    out.append((sec.get("id", ""), pg.get("heading", ""), s[0], s[1]))
    return out
