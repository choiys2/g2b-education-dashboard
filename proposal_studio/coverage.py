#!/usr/bin/env python3
"""요구 대응표와 모의 채점 준비도(2026-12-24, playbook §25). 규칙 기반, AI 호출 0.

  python -m proposal_studio.coverage <proposal.json> <spec.json> [report.md]

spec.reqs: [{"id":"R1","text":"요구 문장","src":"출처","keywords":["키워드",...],"must_all":true}]
- 요구마다 키워드가 모두(또는 하나라도) 들어 있는 쪽을 찾아 '대응 위치'로 적고, 없으면 미응답으로 알린다.
- 모의 채점은 '점수 예측'이 아니라 평가항목별 근거 준비도(분량·표 행·숫자·인용·빈칸)를 사람 제안서 기준과 비교한 것이다.
"""
import json
import re
import sys
from pathlib import Path

SKIP = ("type", "src", "icon", "cols", "widths", "center", "ratio", "height", "on", "alt", "html", "images", "dividers", "icon_svg")
CLAIM = re.compile(r"\d+\s*%\s*(?:향상|증가|감소|개선|상승|높|낮)|통상|일반적으로|대부분|많은 경우|효과적|최고|확실")
CITE = re.compile(r"\[E\d+\]")
SELF_PAGES = ("공고 요구사항 대응표", "근거 자료 목록")
PLACE = re.compile(r"\[(?:확인|자료 요청)\]")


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
    for c in doc.get("chapters", []):
        for s in c.get("sections", []):
            for p in s.get("pages", []):
                yield s.get("id", ""), p


def _ptext(p):
    return "\n".join(_texts(p.get("blocks", []))).replace("**", "")


def reqs_rows(doc, spec):
    rows = []
    for r in spec.get("reqs", []):
        kws = r.get("keywords", [])
        hit = []
        for sid, p in _pages(doc):
            if (p.get("heading") or "") in SELF_PAGES:
                continue
            t = _ptext(p) + " " + (p.get("heading") or "")
            ok = all(k in t for k in kws) if r.get("must_all", True) else any(k in t for k in kws)
            if kws and ok:
                hit.append(f"{sid} {p.get('heading', '')}")
        rows.append({"id": r["id"], "text": r["text"], "src": r.get("src", ""), "where": hit,
                     "status": "충족" if hit else "미응답"})
    return rows


def matrix_block(rows, title="공고 요구사항 대응표"):
    return {"type": "table", "title": title, "head": ["번호", "요구사항", "출처", "대응 위치"],
            "widths": ["7%", "36%", "20%", "37%"], "center": [0],
            "rows": [[r["id"], r["text"], r["src"], " · ".join(r["where"][:2]) or "미응답"] for r in rows]}


def run(doc, spec, add):
    for r in reqs_rows(doc, spec):
        if r["status"] == "미응답":
            add("H", "요구 미응답", f"{r['id']} {r['text']} — 대응하는 쪽이 없음({r['src']})", "")


def scorecard(doc, spec):
    pages = {}
    for sid, p in _pages(doc):
        pages.setdefault(sid, []).append(p)
    total = sum(len(v) for v in pages.values()) or 1
    out = []
    for e in spec.get("eval", []):
        ps = [p for sid in e.get("sections", []) for p in pages.get(sid, [])]
        n = len(ps)
        txt = "\n".join(_ptext(p) for p in ps)
        rows = [len(b["rows"]) for p in ps for b in p["blocks"] if b.get("type") == "table"]
        nums = len(re.findall(r"\d[\d,.]*", txt))
        cites = len(CITE.findall(txt))
        place = len(PLACE.findall(txt))
        want = e["points"] / 100 * total
        ind = {
            "분량(권장 대비)": min(n / want, 1) if want else 1,
            "쪽당 글자(800)": min((len(txt) / n if n else 0) / 800, 1),
            "표 평균 행(5)": min((sum(rows) / len(rows) if rows else 0) / 5, 1),
            "쪽당 숫자(8)": min((nums / n if n else 0) / 8, 1),
            "인용(2쪽당 1)": min((cites / n * 2 if n else 0), 1),
            "빈칸(쪽당 2 이하)": 1 if n and place / n <= 2 else max(0, 1 - (place / n - 2) / 4) if n else 0,
        }
        ready = round(100 * sum(ind.values()) / len(ind))
        weak = [k for k, v in sorted(ind.items(), key=lambda kv: kv[1]) if v < 0.75][:3]
        unsupported = []
        for p in ps:
            t = "\n".join(_ptext({"blocks": [b]}) for b in p.get("blocks", []) if b.get("type") not in ("table", "kv", "kpis"))
            if CITE.search(t):
                continue
            for s in re.split(r"(?<=[.음함임])\s+|\n", t):
                if CLAIM.search(s) and len(s) > 12:
                    unsupported.append(f"{p.get('heading', '')}: {s.strip()[:70]}")
        out.append({"item": e["item"], "points": e["points"], "pages": n, "want": round(want, 1), "ready": ready,
                    "weak": weak, "cites": cites, "place": place, "unsupported": unsupported[:6]})
    return out


def report_md(doc, spec):
    rows = reqs_rows(doc, spec)
    sc = scorecard(doc, spec)
    L = ["# 요구 대응·모의 채점 준비도", "", "※ 점수 예측이 아니라 근거 준비도(사람 제안서 기준 대비)입니다.", "", "## 1. 요구 대응", "", "| 번호 | 요구 | 출처 | 상태 | 대응 위치 |", "|---|---|---|---|---|"]
    for r in rows:
        L.append(f"| {r['id']} | {r['text']} | {r['src']} | {r['status']} | {' · '.join(r['where'][:2]) or '-'} |")
    L += ["", "## 2. 평가항목별 준비도", "", "| 평가항목 | 배점 | 분량(쪽) | 권장(쪽) | 인용 | 빈칸 | 준비도 | 약한 지표 |", "|---|---|---|---|---|---|---|---|"]
    for s in sc:
        L.append(f"| {s['item']} | {s['points']} | {s['pages']} | {s['want']} | {s['cites']} | {s['place']} | {s['ready']}% | {', '.join(s['weak']) or '-'} |")
    L += ["", "## 3. 근거 없이 단정한 문장(인용 없는 쪽의 수치·일반화)", ""]
    for s in sc:
        if s["unsupported"]:
            L.append(f"**{s['item']}**")
            L += [f"- {u}" for u in s["unsupported"]]
    return "\n".join(L)


if __name__ == "__main__":
    doc = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    spec = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
    md = report_md(doc, spec)
    if len(sys.argv) > 3:
        Path(sys.argv[3]).write_text(md, encoding="utf-8")
    print(md)
