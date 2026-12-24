#!/usr/bin/env python3
"""
한글(HWPX) 출력 — 발주처 RFP 한글 파일을 골격으로 쓴다(쪽 설정·글꼴·문서 구조가 제출처 서식 그대로).

  python -m proposal_studio.hwpx_export body  <proposal.json> <rfp.hwpx> <out.hwpx> [--theme vivasam]
  python -m proposal_studio.hwpx_export forms <rfp.hwpx> <values.json> <out.hwpx>
  python -m proposal_studio.hwpx_export labels <rfp.hwpx>          별지 서식의 빈칸 이름 목록(값 JSON 만들 때)

본문: 글·표는 한글에서 고칠 수 있는 진짜 문단·표로, 도식(순환·추진체계 등)은 고화질 그림으로 넣는다.
별지: RFP 의 【별지 제n호 서식】 표에서 '이름 칸' 오른쪽 빈칸을 values.json {"이름": "값"} 으로 채운다(날인·연락처는 비워 둔다).
원칙(hwpx 스킬): XML 은 lxml 로만 조작, 문자열 조립 금지, 바꾼 문단은 linesegarray 삭제, mimetype 무압축 첫 항목.
"""
import copy
import html as html_lib
import json
import random
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

from lxml import etree

HERE = Path(__file__).parent
NS = {"hp": "http://www.hancom.co.kr/hwpml/2011/paragraph", "hh": "http://www.hancom.co.kr/hwpml/2011/head",
      "hc": "http://www.hancom.co.kr/hwpml/2011/core", "hs": "http://www.hancom.co.kr/hwpml/2011/section",
      "opf": "http://www.idpf.org/2007/opf/"}
HP = "{%s}" % NS["hp"]
HH = "{%s}" % NS["hh"]
HC = "{%s}" % NS["hc"]
L = lambda e: etree.QName(e).localname  # noqa: E731
ROMAN = "ⅠⅡⅢⅣⅤⅥⅦⅧ"


def _plain(s):
    return re.sub(r"\*\*|==|__", "", str(s or ""))


def _segments(s):
    """'**굵게**' 를 (글, 굵게?) 조각으로."""
    out = []
    for i, part in enumerate(re.split(r"\*\*", re.sub(r"==|__", "", str(s or "")))):
        if part:
            out.append((part, i % 2 == 1))
    return out or [("", False)]


def _unzip(src, dst):
    with zipfile.ZipFile(src) as z:
        z.extractall(dst)


def _zip(src_dir, out):
    src_dir = Path(src_dir)
    with zipfile.ZipFile(out, "w") as z:
        mt = src_dir / "mimetype"
        if mt.exists():
            z.write(mt, "mimetype", compress_type=zipfile.ZIP_STORED)
        for p in sorted(src_dir.rglob("*")):
            if p.is_file() and p.name != "mimetype":
                z.write(p, str(p.relative_to(src_dir)), compress_type=zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(out) as z:
        assert z.testzip() is None, "ZIP 손상"
        for n in z.namelist():
            if n.endswith(".xml"):
                etree.fromstring(z.read(n))  # 모든 XML 파싱 가능 확인


def _write(tree, path):
    tree.write(str(path), xml_declaration=True, encoding=tree.docinfo.encoding or "UTF-8", standalone=tree.docinfo.standalone)


class Styles:
    """header.xml 에 제안서용 글자·문단·테두리 모양을 새 id 로 추가한다(기존 모양은 건드리지 않음)."""

    def __init__(self, header_tree, theme_vars):
        self.t = header_tree
        r = header_tree.getroot()
        self.cp_box = next(e for e in r.iter() if L(e) == "charProperties")
        self.pp_box = next(e for e in r.iter() if L(e) == "paraProperties")
        self.bf_box = next(e for e in r.iter() if L(e) == "borderFills")
        cps = [e for e in self.cp_box if L(e) == "charPr"]
        pps = [e for e in self.pp_box if L(e) == "paraPr"]
        bfs = [e for e in self.bf_box if L(e) == "borderFill"]
        nb = [c for c in cps if not any(L(x) in ("bold", "italic") for x in c) and c.get("textColor", "#000000").upper() == "#000000"]
        self.base_cp = min(nb or cps, key=lambda c: abs(int(c.get("height", 1000)) - 1100))
        self.base_pp = next((p for p in pps if p.find(f"{HH}align") is not None and p.find(f"{HH}align").get("horizontal") == "JUSTIFY"), pps[0])
        solid = [b for b in bfs if all((b.find(f"{HH}{k}") is not None and b.find(f"{HH}{k}").get("type") == "SOLID") for k in ("leftBorder", "rightBorder", "topBorder", "bottomBorder"))]
        self.base_bf = next((b for b in solid if b.find(f"{HC}fillBrush") is None), solid[0] if solid else bfs[0])
        self.next = {k: max(int(e.get("id")) for e in box) + 1 for k, box in (("cp", cps), ("pp", pps), ("bf", bfs))}
        v = theme_vars
        self.c = {"primary": v.get("primary", "#1E2F86"), "dark": v.get("primary-dark", "#14205E"), "soft": v.get("secondary-soft", "#EEF1FB"),
                  "line": v.get("line", "#C9CED8"), "muted": v.get("muted", "#555555")}
        self.char = {k: self._cp(*a) for k, a in {
            "title": (2400, True, self.c["dark"]), "h1": (2000, True, self.c["dark"]), "h2": (1500, True, self.c["dark"]),
            "h3": (1250, True, self.c["primary"]), "body": (1100, False, "#000000"), "bold": (1100, True, "#000000"),
            "small": (950, False, self.c["muted"]), "cell": (1000, False, "#000000"), "cellb": (1000, True, self.c["dark"]),
            "white": (1000, True, "#FFFFFF")}.items()}
        self.para = {k: self._pp(*a) for k, a in {
            "body": ("JUSTIFY", 160, 300, 0), "head": ("LEFT", 150, 900, 1), "head2": ("LEFT", 150, 500, 1),
            "center": ("CENTER", 140, 200, 0), "cell": ("LEFT", 130, 0, 0), "cellc": ("CENTER", 130, 0, 0),
            "indent": ("JUSTIFY", 160, 150, 0)}.items()}
        self.border = {"td": self._bf(None), "th": self._bf(self.c["soft"]), "band": self._bf(self.c["dark"])}
        for box in (self.cp_box, self.pp_box, self.bf_box):
            box.set("itemCnt", str(len([e for e in box if etree.QName(e).localname in ("charPr", "paraPr", "borderFill")])))

    def _id(self, k):
        i = self.next[k]
        self.next[k] += 1
        return str(i)

    def _cp(self, height, bold, color):
        c = copy.deepcopy(self.base_cp)
        c.set("id", self._id("cp"))
        c.set("height", str(height))
        c.set("textColor", color)
        for x in list(c):
            if L(x) in ("bold", "italic"):
                c.remove(x)
        if bold:
            ul = next((x for x in c if L(x) == "underline"), None)
            b = etree.Element(f"{HH}bold")
            (ul.addprevious(b) if ul is not None else c.append(b))
        self.cp_box.append(c)
        return c.get("id")

    def _pp(self, align, spacing, prev, keep):
        p = copy.deepcopy(self.base_pp)
        p.set("id", self._id("pp"))
        a = p.find(f"{HH}align")
        if a is not None:
            a.set("horizontal", align)
        bs = p.find(f"{HH}breakSetting")
        if bs is not None:
            bs.set("keepWithNext", str(keep))
        for m in p.iter():
            if L(m) == "lineSpacing":
                m.set("type", "PERCENT")
                m.set("value", str(spacing))
            if L(m) in ("left", "intent", "right") and m.tag.startswith(HC):
                m.set("value", "0")
            if L(m) == "prev" and m.tag.startswith(HC):
                m.set("value", str(prev))
            if L(m) == "next" and m.tag.startswith(HC):
                m.set("value", "0")
        self.pp_box.append(p)
        return p.get("id")

    def _bf(self, fill):
        b = copy.deepcopy(self.base_bf)
        b.set("id", self._id("bf"))
        for k in ("leftBorder", "rightBorder", "topBorder", "bottomBorder"):
            e = b.find(f"{HH}{k}")
            if e is not None:
                e.set("type", "SOLID")
                e.set("width", "0.12 mm")
                e.set("color", "#9AA3B2")
        for x in list(b):
            if L(x) == "fillBrush":
                b.remove(x)
        if fill:
            fb = etree.SubElement(b, f"{HC}fillBrush")
            etree.SubElement(fb, f"{HC}winBrush", faceColor=fill, hatchColor="#000000", alpha="0")
        self.bf_box.append(b)
        return b.get("id")


class Builder:
    def __init__(self, sec_root, styles, template_tbl, template_pic, content_w):
        self.sec = sec_root
        self.st = styles
        self.tbl_t = template_tbl
        self.pic_t = template_pic
        self.W = content_w
        self.pid = 1000
        self.images = []  # (id, path)

    def _p(self, para, page_break=False):
        self.pid += 1
        return etree.Element(f"{HP}p", id=str(self.pid), paraPrIDRef=self.st.para[para], styleIDRef="0",
                             pageBreak="1" if page_break else "0", columnBreak="0", merged="0")

    def _runs(self, p, text, char="body", bold_char="bold"):
        for seg, b in _segments(text):
            r = etree.SubElement(p, f"{HP}run", charPrIDRef=self.st.char[bold_char if b else char])
            etree.SubElement(r, f"{HP}t").text = seg
        return p

    def para(self, text, char="body", para="body", page_break=False, bold_char="bold"):
        p = self._runs(self._p(para, page_break), text, char, bold_char)
        self.sec.append(p)
        return p

    def blank(self):
        self.para("", "small", "cell")

    def table(self, rows, head=None, widths=None, center=()):
        rows = [[_plain(c) if not isinstance(c, (list, dict)) else _plain(json.dumps(c, ensure_ascii=False)) for c in (r if isinstance(r, list) else [r])] for r in rows]
        allr = ([[_plain(h) for h in head]] if head else []) + rows
        if not allr:
            return
        ncol = max(len(r) for r in allr)
        allr = [r + [""] * (ncol - len(r)) for r in allr]
        if widths and len(widths) == ncol:
            ws = [float(str(w).strip("%") or 0) for w in widths]
            tot = sum(ws) or ncol
            cw = [max(1200, int(self.W * w / tot)) for w in ws]
        else:
            cw = [self.W // ncol] * ncol
        cw[-1] = self.W - sum(cw[:-1])
        tbl = copy.deepcopy(self.tbl_t)
        for x in list(tbl):
            if L(x) == "tr":
                tbl.remove(x)
        tbl.set("id", str(random.randint(10 ** 9, 2 * 10 ** 9)))
        tbl.set("rowCnt", str(len(allr)))
        tbl.set("colCnt", str(ncol))
        tbl.set("borderFillIDRef", self.st.border["td"])
        tbl.set("repeatHeader", "1" if head else "0")
        rh = 1700
        sz = tbl.find(f"{HP}sz")
        sz.set("width", str(self.W))
        sz.set("height", str(rh * len(allr)))
        for ri, r in enumerate(allr):
            tr = etree.SubElement(tbl, f"{HP}tr")
            is_h = bool(head) and ri == 0
            for ci, val in enumerate(r):
                tc = etree.SubElement(tr, f"{HP}tc", name="", header="1" if is_h else "0", hasMargin="0", protect="0", editable="0", dirty="0",
                                      borderFillIDRef=self.st.border["th" if is_h else "td"])
                sl = etree.SubElement(tc, f"{HP}subList", id="", textDirection="HORIZONTAL", lineWrap="BREAK", vertAlign="CENTER",
                                      linkListIDRef="0", linkListNextIDRef="0", textWidth="0", textHeight="0", hasTextRef="0", hasNumRef="0")
                for line in str(val).split("\n") or [""]:
                    self.pid += 1
                    p = etree.SubElement(sl, f"{HP}p", id=str(self.pid), paraPrIDRef=self.st.para["cellc" if is_h or ci in center else "cell"],
                                         styleIDRef="0", pageBreak="0", columnBreak="0", merged="0")
                    self._runs(p, line, "cellb" if is_h else "cell", "cellb")
                etree.SubElement(tc, f"{HP}cellAddr", colAddr=str(ci), rowAddr=str(ri))
                etree.SubElement(tc, f"{HP}cellSpan", colSpan="1", rowSpan="1")
                etree.SubElement(tc, f"{HP}cellSz", width=str(cw[ci]), height=str(rh))
                etree.SubElement(tc, f"{HP}cellMargin", left="510", right="510", top="141", bottom="141")
        p = self._p("cell")
        r = etree.SubElement(p, f"{HP}run", charPrIDRef=self.st.char["cell"])
        r.append(tbl)
        etree.SubElement(r, f"{HP}t")
        self.sec.append(p)

    def picture(self, png_path, caption=""):
        from PIL import Image  # 그림 크기 확인용(표준 이미지 라이브러리)
        if self.pic_t is None:
            self.para(f"[도식: {caption or Path(png_path).name}]", "small", "center")
            return
        with Image.open(png_path) as im:
            pw, ph = im.size
        iid = f"psimg{len(self.images) + 1}"
        self.images.append((iid, png_path))
        ow, oh = pw * 75 // 2, ph * 75 // 2  # 2배 해상도 캡처 → 실제 크기는 절반(1px=75 HWPUNIT)
        cw = min(self.W, ow)
        ch = int(oh * cw / ow)
        pic = copy.deepcopy(self.pic_t)
        pic.set("id", str(random.randint(10 ** 9, 2 * 10 ** 9)))
        pic.set("instid", str(random.randint(10 ** 9, 2 * 10 ** 9)))
        for e in pic.iter():
            n = L(e)
            if n == "offset":
                e.set("x", "0"); e.set("y", "0")
            elif n == "orgSz" or n == "imgDim":
                e.set("width" if n == "orgSz" else "dimwidth", str(ow)); e.set("height" if n == "orgSz" else "dimheight", str(oh))
            elif n in ("curSz", "sz"):
                e.set("width", str(cw)); e.set("height", str(ch))
            elif n == "rotationInfo":
                e.set("centerX", str(cw // 2)); e.set("centerY", str(ch // 2))
            elif n == "transMatrix":
                e.set("e3", "0"); e.set("e6", "0")
            elif n == "scaMatrix":
                e.set("e1", f"{cw / ow:.6f}"); e.set("e5", f"{ch / oh:.6f}"); e.set("e3", "0"); e.set("e6", "0")
            elif n in ("pt1", "pt2"):
                e.set("x", str(ow))
            if n in ("pt2", "pt3"):
                e.set("y", str(oh))
            elif n == "imgClip":
                e.set("left", "0"); e.set("top", "0"); e.set("right", str(ow)); e.set("bottom", str(oh))
            elif n == "img":
                e.set("binaryItemIDRef", iid)
            elif n == "shapeComment":
                e.text = f"도식: {caption}"[:80]
        p = self._p("center")
        r = etree.SubElement(p, f"{HP}run", charPrIDRef=self.st.char["cell"])
        r.append(pic)
        etree.SubElement(r, f"{HP}t")
        self.sec.append(p)


def _render_pngs(htmls, theme_id, out_dir):
    """도식 HTML 조각을 2배 해상도 PNG 로(Playwright)."""
    from proposal_studio import render
    t = render.theme(theme_id)
    from proposal_studio.build_artifact import doc_css
    css = doc_css()
    vars_ = ";".join(f"--{k}:{v}" for k, v in t["vars"].items())
    job = {"css": css, "vars": vars_, "items": htmls, "out": str(out_dir)}
    jf = Path(out_dir) / "job.json"
    jf.write_text(json.dumps(job, ensure_ascii=False), encoding="utf-8")
    r = subprocess.run(["node", str(HERE / "diagram_png.cjs"), str(jf)], capture_output=True, text=True, timeout=300)
    if r.returncode != 0:
        raise SystemExit("도식 그림 실패: " + r.stderr[-400:])
    return json.loads(r.stdout.strip().splitlines()[-1])


def build_body(doc, rfp_hwpx, out, theme_id="vivasam"):
    from proposal_studio import render
    doc = copy.deepcopy(doc)
    for ch in doc.get("chapters", []):  # 띠 문장은 그림 대신 글로(한글에서 고칠 수 있게)
        for s in ch["sections"]:
            for pg in s.get("pages", []):
                for bl in pg.get("blocks", []):
                    if isinstance(bl, dict) and bl.get("type") == "band":
                        bl["type"] = "summary"
    doc = render.prerender_diagrams(doc)
    t = render.theme(theme_id)
    work = Path(tempfile.mkdtemp(prefix="hwpx_"))
    try:
        _unzip(rfp_hwpx, work)
        ht = etree.parse(str(work / "Contents" / "header.xml"))
        st = Styles(ht, t["vars"])
        stree = etree.parse(str(work / "Contents" / "section0.xml"))
        sec = stree.getroot()
        tops = [c for c in sec if L(c) == "p"]
        first = tops[0]
        tbl_t = next((e for e in sec.iter() if L(e) == "tbl"), None)
        tbl_t = copy.deepcopy(tbl_t) if tbl_t is not None else None
        pics = [e for p_ in (work / "Contents").glob("section*.xml") for e in etree.parse(str(p_)).getroot().iter() if L(e) == "pic"]
        pic_t = copy.deepcopy(pics[0]) if pics else None
        # 쪽 설정(secPr)이 든 첫 문단은 남기고 글자만 비움
        keep = copy.deepcopy(first)
        for r_ in list(keep):
            if L(r_) == "run" and not any(L(x) in ("secPr", "ctrl") for x in r_):
                keep.remove(r_)
            elif L(r_) == "run":
                for x in list(r_):
                    if L(x) not in ("secPr", "ctrl"):
                        r_.remove(x)
            elif L(r_) == "linesegarray":
                keep.remove(r_)
        for c in list(sec):
            sec.remove(c)
        sec.append(keep)
        pp = next(e for e in keep.iter() if L(e) == "pagePr")
        mg = pp.find(f"{HP}margin")
        content_w = int(pp.get("width")) - int(mg.get("left")) - int(mg.get("right")) - 600
        if tbl_t is None:
            raise SystemExit("골격 RFP 에 표가 없어 표 서식을 가져올 수 없습니다.")
        b = Builder(sec, st, tbl_t, pic_t, content_w)
        m = doc.get("meta", {})
        # 표지
        for _ in range(6):
            b.blank()
        b.para(m.get("client", ""), "h3", "center")
        b.para(str(m.get("title", "")).replace("\n", " "), "title", "center")
        if m.get("subtitle"):
            b.para(m["subtitle"], "h2", "center")
        for _ in range(8):
            b.blank()
        b.para(m.get("date", ""), "h3", "center")
        b.para(m.get("bidder", ""), "h1", "center")
        # 목차
        b.para("목  차", "h1", "head", page_break=True)
        for ci, ch in enumerate(doc.get("chapters", [])):
            b.para(f"{ch.get('no') or ROMAN[ci]}. {ch['title']}", "h2", "head2")
            for si, s in enumerate(ch["sections"]):
                b.para(f"    {si + 1}. {s['title']}", "body", "cell")
        if doc.get("crossref"):
            b.para("제안사항 조견표", "h1", "head", page_break=True)
            b.table([[f"{x['item']} ({x.get('points', '-')}점)", x.get("answer", ""), ", ".join(x.get("sections", []))] for x in doc["crossref"]],
                    head=["평가항목(배점)", "본 제안 요지", "해당 절"], widths=["26%", "58%", "16%"], center=(2,))
        # 본문 → 도식 PNG 준비
        svgs = []
        for ch in doc.get("chapters", []):
            for s in ch["sections"]:
                for pg in s.get("pages", []):
                    pg["blocks"] = _flatten(pg.get("blocks"))
                    for bl in pg["blocks"]:
                        if isinstance(bl, dict) and bl.get("type") == "svg":
                            svgs.append(bl["html"])
        imgdir = Path(tempfile.mkdtemp(prefix="hwpxdg_"))
        pngs = _render_pngs(svgs, theme_id, imgdir) if svgs else []
        k = 0
        for ci, ch in enumerate(doc.get("chapters", [])):
            no = ch.get("no") or ROMAN[ci]
            b.para(f"{no}. {ch['title']}", "h1", "head", page_break=True)
            for si, s in enumerate(ch["sections"]):
                b.para(f"{si + 1}. {s['title']}", "h2", "head2")
                for pi, pg in enumerate(s.get("pages", [])):
                    if pg.get("heading"):
                        b.para(f"■ {_plain(pg['heading'])}", "h3", "head2", page_break=pi > 0)
                    if pg.get("eval"):
                        b.para(f"평가항목: {pg['eval']}", "small", "cell")
                    for bl in pg.get("blocks", []):
                        if isinstance(bl, dict) and bl.get("type") == "svg":
                            if k < len(pngs) and pngs[k]:
                                b.picture(pngs[k], pg.get("heading", ""))
                            k += 1
                        else:
                            _block(b, bl)
        _write(ht, work / "Contents" / "header.xml")
        _write(stree, work / "Contents" / "section0.xml")
        _finish_package(work, keep_sections=["section0"], images=b.images, title=str(m.get("title", "")).replace("\n", " "))
        _zip(work, out)
        shutil.rmtree(imgdir, ignore_errors=True)
        return {"out": str(out), "paragraphs": b.pid - 1000, "images": len(b.images)}
    finally:
        shutil.rmtree(work, ignore_errors=True)


def _html_text(h):
    """HTML 글 상자 → 줄바꿈·굵게를 살린 글(한글에서 고칠 수 있게)."""
    h = re.sub(r"<br\s*/?>|</div>|</p>", "\n", str(h))
    h = re.sub(r"<(?:b|strong)\b[^>]*>\s*(.*?)\s*</(?:b|strong)>", r"**\1** ", h, flags=re.S)
    h = html_lib.unescape(re.sub(r"<[^>]+>", "", h)).replace("\xa0", " ")
    return re.sub(r"\n{2,}", "\n", re.sub(r"[ \t]+", " ", h)).strip()


_GRAPHIC = re.compile(r"<svg|<img|<table|display:\s*(?:grid|flex)")


def _flatten(blocks):
    """html·columns·band 를 한글로 옮길 수 있는 블록으로 푼다. 도식은 그림(svg), 글 상자는 표(textbox)."""
    out = []
    for bl in blocks or []:
        t = bl.get("type") if isinstance(bl, dict) else None
        if t == "columns":
            for col in bl.get("cols") or []:
                out += _flatten(col)
        elif t == "html":
            h = str(bl.get("html", ""))
            m = re.search(r'<div class="btitle">(.*?)</div>', h, re.S)
            if m:
                out.append({"type": "boxtitle", "text": _html_text(m.group(1))})
                h = h.replace(m.group(0), "", 1)
            out.append({"type": "svg", "html": h} if _GRAPHIC.search(h) else {"type": "textbox", "text": _html_text(h)})
        else:
            out.append(bl)
    return out


def _block(b, bl):
    if not isinstance(bl, dict):
        return
    t, items = bl.get("type"), bl.get("items") or []
    if t == "boxtitle":
        b.para(f"< {bl.get('text', '')} >", "bold", "center")
    elif t == "textbox":
        b.table([[bl.get("text", "")]])
    elif t == "subhead":
        b.para(f"■ {_plain(bl.get('text', ''))}", "h3", "head2")
    elif t in ("lead", "headbar", "pill"):
        b.para(("○ " if t == "lead" else "□ ") + str(bl.get("text", "")), "bold", "body")
    elif t == "bullets":
        if bl.get("title"):
            b.para(f"□ {bl['title']}", "bold", "body")
        for it in items:
            if isinstance(it, dict):
                b.para(f"  ○ {it.get('text', '')}", "body", "indent")
                if it.get("sub"):
                    b.para(f"    - {it['sub']}", "body", "indent")
            else:
                b.para(f"  ○ {it}", "body", "indent")
    elif t == "table":
        if bl.get("title"):
            b.para(f"< {_plain(bl['title'])} >", "bold", "center")
        if bl.get("unit"):
            b.para(f"({bl['unit']})", "small", "cell")
        b.table(bl.get("rows") or [], bl.get("head") if isinstance(bl.get("head"), list) else None, bl.get("widths"), tuple(bl.get("center") or ()))
        if bl.get("note"):
            b.para(f"※ {bl['note']}", "small", "cell")
    elif t in ("kv", "matrix"):
        b.table(bl.get("rows") or [], bl.get("head") if t == "matrix" else None)
    elif t == "kpis":
        b.table([[f"{k.get('value', '')}{k.get('unit', '')}" for k in items]], [_plain(k.get("label", "")) for k in items], center=tuple(range(len(items))))
    elif t in ("cards", "stats"):
        b.table([[_plain(c.get("title", "")), _plain(c.get("body", ""))] for c in items], ["구분", "내용"], ["28%", "72%"])
    elif t == "process":
        b.table([[f"{i + 1}단계", _plain(s.get("title", "")), _plain(s.get("body", ""))] for i, s in enumerate(bl.get("steps") or [])], ["단계", "내용", "세부"], ["12%", "28%", "60%"], (0,))
    elif t == "gantt":
        cols = bl.get("cols") or []
        b.table([[_plain(r.get("label", ""))] + ["●" if (i + 1) in (r.get("on") or []) else "" for i in range(len(cols))] for r in bl.get("rows") or []],
                [bl.get("label") or "추진 내용"] + cols, None, tuple(range(1, len(cols) + 1)))
    elif t == "lesson":
        b.table(bl.get("meta") or [])
        for s in bl.get("sessions") or []:
            b.para(f"□ {s.get('title', '')}", "bold", "body")
            if s.get("goal"):
                b.para(f"  ○ 목표: {s['goal']}", "body", "indent")
            b.table(s.get("rows") or [], ["단계", "시간", "주요 활동 및 내용", "핵심 키워드"], ["11%", "9%", "50%", "30%"], (0, 1))
    elif t == "org":
        b.para(f"□ {bl.get('root', '')} {bl.get('root_sub', '')}", "bold", "body")
        b.table([[_plain(x.get("title", "")), _plain(x.get("body", ""))] for x in bl.get("teams") or []], ["조직", "역할"], ["28%", "72%"])
    elif t == "callout":
        b.table([[f"{bl.get('title', '')}  {_plain(bl.get('text', ''))}".strip()]])
    elif t == "note":
        for x in (items or [bl.get("text", "")]):
            b.para(f"※ {x}", "small", "cell")
    elif t == "summary":
        b.para(f"▶ {bl.get('text', '')}", "bold", "body")
    elif t == "columns":
        for col in bl.get("cols") or []:
            for x in col or []:
                _block(b, x)
    elif t == "images":
        b.para("  ".join(f"[사진: {_plain(i.get('caption') or i.get('placeholder') or '')}]" for i in items), "small", "center")


def _finish_package(work, keep_sections, images, title=""):
    hpf = work / "Contents" / "content.hpf"
    tree = etree.parse(str(hpf))
    root = tree.getroot()
    man = root.find("opf:manifest", NS)
    spine = root.find("opf:spine", NS)
    for it in list(man):
        i = it.get("id", "")
        if re.fullmatch(r"section\d+", i) and i not in keep_sections:
            href = it.get("href")
            man.remove(it)
            (work / href).unlink(missing_ok=True)
            for ref in list(spine):
                if ref.get("idref") == i:
                    spine.remove(ref)
    for iid, path in images:
        dst = work / "BinData" / f"{iid}.png"
        dst.parent.mkdir(exist_ok=True)
        shutil.copy(path, dst)
        etree.SubElement(man, "{%s}item" % NS["opf"], id=iid, href=f"BinData/{iid}.png", **{"media-type": "image/png", "isEmbeded": "1"})
    # 쓰지 않는 원본 그림은 빼서 용량을 줄인다(본문에서 참조하지 않는 bmp 등)
    used = set()
    for sx in (work / "Contents").glob("section*.xml"):
        used |= {e.get("binaryItemIDRef") for e in etree.parse(str(sx)).getroot().iter() if L(e) == "img"}
    hdr = (work / "Contents" / "header.xml").read_text(encoding="utf-8")
    for it in list(man):
        if (it.get("href") or "").startswith("BinData/") and it.get("id") not in used and it.get("id") not in hdr:
            (work / it.get("href")).unlink(missing_ok=True)
            man.remove(it)
    for m in root.iter():
        if L(m) == "title" and title:
            m.text = title
        if L(m) == "meta" and m.get("name") in ("creator", "lastsaveby"):
            m.text = "제안서 스튜디오"
    _write(tree, hpf)
    ht = etree.parse(str(work / "Contents" / "header.xml"))
    ht.getroot().set("secCnt", str(len(keep_sections)))
    _write(ht, work / "Contents" / "header.xml")
    pi = work / "Preview" / "PrvImage.png"
    if pi.exists():
        if images:
            shutil.copy(images[0][1], pi)
        else:
            pi.unlink()
    pv = work / "Preview" / "PrvText.txt"
    if pv.exists():
        pv.write_text(title[:200], encoding="utf-8")


# ───────── 별지 서식 채우기 ─────────
def _txt(e):
    return "".join(x.text or "" for x in e.iter() if L(x) == "t").strip()


def _norm(s):
    return re.sub(r"[\s　·:()（）]", "", str(s or ""))


def form_sections(work):
    """별지가 시작하는 위치부터의 문단만 남긴다. section0 은 첫 【별지】 앞 문단을 지우되 쪽 설정 문단은 남김."""
    keep = []
    for sx in sorted((work / "Contents").glob("section*.xml"), key=lambda p: int(re.findall(r"\d+", p.name)[0])):
        tree = etree.parse(str(sx))
        sec = tree.getroot()
        tops = [c for c in sec if L(c) == "p"]
        idx = next((i for i, p in enumerate(tops) if re.search(r"별지\s*제?\s*\d+\s*호", _txt(p))), None)
        if idx is None:
            continue
        if idx > 0:
            first = tops[0]
            holder = copy.deepcopy(first)
            for r_ in list(holder):
                if L(r_) == "run":
                    for x in list(r_):
                        if L(x) not in ("secPr", "ctrl"):
                            r_.remove(x)
                elif L(r_) == "linesegarray":
                    holder.remove(r_)
            for p in tops[:idx]:
                sec.remove(p)
            sec.insert(0, holder)
        _write(tree, sx)
        keep.append(sx.stem)
    return keep


def labels(rfp_hwpx):
    work = Path(tempfile.mkdtemp(prefix="hwpx_"))
    try:
        _unzip(rfp_hwpx, work)
        form_sections(work)
        out, form = [], ""
        for sx in sorted((work / "Contents").glob("section*.xml")):
            for p in etree.parse(str(sx)).getroot():
                tx = _txt(p)
                m = re.search(r"별지\s*제?\s*(\d+)\s*호", tx)
                if m:
                    form = f"별지 제{m.group(1)}호"
                for tc in p.iter():
                    if L(tc) == "tc":
                        lab = _txt(tc)
                        nxt = tc.getnext()
                        if lab and len(lab) <= 20 and nxt is not None and L(nxt) == "tc" and not _txt(nxt):
                            out.append({"form": form, "label": lab})
        return out
    finally:
        shutil.rmtree(work, ignore_errors=True)


def fill_forms(rfp_hwpx, values, out):
    """values {"이름 칸 글자": "값"} — 이름 칸 바로 오른쪽 빈칸(같은 행)에 넣는다. 서식 구조는 바꾸지 않는다."""
    work = Path(tempfile.mkdtemp(prefix="hwpx_"))
    vals = {_norm(k): str(v) for k, v in values.items() if v not in (None, "")}
    filled = []
    try:
        _unzip(rfp_hwpx, work)
        keep = form_sections(work)
        for sx in [work / "Contents" / f"{s}.xml" for s in keep]:
            tree = etree.parse(str(sx))
            for tc in tree.getroot().iter():
                if L(tc) != "tc":
                    continue
                raw = _txt(tc)
                key = _norm(raw)
                key2 = _norm(re.sub(r"^\d+\.\s*", "", raw))
                key = key if key in vals else key2
                nxt = tc.getnext()
                if key in vals and nxt is not None and L(nxt) == "tc" and not _txt(nxt):
                    p = next((x for x in nxt.iter() if L(x) == "p"), None)
                    if p is None:
                        continue
                    run = next((x for x in p if L(x) == "run"), None)
                    if run is None:
                        run = etree.SubElement(p, f"{HP}run", charPrIDRef="0")
                    tnode = next((x for x in run if L(x) == "t"), None)
                    if tnode is None:
                        tnode = etree.SubElement(run, f"{HP}t")
                    tnode.text = vals[key]
                    for c in list(p):
                        if L(c) == "linesegarray":
                            p.remove(c)
                    filled.append(_txt(tc))
            _write(tree, sx)
        _finish_package(work, keep_sections=keep, images=[], title="제안서 별지 서식")
        _zip(work, out)
        return {"out": str(out), "sections": keep, "filled": filled}
    finally:
        shutil.rmtree(work, ignore_errors=True)


def values_from_lib(lib, spec=None):
    """제안사 자료(library) → 별지 서식 값. 연락처·날인·인력 실명은 넣지 않는다(사람이 채움)."""
    v = {}
    for k in ("기관명", "회사명", "업체명", "상호", "상호또는법인명칭", "제안사"):
        v[k] = lib.get("name")
    for k in ("대표자", "대표자성명", "성명대표자"):
        v[k] = lib.get("ceo")
    v.update({"주소": lib.get("address"), "소재지": lib.get("address"), "사업분야": lib.get("biz"), "설립일": lib.get("founded"),
              "개업연월일": lib.get("founded"), "신용등급": lib.get("credit_grade"), "신용평가등급": lib.get("credit_grade")})
    rows = lib.get("finance_rows") or []
    for r in rows if isinstance(rows, list) else []:
        if isinstance(r, list) and len(r) >= 2:
            v[re.sub(r"^\d+\.\s*", "", str(r[0]))] = r[-1]
            v[str(r[0])] = r[-1]
    if spec:
        v["사업명"] = (spec.get("rfp") or {}).get("title")
    return {k: x for k, x in v.items() if x and "[확인]" not in str(x)}


def main(a):
    if not a:
        sys.exit(__doc__)
    if a[0] == "body":
        opt = dict(zip(a[4::2], a[5::2]))
        doc = json.loads(Path(a[1]).read_text(encoding="utf-8"))
        print(json.dumps(build_body(doc, a[2], a[3], opt.get("--theme", doc.get("meta", {}).get("theme", "vivasam"))), ensure_ascii=False))
    elif a[0] == "forms":
        src = json.loads(Path(a[2]).read_text(encoding="utf-8"))
        vals = values_from_lib(src) if "name" in src and "ceo" in src else src  # 제안사 자료를 그대로 줘도 됨
        print(json.dumps(fill_forms(a[1], vals, a[3]), ensure_ascii=False))
    elif a[0] == "labels":
        print(json.dumps(labels(a[1]), ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(sys.argv[1:])
