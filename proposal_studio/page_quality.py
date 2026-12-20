"""쪽 품질·도식 점검(2026-12-20) — nopurple 의 'AI 티 없는 쪽' 규칙을 한국어 제안서에 맞춰 옮김. 규칙 기반, AI 호출 0.

qa.check 가 호출한다: add(sev, cat, msg, where) 로 이슈를 더한다.
- 쪽 제목이 '추진 전략' 같은 꼬리표뿐이고 첫 주장 띠(lead/tagbar/headbar)도 없음 → 낮음(한 쪽 한 메시지)
- 한 쪽 글자 수 과다(표·도식 제외 순수 서술 1,100자 초과) → 낮음
- 마지막 쪽이 '감사합니다·Q&A' → 낮음(끝은 요청·약속으로)
- 수치 없는 막연한 수식어('다양한·체계적인·최적의…') 절당 4회 이상 → 중간
"""
import re

LABELS = {"개요", "사업 개요", "추진 전략", "추진 방안", "운영 계획", "운영 방안", "추진 계획", "주요 내용", "세부 내용", "기대 효과",
          "현황", "필요성", "추진 배경", "향후 계획", "결론", "맺음말", "제안 개요", "사업 이해", "기본 방향", "운영 체계"}
CLAIM = {"lead", "tagbar", "headbar", "callout", "band"}
THANKS = re.compile(r"감사합니다|Q\s*&\s*A|질문\s*있으신|Thank", re.I)
VAGUE_ADJ = re.compile(r"다양한|체계적인|효율적인|효과적인|최적의|최상의|전문적인|종합적인|내실\s*있는|알찬")
MAX_PROSE = 1100


GENERIC_TITLE = re.compile(r"^\s*(개요|체계도?|구성도?|흐름도?|프로세스|추진\s*체계|전체\s*구조)\s*$")


def _walk(blocks):
    for b in blocks or []:
        if isinstance(b, dict):
            yield b
            cols = b.get("cols")
            if isinstance(cols, list):
                for col in cols:
                    if isinstance(col, list):
                        yield from _walk(col)


def boards(doc, add):
    """board 도식 점검(2026-12-20): 사람이 만든 도식의 문법 — 강조 1~2곳, 결론 띠, 칸당 글 길이, 행·칸 수 상한, 꼬리표 제목 금지."""
    plain = lambda t: re.sub(r"[*=_]{2,}", "", str(t or ""))
    for ch in doc.get("chapters", []):
        for sec in ch.get("sections", []):
            sid = sec.get("id", "")
            for pg in sec.get("pages", []):
                for b in _walk(pg.get("blocks")):
                    if b.get("type") != "board":
                        continue
                    rows = b.get("rows") or []
                    name = plain(b.get("title")) or pg.get("heading") or "도식"
                    if not b.get("title") or GENERIC_TITLE.match(plain(b.get("title"))):
                        add("L", "도식", f"'{name}' 제목이 없거나 꼬리표('체계도·개요')뿐 — 도식이 말하는 한 문장으로", sid)
                    if not b.get("result"):
                        add("L", "도식", f"'{name}' 에 결론 띠(result)가 없음 — 위원이 의미를 스스로 해석해야 함", sid)
                    if len(rows) > 5:
                        add("M", "도식", f"'{name}' 행 {len(rows)}개 — 5행 이하로 줄이거나 두 장으로 나누기", sid)
                    hi = sum(1 for r in rows for c in r.get("cells", []) if c.get("hi"))
                    if hi > 3:
                        add("M", "도식", f"'{name}' 강조 칸 {hi}개 — 강조는 1~3곳만(전부 강조하면 아무것도 강조되지 않음)", sid)
                    if rows and not any(c.get("t") or c.get("n") for r in rows for c in r.get("cells", [])):
                        add("L", "도식", f"'{name}' 칸에 머리글만 있고 내용이 없음", sid)
                    for r in rows:
                        cs = r.get("cells", [])
                        if len(plain(r.get("label"))) > 14:
                            add("L", "도식", f"'{name}' 행 이름 '{plain(r.get('label'))[:16]}…' 이 14자 초과", sid)
                        if len(cs) > 5 and not r.get("cols"):
                            add("M", "도식", f"'{name}' 한 행에 칸 {len(cs)}개 — 5칸 이하", sid)
                        for c in cs:
                            if c.get("empty"):
                                continue
                            if len(plain(c.get("t"))) > 90:
                                add("L", "도식", f"'{name}' 칸 글이 90자 초과('{plain(c.get('h'))}') — 칸에는 핵심만, 나머지는 본문으로", sid)
                            if len(plain(c.get("h"))) > 18:
                                add("L", "도식", f"'{name}' 칸 머리글 '{plain(c.get('h'))[:12]}…' 이 18자 초과", sid)


def _page_text(pg, texts):
    return "\n".join(texts([pg]))


def run(doc, add, texts):
    boards(doc, add)
    last = None
    for ch in doc.get("chapters", []):
        for sec in ch.get("sections", []):
            sid = sec.get("id", "")
            pages = [p for p in sec.get("pages", []) if not p.get("evidence")]
            adj = 0
            qty = 0
            for pg in pages:
                last = pg
                head = re.sub(r"\s+", " ", (pg.get("heading") or "")).strip()
                types = [b.get("type") for b in pg.get("blocks", [])]
                if head in LABELS and not (set(types) & CLAIM):
                    add("L", "쪽 품질", f"쪽 제목 '{head}' 은 꼬리표뿐이고 첫 주장 띠도 없음 — 제목을 결론 문장으로(예: '16개 시·도를 4권역으로 묶어 160회 운영')", sid)
                body = "\n".join(texts([{"blocks": [b for b in pg.get("blocks", []) if b.get("type") in ("p", "bullets", "lead", "text", "para", "cards", "callout")]}]))
                if len(body) > MAX_PROSE:
                    add("L", "쪽 품질", f"'{head or '쪽'}' 서술이 {len(body)}자 — 한 쪽 한 메시지로 나누거나 표·도식으로(권장 {MAX_PROSE}자 이하)", sid)
                t = _page_text(pg, texts)
                adj += len(VAGUE_ADJ.findall(t))
                qty += len(re.findall(r"\d", t))
            if adj >= 4 and qty < adj * 6:
                add("M", "쪽 품질", f"수치 없는 막연한 수식어 {adj}회('다양한·체계적인·최적의…') — 규모·기간·횟수로 바꾸기", sid)
    if last is not None and THANKS.search(_page_text(last, texts)):
        add("L", "쪽 품질", "마지막 쪽이 '감사합니다·Q&A' — 끝은 약속(목표 수치)·요청(승인할 일)으로 맺기")
