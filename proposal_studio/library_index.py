#!/usr/bin/env python3
"""
과거 제안서 라이브러리 색인 — 제안서 본문·발표자료를 '쓸 수 있는 문단' 단위로 자르고, 인력 이력표를 뽑는다.

  python -m proposal_studio.library_index <manifest.json> <out_dir>
  manifest: [{"path": "...hwpx|pdf|pptx|txt", "title": "문서명", "kind": "own|competitor", "year": "2025", "client": "발주기관", "outcome": "낙찰|탈락|미상"}]

결과(out_dir, 비공개 영역에만 둔다 — 공개 저장소 금지):
  kb.json      [{id, src, kind, year, client, heading, text, keys}]  — 집필 때 '비슷한 과거 문단' 추천에 쓰임
  people.json  [{id, name, role, edu, career, cert, duty, src}]       — 인력 자동 배치용(개인정보: 계정 비공개 저장소에만)
증빙 파일(졸업·자격·보험·납세·등기 등)은 manifest 에 넣지 않는다.
"""
import hashlib
import json
import re
import subprocess
import sys
import zipfile
from pathlib import Path

from lxml import etree

L = lambda e: etree.QName(e).localname  # noqa: E731
HEAD = re.compile(r"^\s*(?:[ⅠⅡⅢⅣⅤⅥⅦ]\.|\d{1,2}\.\s|[가-하]\.\s|[■□▣◆]\s?|\d{1,2}\)\s)")
STOP = set("및 의 을 를 위한 대상 관련 추진 지원 등 통해 있는 하는 한 위해 이 그 수 것 대한 따른 통한 함 임".split())


def _t(e):
    return "".join(x.text or "" for x in e.iter() if L(x) == "t").strip()


def hwpx_lines(path):
    """본문 문단은 그대로, 표는 행 단위 'a | b | c' 로. 표는 people 추출용으로 따로도 돌려준다."""
    lines, tables = [], []
    with zipfile.ZipFile(path) as z:
        names = sorted([n for n in z.namelist() if re.match(r"Contents/section\d+\.xml$", n)], key=lambda n: int(re.findall(r"\d+", n)[0]))
        for n in names:
            root = etree.fromstring(z.read(n))
            for p in root:
                if L(p) != "p":
                    continue
                tbls = [e for e in p.iter() if L(e) == "tbl"]
                if tbls:
                    for tb in tbls:
                        if any(L(a) == "tbl" for a in tb.iterancestors()):
                            continue
                        rows = []
                        for tr in (x for x in tb if L(x) == "tr"):
                            rows.append([_t(tc) for tc in tr if L(tc) == "tc"])
                        tables.append(rows)
                        for r in rows:
                            s = " | ".join(c for c in r if c)
                            if s:
                                lines.append(s)
                else:
                    s = _t(p)
                    if s:
                        lines.append(s)
    return lines, tables


def pdf_lines(path):
    r = subprocess.run(["pdftotext", "-layout", str(path), "-"], capture_output=True, text=True, timeout=300)
    return [re.sub(r"\s{2,}", "  ", l).strip() for l in r.stdout.splitlines() if l.strip()], []


def pptx_lines(path):
    from pptx import Presentation
    lines, tables = [], []
    for i, sl in enumerate(Presentation(str(path)).slides, 1):
        lines.append(f"■ 슬라이드 {i}")
        for sh in sl.shapes:
            if getattr(sh, "has_table", False) and sh.has_table:
                rows = [[c.text.strip() for c in r.cells] for r in sh.table.rows]
                tables.append(rows)
                lines += [" | ".join(c for c in r if c) for r in rows if any(r)]
            elif getattr(sh, "has_text_frame", False) and sh.has_text_frame:
                lines += [p.text.strip() for p in sh.text_frame.paragraphs if p.text.strip()]
    return lines, tables


def keys(text, n=12):
    ws = [w for w in re.findall(r"[가-힣A-Za-z]{2,}", text) if w not in STOP]
    c = {}
    for w in ws:
        c[w] = c.get(w, 0) + 1
    return [w for w, _ in sorted(c.items(), key=lambda x: -x[1])[:n]]


def chunks(lines, meta, lo=260, hi=900):
    out, cur, head = [], [], meta.get("title", "")
    def flush():
        txt = "\n".join(cur).strip()
        if len(txt) >= 80:
            cid = hashlib.sha1((meta["title"] + head + txt[:200]).encode()).hexdigest()[:12]
            out.append({"id": cid, "src": meta["title"], "kind": meta.get("kind", "own"), "year": meta.get("year", ""), "client": meta.get("client", ""),
                        "outcome": meta.get("outcome", "미상"), "heading": head[:80], "text": txt[:hi], "keys": keys(head + " " + txt)})
    for l in lines:
        if HEAD.match(l) and len(l) <= 60 and sum(len(x) for x in cur) >= lo:
            flush()
            cur, head = [], l
        elif HEAD.match(l) and len(l) <= 60 and not cur:
            head = l
        else:
            cur.append(l)
            if sum(len(x) for x in cur) >= hi:
                flush()
                cur = []
    flush()
    return out


PCOL = {"name": r"성\s*명|이\s*름|강사명", "role": r"직\s*위|직\s*책|역\s*할|구\s*분|분\s*야", "edu": r"학\s*력|전공|학위", "career": r"경\s*력|주요\s*이력|이\s*력",
        "cert": r"자\s*격", "duty": r"담당\s*업무|업\s*무|담당", "org": r"소\s*속"}


def people_from_tables(tables, src):
    out = []
    for rows in tables:
        if len(rows) < 2:
            continue
        hi = next((i for i, r in enumerate(rows[:3]) if any(re.search(PCOL["name"], c or "") for c in r)), None)
        if hi is None:
            continue
        head = rows[hi]
        if sum(1 for c in head if any(re.search(p, c or "") for k, p in PCOL.items() if k != "name")) < 2:
            continue
        col = {}
        for k, p in PCOL.items():
            j = next((j for j, c in enumerate(head) if re.search(p, c or "")), None)
            if j is not None and j not in col.values():
                col[k] = j
        for r in rows[hi + 1:]:
            nm = r[col["name"]] if col.get("name") is not None and col["name"] < len(r) else ""
            nm = re.sub(r"\s+", "", nm or "")
            if not re.fullmatch(r"[가-힣]{2,4}", nm or ""):
                continue
            rec = {k: (r[j].strip() if j < len(r) else "") for k, j in col.items()}
            rec["name"] = nm
            rec["src"] = src
            rec["id"] = hashlib.sha1((nm + src + rec.get("role", "")).encode()).hexdigest()[:10]
            out.append(rec)
    return out


def main(a):
    if len(a) < 2:
        sys.exit(__doc__)
    man = json.loads(Path(a[0]).read_text(encoding="utf-8"))
    outd = Path(a[1])
    outd.mkdir(parents=True, exist_ok=True)
    kb, people = [], []
    for m in man:
        p = Path(m["path"])
        ext = p.suffix.lower()
        if ext == ".hwpx":
            lines, tabs = hwpx_lines(p)
        elif ext == ".pdf":
            lines, tabs = pdf_lines(p)
        elif ext == ".pptx":
            lines, tabs = pptx_lines(p)
        else:
            lines, tabs = [l.strip() for l in p.read_text(encoding="utf-8").splitlines() if l.strip()], []
        ch = chunks(lines, m)
        kb += ch
        if m.get("kind", "own") == "own":
            people += people_from_tables(tabs, m["title"])
        print(f"{m['title'][:40]}: 문단 {len(ch)} · 인력 {len(people_from_tables(tabs, m['title'])) if m.get('kind','own')=='own' else 0}")
    seen, uniq = set(), []
    for c in kb:
        if c["id"] not in seen:
            seen.add(c["id"])
            uniq.append(c)
    pmap = {}
    for pr in people:
        k = (pr["name"], pr.get("role", ""))
        if k not in pmap or len(json.dumps(pr, ensure_ascii=False)) > len(json.dumps(pmap[k], ensure_ascii=False)):
            pmap[k] = pr
    (outd / "kb.json").write_text(json.dumps(uniq, ensure_ascii=False), encoding="utf-8")
    (outd / "people.json").write_text(json.dumps(list(pmap.values()), ensure_ascii=False), encoding="utf-8")
    print(f"합계: 문단 {len(uniq)} · 인력 {len(pmap)} → {outd}")


if __name__ == "__main__":
    main(sys.argv[1:])
