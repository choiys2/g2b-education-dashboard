#!/usr/bin/env python3
"""제안서 스튜디오 렌더러: proposal.json → HTML(본문·요약서·발표) → PDF.

  python -m proposal_studio.render <proposal.json> <출력폴더> [--theme story] [--formats body,summary,slides]

- 디자인은 templates/doc.html.j2 한 장 + themes.json 색 토큰으로만 정해진다(테마 추가 = JSON 한 항목).
- 외부 텍스트는 전부 이스케이프하고 **굵게**·==강조== 만 되살린다.
- PDF 는 Playwright(Chromium)로 찍고, 페이지 넘침·쪽수를 render_report.json 에 남긴다(qa.py 가 읽음).
"""
import json
import re
import subprocess
import sys
from html import escape
from pathlib import Path

from jinja2 import Environment, FileSystemLoader
from markupsafe import Markup

HERE = Path(__file__).parent
ROMAN = ["Ⅰ", "Ⅱ", "Ⅲ", "Ⅳ", "Ⅴ", "Ⅵ", "Ⅶ", "Ⅷ"]


def md(s):
    s = escape(str(s or ""))
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"==(.+?)==", r"<mark>\1</mark>", s)
    s = re.sub(r"__(?=[^\s_])(.+?[^\s_]|[^\s_])__", r"<u><strong>\1</strong></u>", s)
    s = re.sub(r"!!(.+?)!!", r'<span class="hl">\1</span>', s)
    return Markup(s.replace("\n", "<br>"))


def md_br(s):
    return Markup(escape(str(s or "")).replace("\n", "<br>"))


def themes():
    return json.loads((HERE / "themes.json").read_text(encoding="utf-8"))["themes"]


def theme(tid):
    for t in themes():
        if t["id"] == tid:
            t = dict(t)
            bg = t["vars"].get("cover-bg", "#ffffff").lstrip("#")
            r, g, b = (int(bg[i:i + 2], 16) for i in (0, 2, 4))
            t["dark_cover"] = (0.299 * r + 0.587 * g + 0.114 * b) < 128
            return t
    raise SystemExit(f"테마 없음: {tid} (가능: {', '.join(x['id'] for x in themes())})")


def deco_svg(t, w=600, h=300):
    v = t["vars"]
    p, s, a = v["primary"], v["secondary"], v["accent"]
    kind = t.get("deco", "hills")
    if kind == "hills":
        return (f'<svg viewBox="0 0 {w} {h}" preserveAspectRatio="xMidYMax slice" width="100%" height="100%">'
                f'<circle cx="480" cy="70" r="26" fill="{a}" opacity=".9"/>'
                f'<path d="M0 190 Q120 120 240 175 T480 160 T600 150 V300 H0Z" fill="{s}" opacity=".55"/>'
                f'<path d="M0 230 Q150 170 300 220 T600 205 V300 H0Z" fill="{s}"/>'
                f'<path d="M0 262 Q200 232 400 258 T600 250 V300 H0Z" fill="{p}"/>'
                + "".join(f'<rect x="{90 + i * 34}" y="{150 - (i % 3) * 14}" width="24" height="{70 + (i % 3) * 14}" rx="3" fill="{c}" opacity=".9"/>'
                          for i, c in enumerate([p, a, s, p, a]))
                + "</svg>")
    if kind == "grid":
        lines = "".join(f'<line x1="{x}" y1="0" x2="{x - 160}" y2="{h}" stroke="{s}" stroke-width="1" opacity=".35"/>' for x in range(0, w + 200, 40))
        return (f'<svg viewBox="0 0 {w} {h}" preserveAspectRatio="xMidYMid slice" width="100%" height="100%">{lines}'
                f'<rect x="0" y="{h - 26}" width="{w}" height="26" fill="{a}"/><rect x="0" y="{h - 34}" width="{w * .6}" height="8" fill="{s}"/></svg>')
    if kind == "waves":
        return (f'<svg viewBox="0 0 {w} {h}" preserveAspectRatio="xMidYMax slice" width="100%" height="100%">'
                f'<path d="M0 160 C150 100 300 220 600 140 V300 H0Z" fill="{s}" opacity=".35"/>'
                f'<path d="M0 210 C200 150 380 270 600 200 V300 H0Z" fill="{p}" opacity=".8"/>'
                f'<path d="M0 250 C180 220 420 290 600 245 V300 H0Z" fill="{p}"/>'
                f'<circle cx="90" cy="80" r="18" fill="{a}"/></svg>')
    dots = "".join(f'<circle cx="{x}" cy="{y}" r="{1.6 + ((x * y) % 5) / 3}" fill="{s if (x + y) % 3 else a}" opacity="{.25 + ((x + y) % 7) / 10}"/>'
                   for x in range(10, w, 22) for y in range(10, h, 22))
    return f'<svg viewBox="0 0 {w} {h}" preserveAspectRatio="xMidYMid slice" width="100%" height="100%">{dots}</svg>'


def _env():
    env = Environment(loader=FileSystemLoader(str(HERE / "templates")), autoescape=True, trim_blocks=True, lstrip_blocks=True)
    env.filters["md"] = md
    env.filters["md_br"] = md_br
    return env


def body_pages(doc, style=None):
    """본문: 표지 → 목차 → (장 간지 → 내용 페이지)*. 목차 쪽 번호는 각 절의 첫 쪽."""
    pages = [{"kind": "cover"}, {"kind": "toc"}]
    xref = None
    if doc.get("crossref"):  # 제안사항 조견표: 평가항목 → 우리 제안 요지 → 쪽수 (플레이북 2-1)
        xref = {"kind": "content", "sno": "", "stitle": "제안사항 조견표", "chlabel": "평가항목별 대응", "heading": "제안요청 평가항목 ↔ 본 제안 요지 ↔ 쪽", "icon": "⇄", "sid": "xref", "blocks": []}
        pages.append(xref)
        xref["pno"] = len(pages)
    toc = []
    first_of = {}
    chpage, lab = {}, {}
    chpage_last = None
    for ci, ch in enumerate(doc["chapters"]):
        chno = ch.get("no") or ROMAN[ci]
        chpage_last = None
        pages.append({"kind": "divider", "no": chno, "title": ch["title"], "sections": ch["sections"]})
        tsec = []
        for si, sec in enumerate(ch["sections"]):
            sno = sec.get("no") or f"{si + 1:02d}"
            sid = sec.get("id") or f"{ci + 1}.{si + 1}"
            first = chpage_last if (sec.get("start_on_prev") and chpage_last) else None
            for pi, pg in enumerate(sec.get("pages", [])):
                chpage[ci] = chpage.get(ci, 0) + 1
                p = dict(pg, kind="content", sno=sno, stitle=sec["title"], chlabel=f"{chno}. {ch['title']}", sid=sid,
                         chno=chno, chtitle=ch["title"], snum=si + 1, spi=pi + 1, plabel=f"{chno}-{chpage[ci]}")
                pages.append(p)
                p["pno"] = len(pages)
                first = first or p["pno"]
                lab[p["pno"]] = p["plabel"]
                chpage_last = p["pno"]
            tsec.append({"no": sno, "title": sec["title"], "page": (lab.get(first) if style == "v24" else first)})
            first_of[sid] = (first, len(pages))
        toc.append({"no": chno, "title": ch["title"], "sections": tsec})
    pages[1]["chapters"] = toc
    if xref:
        rows = []
        for x in doc["crossref"]:
            rng = [first_of[s] for s in x.get("sections", []) if s in first_of and first_of[s][0]]
            if style == "v24":
                pg = ", ".join(f"{lab[a]}~{lab[b].split('-')[1]}" if b > a and lab[a].split('-')[0] == lab[b].split('-')[0] else (f"{lab[a]}~{lab[b]}" if b > a else lab[a]) for a, b in rng) or "-"
            else:
                pg = ", ".join(f"{a}~{b}" if b > a else str(a) for a, b in rng) or "-"
            rows.append([f"{x['item']} ({x.get('points', '-')}점)", x.get("answer", ""), pg, x.get("group") or "", x])
        if style == "v24":  # 2024 비상 조견표: 평가부문 | 평가항목 | 배점 | 해당 페이지
            prev, vrows = None, []
            for r_ in rows:
                g = r_[3]
                vrows.append([g if g != prev else "", r_[4]["item"], str(r_[4].get("points", "-")), r_[2]])
                prev = g
            xref.update(stitle="제안서 평가를 위한 조견표", heading=None, chlabel="")
            xref["blocks"] = [{"type": "table", "head": ["평가부문", "평가항목", "배점", "해당 페이지"], "rows": vrows, "widths": ["22%", "38%", "14%", "26%"], "center": [0, 2, 3]}]
            return pages
        rows = [r_[:3] for r_ in rows]
        xref["blocks"] = [{"type": "table", "head": ["평가항목(배점)", "본 제안 요지", "쪽"], "rows": rows, "widths": ["24%", "62%", "14%"], "center": [2]},
                          {"type": "callout", "title": "읽는 법", "text": "각 절 머리의 **평가항목** 표시와 이 표의 쪽 번호가 일치합니다."}]
    return pages


SUMMARY_TYPES = ("lead", "kpis", "cards", "process", "bullets")


def summary_pages(doc):
    """요약서: proposal.json 의 summary 가 있으면 그대로, 없으면 절마다 핵심 블록 2개를 뽑아 자동 구성."""
    pages = [{"kind": "cover"}]
    src = doc.get("summary")
    if not src:
        src = []
        for ch in doc["chapters"]:
            for sec in ch["sections"]:
                blocks = [b for pg in sec.get("pages", []) for b in pg.get("blocks", []) if b.get("type") in SUMMARY_TYPES][:2]
                if blocks:
                    src.append({"stitle": sec["title"], "chlabel": ch["title"], "blocks": blocks})
    for i, s in enumerate(src):
        pages.append(dict(s, kind="content", sno=s.get("sno") or f"{i + 1:02d}", sid=f"S{i + 1}", chlabel=s.get("chlabel", "제안요약")))
        pages[-1]["pno"] = len(pages)
    return pages


def slide_pages(doc):
    pages = [{"kind": "cover"}]
    src = doc.get("slides")
    if not src:
        src = []
        for ch in doc["chapters"]:
            for sec in ch["sections"]:
                bl = [b for pg in sec.get("pages", []) for b in pg.get("blocks", [])]
                pick = [b for b in bl if b.get("type") == "lead"][:1] + [b for b in bl if b.get("type") in ("kpis", "cards", "process")][:1]
                if len(pick) < 2:
                    bb = next((b for b in bl if b.get("type") == "bullets"), None)
                    if bb:
                        pick.append(dict(bb, items=bb["items"][:5]))
                if pick:
                    src.append({"title": sec["title"], "chlabel": ch["title"], "blocks": pick})
    for i, s in enumerate(src):
        pages.append({"kind": "content", "sno": f"{i + 1:02d}", "stitle": s["title"], "chlabel": s.get("chlabel", ""),
                      "heading": s.get("heading"), "blocks": s["blocks"], "sid": f"P{i + 1}", "notes": s.get("notes", "")})
        pages[-1]["pno"] = len(pages)
    return pages


# 독서 스타일 근거 블록(사진·화면·양식·교안) — qa 가 '근거 있는 쪽'으로 센다
EVIDENCE_TYPES = {"people", "shots", "form", "lesson2", "numlist"}
DIAGRAM_TYPES = {"fig", "cycle", "pyramid", "venn", "roadmap", "funnel", "hub", "bars", "donut",
                 "band", "steps", "vflow", "numcards", "tracks", "members", "versus", "arch", "pair", "board"}


def _icons():
    try:
        return {k: v for k, v in json.loads((HERE / "assets" / "icons.json").read_text(encoding="utf-8"))["icons"].items()}
    except Exception:
        return {}


def prerender_diagrams(doc):
    """도식 블록(cycle·hub 등)과 카드 아이콘(lucide 이름)을 SVG 로 바꾼다. 웹 앱과 같은 diagrams.js 를 node 로 실행."""
    import copy
    doc = copy.deepcopy(doc)
    icons, jobs = _icons(), []

    def walk(blocks):
        for b in blocks or []:
            if not isinstance(b, dict):
                continue
            if b.get("type") == "svg":  # 원본 문서에 직접 넣은 SVG/HTML 은 받지 않는다(도식 생성기 결과만 허용)
                b.clear(); b["type"] = "spacer"
            elif b.get("type") in DIAGRAM_TYPES:
                jobs.append((b, None, dict(b)))
            elif b.get("type") == "cards":
                for c in b.get("items") or []:
                    if isinstance(c, dict) and str(c.get("icon") or "") in icons:
                        jobs.append((c, "icon", {"__icon": c["icon"], "size": 26}))
            elif b.get("type") == "columns":
                for col in b.get("cols") or []:
                    walk(col)

    for ch in doc.get("chapters", []):
        for sec in ch.get("sections", []):
            for pg in sec.get("pages", []):
                walk(pg.get("blocks"))
    for key in ("summary", "slides"):
        for pg in doc.get(key) or []:
            walk(pg.get("blocks"))
    if not jobs:
        return doc
    r = subprocess.run(["node", str(HERE / "diagrams_cli.cjs")], input=json.dumps({"icons": icons, "blocks": [j[2] for j in jobs]}),
                       capture_output=True, text=True, timeout=120)
    if r.returncode != 0:
        raise SystemExit("도식 변환 실패: " + r.stderr[-400:])
    for (obj, kind, _), html in zip(jobs, json.loads(r.stdout)):
        if kind == "icon":
            obj["icon_svg"] = html
        else:
            obj.clear(); obj.update({"type": "svg", "html": html})
    return doc


def render_html(doc, mode, tid, show_eval=None, measure=False):
    show_eval = (mode == "body") if show_eval is None else show_eval
    t = theme(tid)
    doc = prerender_diagrams(doc)
    pages = body_pages(doc, t.get("style")) if mode == "body" else {"summary": summary_pages, "slides": slide_pages}[mode](doc)
    meta = dict(doc["meta"])
    if t.get("logos") == "visang" and not meta.get("logos"):
        import base64
        meta["logos"] = [f"data:image/{'png' if f.endswith('png') else 'jpeg'};base64," + base64.b64encode((HERE / "assets" / f).read_bytes()).decode()
                         for f in ("logo_visang.png", "logo_vivasam.jpg") if (HERE / "assets" / f).exists()]
    if mode == "summary":
        meta.setdefault("cover_label", "제안요약서")
    html = _env().get_template("doc.html.j2").render(meta=meta, pages=pages, theme=t, mode=mode, deco_svg=Markup(deco_svg(t)), show_eval=show_eval, measure=measure)
    return html, pages


def to_pdf(html_path, pdf_path, shots_dir=None, shots=0):
    """Playwright 로 PDF. 넘친 페이지·총 쪽수를 돌려준다."""
    js = HERE / "pdf.cjs"
    cmd = ["node", str(js), str(html_path), str(pdf_path)] + ([str(shots_dir), str(shots)] if shots_dir else [])
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
    if r.returncode != 0:
        raise SystemExit("PDF 실패: " + (r.stderr or r.stdout)[-800:])
    return json.loads(r.stdout.strip().splitlines()[-1])


def build(doc_path, out, tid=None, formats=("body", "summary", "slides"), shots=0):
    doc = json.loads(Path(doc_path).read_text(encoding="utf-8"))
    tid = tid or doc["meta"].get("theme") or "story"
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    rep = {"theme": tid, "outputs": {}}
    names = {"body": "본문", "summary": "제안요약서", "slides": "발표"}
    for f in formats:
        html, pages = render_html(doc, f, tid)
        hp = out / f"{names[f]}_{tid}.html"
        hp.write_text(html, encoding="utf-8")
        info = to_pdf(hp, hp.with_suffix(".pdf"), out / "shots" / f"{f}_{tid}" if shots else None, shots)
        rep["outputs"][f] = dict(info, html=hp.name, pdf=hp.with_suffix(".pdf").name,
                                 content_pages=sum(1 for p in pages if p["kind"] == "content"),
                                 evidence_pages=sum(1 for p in pages if p.get("evidence")))
        if f == "slides":
            notes = [f"## {p['sno']}. {p['stitle']}\n{p.get('notes') or '(대본 없음)'}\n" for p in pages if p["kind"] == "content"]
            (out / f"발표대본_{tid}.md").write_text("# 발표 대본\n\n" + "\n".join(notes), encoding="utf-8")
    (out / f"render_report_{tid}.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1), encoding="utf-8")
    return rep


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) < 2:
        sys.exit(__doc__)
    opt = {k: v for k, v in zip(a[2::2], a[3::2])}
    fm = tuple((opt.get("--formats") or "body,summary,slides").split(","))
    print(json.dumps(build(a[0], a[1], opt.get("--theme"), fm, int(opt.get("--shots", 0))), ensure_ascii=False, indent=1))
