#!/usr/bin/env python3
"""
제안서 사진 찾기 — 상업 이용·수정이 허용된 공개 라이선스 사진만 찾아 출처를 붙여 묶는다.

  python -m proposal_studio.photo_search <queries.txt> <out.json> [--per 3] [--max 12]

queries.txt: 한 줄에 검색어 하나(한글이면 영어로 바꿔 검색).
out.json (스튜디오 '사진 묶음 가져오기'로 읽음):
  {"kind":"studio-photos","v":1,"made","photos":[{"q","title","creator","license","license_url","source","w","h","data":"data:image/jpeg;base64,…"}]}

원칙
- 출처: Openverse(공개 라이선스 이미지 색인) → 위키미디어 공용(예비). 키 없음, 비용 없음.
- 허용 라이선스: CC0·공개 도메인·CC BY·CC BY-SA 만. NC(비영리)·ND(변경 금지)·저작권 불명은 버린다.
- 사진마다 작가·라이선스·원본 주소를 남긴다 → 스튜디오가 캡션에 '사진: 작가 / 라이선스' 를 자동으로 붙인다.
- 이 사진들은 '참고·분위기 사진'이다. 운영 실적·증빙 사진 칸에는 쓰지 않는다(자사 실제 사진만).
- 실행당 최대 --max 장, 긴 변 1000px JPEG 로 줄여 묶는다.
"""
import base64
import io
import json
import re
import sys
import time
from datetime import datetime
from pathlib import Path
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
UA = {"User-Agent": "proposal-photo-search/1.0 (education proposal tool)"}
OK_LIC = re.compile(r"^(cc0|pdm|by|by-sa|public domain|cc by(-sa)?( \d\.\d)?|cc-by(-sa)?(-\d\.\d)?)$", re.I)


def get(url, timeout=40, raw=False):
    with urlopen(Request(url, headers=UA), timeout=timeout) as r:
        b = r.read()
    return b if raw else json.loads(b.decode("utf-8"))


def english(q):
    if not re.search(r"[가-힣]", q):
        return q
    try:
        import gemini_client as g
        r = g.generate_json(f"Translate this photo search phrase into 2-5 English keywords. Output only the keywords.\n{q}", as_text=True, temperature=0.2, public=True)
        return (r or "").strip().strip('"').splitlines()[0][:80] or q
    except Exception:  # noqa: BLE001
        return q


def openverse(q, n):
    url = "https://api.openverse.org/v1/images/?" + urlencode({"q": q, "license_type": "commercial,modification", "page_size": min(20, n * 4), "mature": "false"})
    out = []
    for r in (get(url).get("results") or []):
        lic = (r.get("license") or "").lower()
        if lic not in ("cc0", "pdm", "by", "by-sa"):
            continue
        out.append({"title": r.get("title") or "", "creator": r.get("creator") or "작가 미상", "license": ("CC " + lic.upper() + " " + (r.get("license_version") or "")).strip() if lic not in ("cc0", "pdm") else lic.upper(),
                    "license_url": r.get("license_url") or "", "source": r.get("foreign_landing_url") or "", "img": r.get("url") or "", "w": r.get("width"), "h": r.get("height")})
    return out


def commons(q, n):
    url = ("https://commons.wikimedia.org/w/api.php?action=query&format=json&generator=search&gsrnamespace=6&gsrlimit=" + str(min(20, n * 4)) +
           "&gsrsearch=" + quote(q + " filetype:bitmap") + "&prop=imageinfo&iiprop=url|extmetadata&iiurlwidth=1200")
    out = []
    for p in ((get(url).get("query") or {}).get("pages") or {}).values():
        ii = (p.get("imageinfo") or [{}])[0]
        md = ii.get("extmetadata") or {}
        lic = (md.get("LicenseShortName") or {}).get("value", "")
        if not OK_LIC.match(lic.strip()) or re.search(r"nc|nd", lic, re.I):
            continue
        artist = re.sub(r"<[^>]+>", "", (md.get("Artist") or {}).get("value", "")).strip() or "작가 미상"
        out.append({"title": p.get("title", "").replace("File:", ""), "creator": artist[:80], "license": lic, "license_url": (md.get("LicenseUrl") or {}).get("value", ""),
                    "source": ii.get("descriptionurl") or "", "img": ii.get("thumburl") or ii.get("url") or "", "w": ii.get("thumbwidth"), "h": ii.get("thumbheight")})
    return out


def shrink(b):
    from PIL import Image
    im = Image.open(io.BytesIO(b)).convert("RGB")
    im.thumbnail((1000, 1000))
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=72, optimize=True)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode(), im.size


def main(a):
    if len(a) < 2:
        sys.exit(__doc__)
    opt = dict(zip(a[2::2], a[3::2]))
    per, mx = int(opt.get("--per", "3")), min(int(opt.get("--max", "12")), 20)
    qs = [l.strip() for l in Path(a[0]).read_text(encoding="utf-8").splitlines() if l.strip() and not l.startswith("#")][:8]
    photos, log = [], []
    for q in qs:
        en = english(q)
        cands = []
        for fn in (openverse, commons):
            try:
                cands += fn(en, per)
            except Exception as e:  # noqa: BLE001
                log.append(f"{fn.__name__} 실패: {type(e).__name__}")
            if len(cands) >= per * 2:
                break
        got = 0
        for c in cands:
            if got >= per or len(photos) >= mx or not c["img"].startswith("https://"):
                continue
            try:
                data, (w, h) = shrink(get(c["img"], raw=True, timeout=60))
            except Exception:  # noqa: BLE001
                continue
            if w < 500:
                continue
            photos.append({"q": q, "en": en, **{k: c[k] for k in ("title", "creator", "license", "license_url", "source")}, "w": w, "h": h, "data": data})
            got += 1
            time.sleep(0.5)
        log.append(f"'{q}'({en}) {got}장")
    Path(a[1]).parent.mkdir(parents=True, exist_ok=True)
    Path(a[1]).write_text(json.dumps({"kind": "studio-photos", "v": 1, "made": datetime.now().isoformat(timespec="minutes"), "photos": photos, "log": log}, ensure_ascii=False), encoding="utf-8")
    print(f"사진 {len(photos)}장 · " + " · ".join(log))


if __name__ == "__main__":
    main(sys.argv[1:])
