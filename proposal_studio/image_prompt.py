"""그림 프롬프트 공통 틀 + 점검(2026-12-20, 3단계) — 쪽마다 제각각이던 프롬프트를 테마 색·공통 스타일로 맞춘다.

  build(scene, theme_id, ratio="3:2") → 영문 프롬프트(색·스타일·금지 문구 자동)
  lint(prompt) → 문제 목록(글자 포함·실존 인물·로고·워터마크·비율 누락)
  check_file(path, kind) → 해상도·비율 점검(Pillow 있을 때)
외부 호출 없음. 이미지 생성은 사용자 구독(Genspark 등) 또는 기존 illustrate.py 경로를 그대로 쓴다.
"""
import json
import re
from pathlib import Path

HERE = Path(__file__).parent
BASE = ("flat vector editorial illustration for a Korean public-sector education proposal, calm and trustworthy, "
        "simple geometric shapes, subtle paper grain")
NEG = "no text, no letters, no logos, no watermark, no real people, generous empty space at the top for a title"
RATIO = {"cover": ("2:1", 2.0, 1800), "divider": ("3:2", 1.5, 1500), "page": ("3:2", 1.5, 1200)}


def palette(tid):
    t = next((x for x in json.loads((HERE / "themes.json").read_text(encoding="utf-8"))["themes"] if x["id"] == tid), None)
    if not t:
        return "limited calm blue and white palette"
    v = t["vars"]
    return f"color palette limited to {v['primary']}, {v['secondary']}, {v['accent']}, {v['soft']} and white"


def build(scene, tid, kind="divider"):
    ratio = RATIO.get(kind, RATIO["divider"])[0]
    return f"{scene.strip().rstrip('.')}. {BASE}, {palette(tid)}, aspect ratio {ratio}, {NEG}"


def lint(prompt):
    p, bad = prompt.lower(), []
    if "no text" not in p:
        bad.append("'no text' 가 없음 — 한글이 깨진 글자가 그림에 들어갈 수 있음")
    if not re.search(r"aspect ratio\s*\d:\d|\b\d:\d\b", p):
        bad.append("가로세로 비율이 없음(표지 2:1, 간지·쪽 3:2)")
    if re.search(r"photo\s*real|photograph|실사|사진처럼|8k|hyper\s*real", p):
        bad.append("사진처럼 보이는 표현 — 실제 행사 사진으로 오인될 수 있어 증빙 칸에는 쓰지 않음")
    if re.search(r"logo|brand name|로고|trademark", p) and "no logos" not in p:
        bad.append("로고·상표 요청 — 타사 로고는 넣지 않음")
    if re.search(r"celebrity|president|장관|대통령|연예인|실존", p):
        bad.append("실존 인물 연상 표현 — 초상권 위험")
    return bad


def check_file(path, kind="divider"):
    """파일 해상도·비율 → 문제 목록. Pillow 가 없으면 점검 생략([])."""
    try:
        from PIL import Image
    except ImportError:
        return []
    ratio, want, minw = RATIO.get(kind, RATIO["divider"])
    try:
        with Image.open(path) as im:
            w, h = im.size
    except Exception as e:  # noqa: BLE001
        return [f"이미지를 열 수 없음({type(e).__name__})"]
    bad = []
    if w < minw:
        bad.append(f"가로 {w}px < 권장 {minw}px — 인쇄 시 흐려짐")
    if abs(w / h - want) > 0.25:
        bad.append(f"비율 {w / h:.2f} — {ratio}({want}) 와 다름, 잘림 위험")
    return bad
