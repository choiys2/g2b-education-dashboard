#!/usr/bin/env python3
"""
제안서 표지·간지 일러스트 생성 — Gemini 무료 등급 안에서만(키: 환경변수 GEMINI_API_KEY).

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
MONTH_CAP = int(os.environ.get("IMG_MONTH_CAP", "30"))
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
    m = dt.date.today().strftime("%Y-%m")
    if u.get("month") != m:
        u = {"month": m, "count": 0}
    return u


def main(a):
    if len(a) < 2:
        sys.exit(__doc__)
    key = os.environ.get("GEMINI_API_KEY")
    print("GEMINI_API_KEY:", "설정됨" if key else "미설정")
    if not key:
        sys.exit(1)
    opt = {k: v for k, v in zip(a[2::2], a[3::2])}
    tid, mx = opt.get("--theme", "vivasam"), min(int(opt.get("--max", MAX_PER_RUN)), MAX_PER_RUN)
    out = Path(a[1]); out.mkdir(parents=True, exist_ok=True)
    up = out.parent / "usage.json"; u = load_usage(up)
    scenes = [l.split("|", 1) for l in Path(a[0]).read_text(encoding="utf-8").splitlines() if "|" in l and not l.startswith("#")]
    left = min(mx, MONTH_CAP - u["count"])
    if left <= 0:
        print(f"이번 달 상한({MONTH_CAP}장)에 닿아 멈춤"); return
    if len(scenes) > left:
        print(f"요청 {len(scenes)}장 중 {left}장만 만듭니다(상한)"); scenes = scenes[:left]
    model = pick_model(key)
    if not model:
        print("무료로 쓸 수 있는 이미지 모델이 목록에 없습니다. 만들지 않고 멈춥니다."); return
    print("모델:", model.split("/")[-1])
    made = []
    for name, scene in scenes:
        name = re.sub(r"[^\w\-]", "_", name.strip())[:40] or "img"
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
        made.append(f"{name}.{ext}"); u["count"] += 1
        up.write_text(json.dumps(u), encoding="utf-8")
        time.sleep(7)  # 무료 등급 분당 한도 여유
    print(f"만든 그림 {len(made)}장: {', '.join(made) or '-'} · 이번 달 {u['count']}/{MONTH_CAP}")


if __name__ == "__main__":
    main(sys.argv[1:])
