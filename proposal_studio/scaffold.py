#!/usr/bin/env python3
"""골격 자동 생성: spec.json (+ plan.json + 회사 라이브러리) → proposal.json 골격 + alloc.json.

  python -m proposal_studio.scaffold <실행폴더> [--lib <회사.json>] [--theme brand]

- RFP 목차(spec.toc)의 각 절을 patterns.json 의 표준 절 패턴에 맞춰 쪽을 깐다(위에서부터 먼저 맞는 패턴).
- 쪽수 = 한도(page_limit)에서 표지·목차·장 표지를 뺀 예산을 배점 비중대로 배분(spec.alloc 로 직접 지정 가능).
- '{lib.키}' 는 회사 라이브러리 값으로, '{plan.키}' 는 1차 승인 기획(plan.json) 값으로 채운다. 값이 없으면 '[확인] 키'.
- 결과의 '[작성]'·'[확인]' 은 점검기(qa)가 '빈칸'으로 잡는다 → 0건이 될 때까지 Claude·사람이 채운다.
"""
import copy
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).parent
ROMAN = ["Ⅰ", "Ⅱ", "Ⅲ", "Ⅳ", "Ⅴ", "Ⅵ", "Ⅶ", "Ⅷ"]


def patterns():
    return json.loads((HERE / "patterns.json").read_text(encoding="utf-8"))["patterns"]


def pick(title):
    for p in patterns():
        if re.search(p["match"], title):
            return p
    return patterns()[-1]


def allocate(spec):
    """절별 쪽수. 고정 쪽(일반현황 등) 먼저, 나머지는 배점 가중치로."""
    toc = spec["toc"]
    if spec.get("alloc"):
        return {t["id"]: int(spec["alloc"].get(t["id"], 1)) for t in toc}
    nch = len({t["id"].split(".")[0] for t in toc})
    budget = int(spec.get("page_limit", 100) * 0.9) - 2 - nch  # 10% 여유
    alloc, w = {}, {}
    for t in toc:
        p = pick(t["title"])
        if p.get("fixed"):
            alloc[t["id"]] = p["fixed"]
    for e in spec.get("eval", []):
        secs = [s for s in e.get("sections", []) if s not in alloc]
        for s in secs:
            w[s] = w.get(s, 0) + e["points"] / len(secs)
    rest = budget - sum(alloc.values())
    free = [t["id"] for t in toc if t["id"] not in alloc]
    for s in free:
        w.setdefault(s, 1.5)  # 배점에 안 걸린 절 최소 가중
    tot = sum(w[s] for s in free) or 1
    for s in free:
        alloc[s] = max(1, round(rest * w[s] / tot))
    return alloc


def _sub(x, lib, plan):
    if isinstance(x, str):
        m = re.fullmatch(r"\{(lib|plan)\.([\w]+)\}", x)
        if m:
            src = lib if m.group(1) == "lib" else plan
            v = src.get(m.group(2))
            return copy.deepcopy(v) if v not in (None, "", []) else f"[확인] {m.group(2)}"
        return re.sub(r"\{(lib|plan)\.([\w]+)\}", lambda m: str((lib if m.group(1) == "lib" else plan).get(m.group(2)) or f"[확인] {m.group(2)}"), x)
    if isinstance(x, list):
        return [_sub(v, lib, plan) for v in x]
    if isinstance(x, dict):
        return {k: _sub(v, lib, plan) for k, v in x.items()}
    return x


def _fix(b):
    """치환 뒤 형식 보정: 표 rows·cards items 가 '[확인] …' 문자열이 되면 한 칸짜리로 바꾼다."""
    if b.get("type") in ("table", "matrix") and isinstance(b.get("rows"), str):
        n = len(b.get("head") or [1]) if isinstance(b.get("head"), list) else 2
        b["rows"] = [[b["rows"]] + [""] * (n - 1)]
    if b.get("type") == "table" and isinstance(b.get("head"), str):
        b["head"] = [b["head"]]
    if b.get("type") in ("cards", "kpis") and isinstance(b.get("items"), str):
        b["items"] = [{"title": b["items"], "label": b["items"], "value": "[확인]"}]
    if b.get("type") == "process" and isinstance(b.get("steps"), str):
        b["steps"] = [{"title": b["steps"]}]
    if b.get("type") == "org" and isinstance(b.get("teams"), str):
        b["teams"] = [{"title": b["teams"], "body": ""}]
    return b


def build(spec, lib=None, plan=None, theme=None):
    lib, plan = lib or {}, dict(plan or {})
    plan.setdefault("win_cards", plan.get("win_themes"))
    alloc = allocate(spec)
    areas = plan.get("areas") or spec.get("areas") or []
    chapters = {}
    chmeta = {c["no"]: c["title"] for c in spec.get("chapters", [])}
    for t in spec["toc"]:
        ci = int(t["id"].split(".")[0]) - 1
        no = ROMAN[ci]
        ch = chapters.setdefault(ci, {"no": no, "title": chmeta.get(no, f"[작성] {no}장"), "sections": []})
        p = pick(t["title"])
        evs = [f"{e['item']}({e['points']}점)" for e in spec.get("eval", []) if t["id"] in e.get("sections", [])]
        n = alloc[t["id"]]
        pages = []
        for pg in p["pages"]:
            if pg.get("repeat") == "areas":
                for a in (areas or ["[작성] 영역 A", "[작성] 영역 B"]):
                    q = copy.deepcopy(pg)
                    q["blocks"][0]["text"] = a
                    pages.append(q)
            else:
                pages.append(copy.deepcopy(pg))
        k = 1
        while len(pages) < n:
            g = copy.deepcopy(pick("~")["pages"][0])
            g["heading"] = f"[작성] 세부 방안 {k}"
            pages.append(g)
            k += 1
        pages = pages[:max(n, 1)]
        for pg in pages:
            pg.pop("repeat", None)
            pg["blocks"] = [_fix(b) for b in _sub(pg["blocks"], lib, plan)]
            pg["heading"] = _sub(pg["heading"], lib, plan)
            if evs:
                pg["eval"] = " · ".join(evs)
        ch["sections"].append({"id": t["id"], "title": t["title"], "pattern": p["id"], "pages": pages})
    rfp = spec.get("rfp", {})
    meta = {"title": rfp.get("title", "[작성] 사업명").split("-")[0].strip(), "subtitle": (rfp.get("title", "").split("-", 1) + [""])[1].strip(" 「」-"),
            "client": rfp.get("client", "[확인] 발주기관"), "bidder": lib.get("name", "[확인] 제안사"), "date": rfp.get("submit_date", "[확인] 제출일"),
            "short": rfp.get("title", ""), "theme": theme or plan.get("theme") or "story"}
    doc = {"meta": meta, "chapters": [chapters[k] for k in sorted(chapters)],
           "crossref": [{"item": e["item"], "points": e["points"], "group": e.get("group", ""), "answer": (plan.get("answers") or {}).get(e["item"], "[작성] 이 항목에 대한 본 제안 요지 1~2문장"),
                         "sections": e.get("sections", [])} for e in spec.get("eval", []) if e.get("sections")]}
    if plan.get("summary"):
        doc["summary"] = plan["summary"]
    return doc, alloc


def main(run, lib_path=None, theme=None):
    run = Path(run)
    spec = json.loads((run / "spec.json").read_text(encoding="utf-8"))
    plan = json.loads((run / "plan.json").read_text(encoding="utf-8")) if (run / "plan.json").exists() else {}
    lib = json.loads(Path(lib_path).read_text(encoding="utf-8")) if lib_path else {}
    doc, alloc = build(spec, lib, plan, theme)
    (run / "proposal.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
    (run / "alloc.json").write_text(json.dumps(alloc, ensure_ascii=False, indent=1), encoding="utf-8")
    return alloc


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    opt = dict(zip(a[1::2], a[2::2]))
    al = main(a[0], opt.get("--lib"), opt.get("--theme"))
    print(json.dumps(al, ensure_ascii=False), "합계", sum(al.values()), "쪽")
