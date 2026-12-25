#!/usr/bin/env python3
"""
제안서 표지·간지 일러스트 생성 — 무료 사용량 안에서만.
  1순위 Cloudflare Workers AI(@cf/black-forest-labs/flux-1-schnell, 하루 무료 10,000 뉴런 중 그림당 약 60)
       키: CLOUDFLARE_API_TOKEN · CLOUDFLARE_ACCOUNT_ID. 하루 CF_IMG_DAY_CAP(기본 40장 ≈ 2,400 뉴런, 무료의 1/4)
  상한에 닿거나 오류면 그 자리에서 멈춘다(Gemini 는 2026-12-25 사용자 결정으로 쓰지 않음).

  python -m proposal_studio.illustrate <scenes.txt> <out_dir> [--theme vivasam] [--max 5]

scenes.txt: 한 줄에 그림 하나. "파일이름 | 장면 설명" (예: cover | 학생들이 도서관에서 함께 책을 읽는 장면)

비용 안전장치: 실행당 MAX_PER_RUN(기본 5)장, 하루 CF_IMG_DAY_CAP 장. 사용량은 <out_dir>/../usage.json.
"""
import base64
import datetime as dt
import json
import os
import re
import sys
import time
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

MAX_PER_RUN = int(os.environ.get("IMG_MAX_PER_RUN", "5"))
CF_DAY_CAP = int(os.environ.get("CF_IMG_DAY_CAP", "40"))
CF_MODEL = "@cf/black-forest-labs/flux-1-schnell"
HERE = Path(__file__).parent


def _mask(s):
    return re.sub(r"key=[^&\s\"']+", "key=***", str(s))


def _http(url, body=None, timeout=180):
    req = Request(url, data=json.dumps(body).encode() if body is not None else None,
                  headers={"Content-Type": "application/json"})
    with urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def palette(tid):
    t = next((x for x in json.loads((HERE / "themes.json").read_text(encoding="utf-8"))["themes"] if x["id"] == tid), None)
    if not t:
        return ""
    v = t["vars"]
    return f"color palette limited to {v['primary']}, {v['secondary']}, {v['accent']}, {v['soft']} and white"


STYLE = ("flat vector editorial illustration for a Korean public-sector education proposal, calm and trustworthy, "
         "simple shapes, soft grain, no text, no letters, no logos, no watermark, generous empty space at the top for a title")


def load_usage(p):
    try:
        u = json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        u = {}
    m, d = dt.date.today().strftime("%Y-%m"), dt.date.today().isoformat()
    if u.get("month") != m:
        u = {"month": m, "count": 0}
    if u.get("day") != d:
        u["day"], u["cf_day"] = d, 0
    u.setdefault("cf_month", 0)
    return u


def to_english(scene):
    """한글 장면 설명 → 영어(그림 모델이 영어를 잘 알아듣는다). 공개 장면 문장만 보낸다. 실패하면 원문."""
    if not re.search(r"[가-힣]", scene):
        return scene
    try:
        import gemini_client as g
        r = g.cf_ai(f"Translate this image scene description into one natural English sentence. Output only the sentence.\n{scene}", as_text=True)
        return (r or "").strip().strip('"') or scene
    except Exception:  # noqa: BLE001
        return scene


def cf_image(prompt, tok, acc, steps=6):
    """Cloudflare flux-1-schnell → JPEG 바이트. 한도·결제·오류면 예외(키 값은 메시지에 넣지 않음)."""
    req = Request(f"https://api.cloudflare.com/client/v4/accounts/{acc}/ai/run/{CF_MODEL}",
                  data=json.dumps({"prompt": prompt[:2000], "steps": steps}).encode(),
                  headers={"Content-Type": "application/json", "Authorization": f"Bearer {tok}"})
    try:
        with urlopen(req, timeout=120) as r:
            res = json.loads(r.read().decode("utf-8"))
    except HTTPError as e:
        try:
            er = (json.loads(e.read().decode("utf-8", "replace")).get("errors") or [{}])[0]
            why = f"{er.get('code', '')} {str(er.get('message', ''))[:80]}"
        except Exception:  # noqa: BLE001
            why = ""
        raise RuntimeError(f"HTTP {e.code} {why}".strip())
    img = (res.get("result") or {}).get("image")
    if not img:
        raise RuntimeError("이미지 없는 응답")
    return base64.b64decode(img)


def main(a):
    if len(a) < 2:
        sys.exit(__doc__)
    tok, acc = os.environ.get("CLOUDFLARE_API_TOKEN"), os.environ.get("CLOUDFLARE_ACCOUNT_ID")
    print("Cloudflare:", "설정됨" if tok and acc else "미설정")
    if not (tok and acc):
        sys.exit(1)
    opt = {k: v for k, v in zip(a[2::2], a[3::2])}
    tid, mx = opt.get("--theme", "vivasam"), min(int(opt.get("--max", MAX_PER_RUN)), MAX_PER_RUN)
    out = Path(a[1]); out.mkdir(parents=True, exist_ok=True)
    up = out.parent / "usage.json"; u = load_usage(up)
    scenes = [l.split("|", 1) for l in Path(a[0]).read_text(encoding="utf-8").splitlines() if "|" in l and not l.startswith("#")]
    scenes = scenes[:mx]
    made, cf_ok = [], bool(tok and acc)
    for name, scene in scenes:
        name = re.sub(r"[^\w\-]", "_", name.strip())[:40] or "img"
        # 1순위: Cloudflare flux (하루 상한 안에서)
        if cf_ok and u["cf_day"] < CF_DAY_CAP:
            try:
                en = to_english(scene.strip())
                data = cf_image(f"{en}. {STYLE}. {palette(tid)}.", tok, acc)
                (out / f"{name}.jpg").write_bytes(data)
                made.append(f"{name}.jpg(CF)"); u["cf_day"] += 1; u["cf_month"] += 1
                up.write_text(json.dumps(u), encoding="utf-8")
                time.sleep(2)
                continue
            except Exception as e:  # noqa: BLE001
                print(f"[{name}] Cloudflare 실패 → {str(e)[:120]}")
                cf_ok = False
        elif cf_ok:
            print(f"Cloudflare 하루 상한({CF_DAY_CAP}장)에 닿음"); cf_ok = False
        print(f"[{name}] 오늘은 더 만들 수 없어 건너뜀")
    print(f"만든 그림 {len(made)}장: {', '.join(made) or '-'} · Cloudflare 오늘 {u['cf_day']}/{CF_DAY_CAP}")


if __name__ == "__main__":
    main(sys.argv[1:])
