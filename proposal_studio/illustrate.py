#!/usr/bin/env python3
"""
제안서 표지·간지 일러스트 생성 — 무료 사용량 안에서만.
  1순위 Cloudflare Workers AI(@cf/black-forest-labs/flux-1-schnell, 하루 무료 10,000 뉴런 중 그림당 약 60)
       키: CLOUDFLARE_API_TOKEN · CLOUDFLARE_ACCOUNT_ID. 하루 CF_IMG_DAY_CAP(기본 40장 ≈ 2,400 뉴런, 무료의 1/4)
  2순위 Gemini 무료 등급(키: GEMINI_API_KEY) — 1순위가 없거나 한도·오류일 때만.

  python -m proposal_studio.illustrate <scenes.txt> <out_dir> [--theme vivasam] [--max 5]

scenes.txt: 한 줄에 그림 하나. "파일이름 | 장면 설명" (예: cover | 학생들이 도서관에서 함께 책을 읽는 장면)

비용 안전장치
- 이미지 생성이 되는 flash 계열 모델만 쓴다(Imagen 등 유료 전용 모델은 고르지 않는다).
- 실행당 MAX_PER_RUN(기본 5), 월 MONTH_CAP(기본 30) 장. 사용량은 <out_dir>/../usage.json.
- 429(한도 소진)·400/403(결제 필요)이 나오면 그 자리에서 멈춘다. 유료 모델로 넘어가지 않는다.
- 키가 속한 Google 프로젝트에 결제가 꺼져 있으면 과금 자체가 일어나지 않는다(사용자가 확인).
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

API = "https://generativelanguage.googleapis.com/v1beta"
MAX_PER_RUN = int(os.environ.get("IMG_MAX_PER_RUN", "5"))
MONTH_CAP = int(os.environ.get("IMG_MONTH_CAP", "30"))  # Gemini 월 상한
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


def pick_model(key):
    """generateContent 를 지원하는 flash 계열 이미지 모델 중 최신. imagen·pro 는 제외(유료 전용)."""
    ms = _http(f"{API}/models?key={key}&pageSize=200").get("models", [])
    c = [m["name"] for m in ms if "generateContent" in m.get("supportedGenerationMethods", [])
         and "image" in m["name"] and "flash" in m["name"] and not re.search(r"imagen|pro", m["name"])]
    ver = lambda n: float((re.search(r"gemini-(\d+(?:\.\d+)?)", n) or [0, 0])[1] or 0)
    return sorted(c, key=lambda n: (ver(n), "preview" not in n), reverse=True)[0] if c else None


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
    key = os.environ.get("GEMINI_API_KEY")
    tok, acc = os.environ.get("CLOUDFLARE_API_TOKEN"), os.environ.get("CLOUDFLARE_ACCOUNT_ID")
    print("Cloudflare:", "설정됨" if tok and acc else "미설정", "· GEMINI_API_KEY:", "설정됨" if key else "미설정")
    if not key and not (tok and acc):
        sys.exit(1)
    opt = {k: v for k, v in zip(a[2::2], a[3::2])}
    tid, mx = opt.get("--theme", "vivasam"), min(int(opt.get("--max", MAX_PER_RUN)), MAX_PER_RUN)
    out = Path(a[1]); out.mkdir(parents=True, exist_ok=True)
    up = out.parent / "usage.json"; u = load_usage(up)
    scenes = [l.split("|", 1) for l in Path(a[0]).read_text(encoding="utf-8").splitlines() if "|" in l and not l.startswith("#")]
    scenes = scenes[:mx]
    made, cf_ok, model = [], bool(tok and acc), None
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
                print(f"[{name}] Cloudflare 실패 → {str(e)[:120]} · 이번 실행은 Gemini 로 넘깁니다")
                cf_ok = False
        elif cf_ok:
            print(f"Cloudflare 하루 상한({CF_DAY_CAP}장)에 닿음 → Gemini 로 넘깁니다"); cf_ok = False
        # 2순위: Gemini 무료 등급
        if not key:
            print(f"[{name}] 예비(Gemini) 키가 없어 건너뜀"); continue
        if u["count"] >= MONTH_CAP:
            print(f"Gemini 이번 달 상한({MONTH_CAP}장)에 닿아 멈춤"); break
        if model is None:
            model = pick_model(key) or ""
            print("Gemini 모델:", model.split("/")[-1] or "없음")
        if not model:
            print("무료로 쓸 수 있는 Gemini 이미지 모델이 없어 멈춥니다."); break
        body = {"contents": [{"role": "user", "parts": [{"text": f"{scene.strip()}. {STYLE}. {palette(tid)}."}]}],
                "generationConfig": {"responseModalities": ["IMAGE", "TEXT"]}}
        try:
            res = _http(f"{API}/{model}:generateContent?key={key}", body)
        except HTTPError as e:
            msg = _mask(e.read()[:300].decode("utf-8", "replace"))
            print(f"[{name}] HTTP {e.code} — 무료 한도 소진 또는 결제가 필요한 응답이라 여기서 멈춥니다. {msg}")
            break
        parts = res.get("candidates", [{}])[0].get("content", {}).get("parts", [])
        img = next((p.get("inlineData") or p.get("inline_data") for p in parts if p.get("inlineData") or p.get("inline_data")), None)
        if not img:
            print(f"[{name}] 이미지 없이 응답 — 건너뜀"); continue
        ext = "png" if "png" in img.get("mimeType", img.get("mime_type", "png")) else "jpg"
        (out / f"{name}.{ext}").write_bytes(base64.b64decode(img["data"]))
        made.append(f"{name}.{ext}(Gemini)"); u["count"] += 1
        up.write_text(json.dumps(u), encoding="utf-8")
        time.sleep(7)  # 무료 등급 분당 한도 여유
    print(f"만든 그림 {len(made)}장: {', '.join(made) or '-'} · Cloudflare 오늘 {u['cf_day']}/{CF_DAY_CAP} · Gemini 이번 달 {u['count']}/{MONTH_CAP}")


if __name__ == "__main__":
    main(sys.argv[1:])
