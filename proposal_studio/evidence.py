#!/usr/bin/env python3
"""근거 카드 — 출처가 붙은 사실만 쓴다(2026-12-24, playbook §25). 규칙 기반, AI 호출 0.

카드(JSON 목록): {"id":"E1","fact":"...","source":"매체·기관 + 제목","url":"https://...","date":"2026-11-09",
                  "grade":"공식|보도|전언|확인 필요","use":"쓸 쪽(메모)"}
- 본문에서 [E1] 처럼 인용한다. check() 는 없는 번호·'확인 필요' 등급 인용·인용 없는 카드를 알린다.
- sources_page() 는 '근거 자료 목록' 쪽(번호·근거 사실·출처·발행일·구분)을 만든다. 주소는 https 만.
"""
import json
import re
from pathlib import Path

REF = re.compile(r"\[(E\d+)\]")
SKIP = ("type", "src", "icon", "cols", "widths", "center", "ratio", "height", "on", "alt", "html", "images", "dividers", "icon_svg")


def load(path):
    cards = json.loads(Path(path).read_text(encoding="utf-8"))
    for c in cards:
        if c.get("url") and not str(c["url"]).startswith("https://"):
            raise ValueError(f"{c['id']}: 주소는 https 만 허용")
    return cards


def _texts(x):
    if isinstance(x, str):
        yield x
    elif isinstance(x, dict):
        for k, v in x.items():
            if k not in SKIP:
                yield from _texts(v)
    elif isinstance(x, list):
        for v in x:
            yield from _texts(v)


def refs(doc):
    return REF.findall("\n".join(_texts(doc.get("chapters", []))))


def check(doc, cards, add):
    by = {c["id"]: c for c in cards}
    used = set(refs(doc))
    for r in sorted(used):
        if r not in by:
            add("H", "근거", f"인용 {r} 에 해당하는 근거 카드가 없음", "")
        elif by[r].get("grade") == "확인 필요":
            add("M", "근거", f"{r} 는 '확인 필요' 등급인데 본문에서 인용함 — 원문 확인 후 등급을 올리거나 인용을 빼기", "")
    for c in cards:
        if c["id"] not in used:
            add("L", "근거", f"{c['id']} 카드가 본문에서 인용되지 않음", "")
    n = len(refs(doc))
    if n < 8:
        add("M", "근거", f"본문 인용이 {n}건뿐 — 정책·통계·선례 주장마다 근거 카드를 붙인다(사람 제안서는 쪽마다 출처)", "")


def sources_page(cards, heading="근거 자료 목록", used=None):
    rows = []
    for c in cards:
        if used is not None and c["id"] not in used:
            continue
        rows.append([c["id"], c["fact"], c["source"], c.get("date", ""), c.get("grade", "")])
    return {"heading": heading, "eval": "과업이해도 · 근거", "blocks": [
        {"type": "table", "title": "본문 인용 근거와 출처", "head": ["번호", "근거 사실", "출처", "발행일", "구분"],
         "widths": ["7%", "44%", "27%", "11%", "11%"], "center": [0, 3, 4], "rows": rows},
        {"type": "note", "items": ["구분: 공식=정부·교육청 원문, 보도=언론 보도, 전언=개인 게시물·전언, 확인 필요=원문 대조 전. 주소는 근거 카드 원본에 보관함."]}]}
