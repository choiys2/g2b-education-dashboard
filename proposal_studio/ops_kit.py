#!/usr/bin/env python3
"""
집합 연수 운영 준비물 6종 — 인쇄용 PDF(실제 규격) + 미리보기 PNG + 편집용 PPTX.

  python -m proposal_studio.ops_kit <info.json> <out_dir> [--theme visang24] [--items kv,tag,tt,book,banner,xb] [--no-pptx]

info.json: {"title":"연수명(줄바꿈 가능)","subtitle":"부제","when":"2026. 7. 20.(월)~21.(화)","where":"장소","host":"주최·주관",
            "org":"운영기관 표기","spine":10,"schedule":[["09:30~10:00","등록","운영진"], ...]}
- 디자인은 웹 앱 미리보기와 같은 ops_kit.js 를 쓴다(테마 색 자동).
- PPTX 는 한 장에 한 품목. 현수막·X배너는 PowerPoint 쪽 크기 한도(56인치) 때문에 1/2 축소본(인쇄 때 200%).
- 인쇄소 최종 보정(CMYK 변환·재단선·별색)은 사람이 확인한다.
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).parent


def _logos(theme):
    if theme.get("logos") != "visang":
        return []
    import base64
    out = []
    for f in ("logo_visang.png", "logo_vivasam.jpg"):
        p = HERE / "assets" / f
        if p.exists():
            out.append(f"data:image/{'png' if f.endswith('png') else 'jpeg'};base64," + base64.b64encode(p.read_bytes()).decode())
    return out


def build(info, out_dir, theme_id="visang24", items=None, pptx=True):
    from proposal_studio import render
    t = render.theme(theme_id)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    job = {"info": info, "vars": t["vars"], "logos": _logos(t), "out": str(out), "items": items or ["kv", "tag", "tt", "book", "banner", "xb"]}
    jf = Path(tempfile.mkdtemp(prefix="kit_")) / "job.json"
    jf.write_text(json.dumps(job, ensure_ascii=False), encoding="utf-8")
    r = subprocess.run(["node", str(HERE / "ops_kit_cli.cjs"), str(jf)], capture_output=True, text=True, timeout=600)
    if r.returncode != 0:
        raise SystemExit("준비물 PDF 실패: " + r.stderr[-500:])
    res = json.loads(r.stdout.strip().splitlines()[-1])
    if pptx:
        res.append({"id": "pptx", "pptx": str(make_pptx(info, t, out / "운영준비물_편집본.pptx", job["items"]))})
    return res


def _hex(c):
    from pptx.dml.color import RGBColor
    c = c.lstrip("#")
    return RGBColor(int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16))


def make_pptx(info, theme, path, items):
    """편집용 PPTX: 배경·장식 원·글상자·로고를 개별 도형으로 넣어 PowerPoint 에서 바로 고칠 수 있게."""
    from pptx import Presentation
    from pptx.util import Mm, Pt
    from pptx.enum.shapes import MSO_SHAPE
    v = theme["vars"]
    prs = Presentation()
    title = str(info.get("title", "연수명"))
    specs = {"kv": ("키비주얼", 338.7, 190.5, 1), "tag": ("명찰", 90, 125, 1), "tt": ("시간표", 210, 297, 1),
             "book": ("교재 표지(앞)", 210, 297, 1), "banner": ("현수막 1/2 축소", 1800, 600, .5), "xb": ("X배너 1/2 축소", 800, 1600, .5)}
    logos = [HERE / "assets" / f for f in ("logo_visang.png", "logo_vivasam.jpg")] if theme.get("logos") == "visang" else []
    first = True
    for it in items:
        name, w, h, k = specs[it]
        W, H = w * k, h * k
        if first:
            prs.slide_width, prs.slide_height = Mm(W), Mm(H)
            first = False
        # python-pptx 는 문서당 쪽 크기가 하나 → 품목별 비율이 달라 쪽 크기 안에서 비율 맞춰 배치
        sw, sh = prs.slide_width, prs.slide_height
        s = min(sw / Mm(W), sh / Mm(H))
        ox, oy = (sw - Mm(W) * s) / 2, (sh - Mm(H) * s) / 2
        X = lambda mm: int(ox + Mm(mm * k) * s)  # noqa: E731
        Y = lambda mm: int(oy + Mm(mm * k) * s)  # noqa: E731
        D = lambda mm: int(Mm(mm * k) * s)  # noqa: E731
        sl = prs.slides.add_slide(prs.slide_layouts[6])
        bg = sl.shapes.add_shape(MSO_SHAPE.RECTANGLE, X(0), Y(0), D(w), D(h))
        bg.fill.solid()
        bg.fill.fore_color.rgb = _hex(v["primary-dark"] if it != "tt" else "#FFFFFF")
        bg.line.fill.background()
        for i in range(4):
            r = (0.12 + 0.06 * i) * min(w, h)
            c = sl.shapes.add_shape(MSO_SHAPE.OVAL, X(w * (0.62 + 0.09 * i) - r), Y(h * (0.15 + 0.17 * i) - r), D(2 * r), D(2 * r))
            c.fill.solid()
            c.fill.fore_color.rgb = _hex([v["secondary"], v["accent"], v["primary"]][i % 3])
            c.fill.transparency = 0.7 if hasattr(c.fill, "transparency") else None
            c.line.fill.background()

        def text(txt, x, y, ww, size, bold=True, color="#FFFFFF"):
            tb = sl.shapes.add_textbox(X(x), Y(y), D(ww), D(size * 1.6))
            tf = tb.text_frame
            tf.word_wrap = True
            p = tf.paragraphs[0]
            p.text = txt
            p.font.size = Pt(max(6, size * k * s * 2.83))
            p.font.bold = bold
            p.font.color.rgb = _hex(color)
            return tb
        ink = "#FFFFFF" if it != "tt" else v["primary-dark"]
        mx = 0.08 * w
        text(info.get("host", ""), mx, 0.12 * h, w * 0.7, 0.05 * min(w, h), False, ink)
        text(title.replace("\n", " "), mx, 0.24 * h, w * 0.75, 0.1 * min(w, h), True, ink)
        if info.get("subtitle"):
            text(info["subtitle"], mx, 0.48 * h, w * 0.7, 0.05 * min(w, h), True, v["accent"] if it != "tt" else v["primary"])
        text("  |  ".join(x for x in (info.get("when"), info.get("where")) if x), mx, 0.6 * h, w * 0.8, 0.045 * min(w, h), False, ink)
        if it == "tag":
            text("성명", mx, 0.72 * h, w * 0.84, 0.08 * min(w, h), True, "#FFFFFF")
        if it == "tt":
            rows = info.get("schedule") or []
            for i, rr in enumerate(rows[:12]):
                text("   ".join(rr), mx, 0.68 * h + i * 0.025 * h, w * 0.84, 0.018 * h, False, "#222222")
        for i, lp in enumerate([p for p in logos if p.exists()]):
            sl.shapes.add_picture(str(lp), X(mx + i * 0.22 * w), Y(h * 0.86), height=D(0.06 * h))
        sl.notes_slide.notes_text_frame.text = f"{name} — 실제 규격 {w}×{h}mm" + (" (이 쪽은 1/2 축소, 인쇄 때 200%)" if k != 1 else "")
    prs.save(str(path))
    return path


def main(a):
    if len(a) < 2:
        sys.exit(__doc__)
    opt = dict(zip(a[2::2], a[3::2]))
    info = json.loads(Path(a[0]).read_text(encoding="utf-8"))
    items = opt.get("--items", "kv,tag,tt,book,banner,xb").split(",")
    res = build(info, a[1], opt.get("--theme", "visang24"), items, pptx="--no-pptx" not in a)
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(sys.argv[1:])
