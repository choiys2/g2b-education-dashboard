#!/usr/bin/env python3
"""RFP 해석기: 제안요청서(HWPX·HWP·PDF) → 본문 텍스트 + 자동 검출 초안(spec_auto.json).

  python -m proposal_studio.spec <RFP 파일> <출력폴더>

자동 검출은 '교차 확인용 초안'이다. 최종 spec.json 은 Claude 가 RFP 전문을 읽고 SCHEMA.md 형식으로 확정한다.
검출 항목: 쪽수 한도, 제출 형식, 공동수급·하도급 허용 여부, 배점표(항목·점수), 작성 목차, 모호표현 금지 조항, 발표 시간.
"""
import json
import re
import subprocess
import sys
import zipfile
from pathlib import Path


def hwpx_text(path):
    out = []
    with zipfile.ZipFile(path) as z:
        secs = sorted([n for n in z.namelist() if re.match(r"Contents/section\d+\.xml$", n)], key=lambda n: int(re.findall(r"\d+", n)[0]))
        for n in secs:
            s = z.read(n).decode("utf-8", "ignore")
            for p in re.findall(r"<hp:p\b.*?</hp:p>", s, flags=re.S):
                t = re.sub(r"<[^>]+>", "", "".join(re.findall(r"<hp:t[^>]*>(.*?)</hp:t>", p, flags=re.S))).strip()
                if t:
                    out.append(t)
    return "\n".join(out)


def text_of(path):
    path = Path(path)
    ext = path.suffix.lower()
    if ext == ".hwpx":
        return hwpx_text(path)
    if ext == ".pdf":
        return subprocess.run(["pdftotext", "-layout", str(path), "-"], capture_output=True, text=True).stdout
    if ext == ".hwp":
        import doc_text  # 저장소 루트 모듈(HWP 5.x 본문 추출)
        return doc_text._hwp5_text(path.read_bytes())
    return path.read_text(encoding="utf-8", errors="ignore")


def detect(t):
    lines = [x.strip() for x in t.splitlines() if x.strip()]
    d = {}
    m = re.search(r"총\s*(\d+)\s*페이지(?:\((\d+)장\))?", t)
    if m:
        d["page_limit"] = int(m.group(1))
        d["page_limit_note"] = lines[next(i for i, x in enumerate(lines) if m.group(0) in x)]
    m = re.search(r"(PDF|HWP)\s*파일\s*형식[^\n]*", t)
    d["format"] = m.group(0) if m else ""
    d["joint_bid_banned"] = bool(re.search(r"공동수급[^\n]{0,15}(불허|불가|허용하지)", t))
    d["subcontract_banned"] = bool(re.search(r"하도급[^\n]{0,15}(불허|불가|금지)|하도급을 주었을", t))
    d["own_staff_only"] = bool(re.search(r"자사인력으로 구성", t))
    d["vague_banned"] = bool(re.search(r"모호한 표현", t))
    m = re.search(r"발표시간\)?\s*([^\n]+)", t)
    d["presentation"] = m.group(1)[:60] if m else ""
    m = re.search(r"기술평가\s*\(?(\d+)%\)?\s*와\s*가격평가\s*\(?(\d+)%", t)
    d["weights"] = {"tech": int(m.group(1)), "price": int(m.group(2))} if m else {}
    m = re.search(r"배점한도의\s*(\d+)%\s*이상", t)
    d["qualify_pct"] = int(m.group(1)) if m else None
    # 배점표: 'N점' 단독 줄의 바로 위 줄을 항목명으로(줄바꿈된 항목명은 이어 붙임)
    ev = []
    for i, x in enumerate(lines):
        if re.fullmatch(r"\d{1,2}점", x) and i > 0:
            name = lines[i - 1]
            if i > 1 and len(lines[i - 2]) <= 8 and not re.search(r"점$|배점|심사", lines[i - 2]) and len(name) <= 4:
                name = lines[i - 2] + " " + name
            crit = []
            for y in lines[i + 1:i + 8]:
                if re.fullmatch(r"\d{1,2}점", y) or y in ("관련자료",):
                    break
                crit.append(y)
            ev.append({"item": name, "points": int(x[:-1]), "criteria_raw": crit[:6]})
    d["eval"] = ev
    d["eval_total"] = sum(e["points"] for e in ev)
    # 작성 목차: '제안서 작성 목차' 이후 Ⅰ~Ⅳ / 1. 형식 줄
    toc, on = [], False
    for x in lines:
        if "작성 목차" in x:
            on, toc = True, []
            continue
        if on:
            if re.match(r"^[ⅠⅡⅢⅣⅤ]\.", x) or re.match(r"^\d+(\.\d+)?\.?\s", x):
                toc.append(x)
            elif toc and ("작성 내용" in x or "작성항목" in x):
                break
    d["toc_raw"] = toc[:40]
    return d


def main(src, out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    t = text_of(src)
    (out / "rfp.txt").write_text(t, encoding="utf-8")
    d = detect(t)
    (out / "spec_auto.json").write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    return d


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    print(json.dumps(main(sys.argv[1], sys.argv[2]), ensure_ascii=False, indent=1))
