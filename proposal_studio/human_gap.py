#!/usr/bin/env python3
"""사람 제안서와의 격차 측정(2026-12-24) — 'AI 티'를 느낌이 아니라 숫자로 본다. 규칙 기반, AI 호출 0.

  python -m proposal_studio.human_gap <proposal.json>

기준값은 실제 제출·협업 제안서 5건(컨소 사업계획서 2·공모 제안서 2·협업 초안 1)에서 잰 범위에서 정했다(playbook §23).
qa.check 가 run() 으로 부른다. 각 지표가 기준을 넘으면 add(sev, '사람 문체', 메시지) 로 알린다.
"""
import json
import re
import statistics
import sys
from pathlib import Path

SKIP = ("type", "src", "icon", "cols", "widths", "center", "ratio", "height", "on", "alt", "html", "images", "dividers", "icon_svg")
META = re.compile(r"이유|읽는 법|이렇게|왜 |까닭|근거$|원칙$")
INST = re.compile(r"[가-힣]{2,6}(대학교|교대|교육청|교육원|진흥원|연수원|센터|협회|학교|재단)")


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


def _pages(doc):
    return [p for c in doc.get("chapters", []) for s in c.get("sections", []) for p in s.get("pages", [])
            if "(이어서)" not in (p.get("heading") or "") and "양식" not in (p.get("heading") or "")]


def measure(doc):
    pages = _pages(doc)
    T = "\n".join(t for p in pages for t in _texts(p)).replace("**", "")
    n = max(len(T), 1)
    per = lambda rx: round(len(re.findall(rx, T)) * 10000 / n, 1)
    sent = [s.strip() for s in re.split(r"[.\n]", T) if len(s.strip()) > 6]
    blocks = [b for p in pages for b in p.get("blocks", [])]
    tables = [b for b in blocks if b.get("type") == "table"]
    bul_titles = [b.get("title", "") for b in blocks if b.get("type") == "bullets" and b.get("title")]
    npg = max(len(pages), 1)
    return {
        "쪽": len(pages),
        "쪽당 글자": round(n / npg),
        "문장 평균 길이": round(statistics.mean(len(s) for s in sent), 1) if sent else 0,
        "'다' 종결 비율": round(sum(1 for s in sent if s.endswith("다")) / max(len(sent), 1), 2),
        "이유·이렇게(만자당)": per(r"이렇게|이유"),
        "N가지(만자당)": per(r"(두|세|네|다섯|여섯|\d)\s*가지"),
        "'~가 아니라'(만자당)": per(r"(가|이) 아니라"),
        "'먼저'(만자당)": per(r"먼저"),
        "배너 문장 쪽 비율": round(sum(1 for p in pages if p.get("blocks") and p["blocks"][0].get("type") == "tagbar") / npg, 2),
        "끝 요약줄 쪽 비율": round(sum(1 for p in pages if p.get("blocks") and p["blocks"][-1].get("type") == "summary") / npg, 2),
        "메타 소제목 비율": round(sum(1 for t in bul_titles if META.search(t)) / max(len(bul_titles), 1), 2),
        "표 평균 행": round(statistics.mean(len(b.get("rows") or []) for b in tables), 1) if tables else 0,
        "고유 기관명(만자당)": per(INST.pattern),
        "숫자(만자당)": per(r"\d"),
    }


# 지표 → (비교, 기준, 심각도, 설명). 사람 제안서 5건의 범위에서 잡은 값.
RULES = [
    ("이유·이렇게(만자당)", "<=", 3.0, "M", "'~한 이유·이렇게' 설명이 너무 많음(사람 제안서 0~0.2, 협업 초안 4.9) — 소제목·문장에서 이유 설명을 빼고 사실·방법을 적는다"),
    ("N가지(만자당)", "<=", 1.5, "M", "'세 가지·두 가지' 틀이 너무 많음(사람 0~0.3) — 항목 수를 제목에 쓰지 않는다"),
    ("'~가 아니라'(만자당)", "<=", 0.6, "L", "'A가 아니라 B' 대비 문형이 많음(사람 0~0.2)"),
    ("'먼저'(만자당)", "<=", 1.0, "L", "'먼저 …' 서두가 많음(사람 0~0.8)"),
    ("배너 문장 쪽 비율", "<=", 0.35, "M", "쪽마다 머리 슬로건 배너가 붙음 — 장 첫 쪽에만 두고 나머지는 명사형 제목으로"),
    ("끝 요약줄 쪽 비율", "<=", 0.15, "M", "쪽마다 끝 한 줄 요약 — 장 끝에만"),
    ("메타 소제목 비율", "<=", 0.25, "M", "불릿 소제목이 '~한 이유·읽는 법' 설명형 — 내용 이름(무엇)으로 바꾼다"),
    ("쪽당 글자", ">=", 900, "M", "쪽당 글자가 적음(사람 제안서 800~2,900) — 구체 항목·표 행·절차를 늘린다"),
    ("표 평균 행", ">=", 5.0, "L", "표가 짧음(사람 5~9행) — 점검표·일정·강좌 상세는 행을 충분히"),
    ("고유 기관명(만자당)", ">=", 14.0, "L", "기관·대학·협력처 이름 등 구체 고유명사가 적음(사람 제안서 18~30, 협업 초안 4.5)"),
]


def run(doc, add):
    m = measure(doc)
    for key, op, ref, sev, msg in RULES:
        v = m[key]
        bad = v > ref if op == "<=" else v < ref
        if bad:
            add(sev, "사람 문체", f"{key} {v} (기준 {op} {ref}) — {msg}", "")
    return m


if __name__ == "__main__":
    d = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    out = []
    m = run(d, lambda sev, cat, msg, where="": out.append((sev, msg)))
    print(json.dumps(m, ensure_ascii=False, indent=1))
    for sev, msg in out:
        print(f"[{sev}] {msg}")
