#!/usr/bin/env python3
"""품질 기준선: 잘 만든 제안서(PDF)를 재서 '쪽이 얼마나 차 있나·글자·수치'를 숫자로만 남긴다. 내용은 저장하지 않는다.

  python -m proposal_studio.quality_bar 원본.pdf            # 재기만
  python -m proposal_studio.quality_bar 원본.pdf --update   # quality_bar.json 갱신(기준은 내려가지 않음)
  python -m proposal_studio.quality_bar 새본.pdf --check    # 기준에 못 미치면 1 로 끝남
"""
import argparse
import json
import re
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path

BAR = Path(__file__).parent / "quality_bar.json"


def fill_of(img):
    """머리(위 14%)와 바닥글(아래 8%)을 뺀 본문 구간에서 마지막 잉크 줄이 어디까지 내려왔나(0~1)."""
    from PIL import Image
    im = Image.open(img).convert("L")
    w, h = im.size
    top, bot = int(h * .14), int(h * .92)
    px = im.crop((int(w * .05), top, int(w * .95), bot))
    mask = px.point(lambda v: 255 if v < 235 else 0)
    box = mask.getbbox()
    return round(box[3] / (bot - top), 3) if box else 0.0


def measure(pdf, skip=4):
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(["pdftoppm", "-r", "40", "-png", str(pdf), f"{d}/p"], check=True)
        imgs = sorted(Path(d).glob("p-*.png"))[skip:]
        fills = [fill_of(p) for p in imgs]
    txt = subprocess.run(["pdftotext", "-layout", str(pdf), "-"], check=True, capture_output=True, text=True).stdout.split("\f")[skip:skip + len(fills)]
    chars = [len(re.sub(r"\s", "", t)) for t in txt]
    nums = [len(re.findall(r"\d[\d,.]*", t)) for t in txt]
    body = [i for i, c in enumerate(chars) if c >= 150]  # 간지·표지 제외
    q = lambda v, p: sorted(v)[int((len(v) - 1) * p)]
    return {"pages": len(body), "fill": q([fills[i] for i in body], .25), "chars": q([chars[i] for i in body], .25),
            "chars_mid": int(statistics.median(chars[i] for i in body)), "nums": q([nums[i] for i in body], .25)}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("pdf")
    ap.add_argument("--update", action="store_true")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args(argv)
    m = measure(a.pdf)
    old = json.loads(BAR.read_text(encoding="utf-8")) if BAR.exists() else {}
    print("잰 값:", json.dumps(m, ensure_ascii=False))
    print("기준 :", json.dumps(old, ensure_ascii=False))
    if a.update:
        new = {k: max(old.get(k, 0), m[k]) for k in ("fill", "chars", "chars_mid", "nums")}
        new["fill"] = min(new["fill"], .92)  # 화면에서 재는 값은 1에 닿기 어렵다
        BAR.write_text(json.dumps(new, ensure_ascii=False) + "\n", encoding="utf-8")
        print("갱신:", new)
    if a.check:
        low = [k for k in ("fill", "chars", "nums") if m[k] < old.get(k, 0)]
        print("미달:", low or "없음")
        return 1 if low else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
