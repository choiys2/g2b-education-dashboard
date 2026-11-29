#!/usr/bin/env python3
"""RFP 해석기: 제안요청서(HWPX·HWP·PDF) → 본문 텍스트 + 자동 검출 초안(spec_auto.json).

  python -m proposal_studio.spec <RFP 파일> <출력폴더>
  python -m proposal_studio.spec diff <초안 RFP> <최종 RFP> <출력.json>   # 공고 전후·정정공고 비교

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
    # 배점표: 'N점' 단독 줄 기준. 두 형식 모두 처리 —
    #  (가) 항목 → N점 → 심사기준   (나) 항목 → 심사기준… → N점
    # 위로 거슬러 올라가며 심사기준(‘-’로 시작·긴 문장)·자료명을 건너뛰고 짧은 항목명을 찾는다. '소 계' 는 합계라 뺀다.
    ev = []
    start = next((i for i, x in enumerate(lines) if "배점표" in x), 0)
    stop = next((i for i, x in enumerate(lines[start:], start) if "평가기준 -" in x or "경영상태 평가기준 -" in x), len(lines))
    skip = re.compile(r"^-|^※|등급확인서|^신용평가$|^제안서$|^입찰가격$|^관련자료$|^배점$|^심사기준$|^평가항목$|^[기술평가]$")
    for i in range(start, stop):
        x = lines[i]
        if not re.fullmatch(r"\d{1,2}점", x):
            continue
        j, crit = i - 1, []
        while j > start and (skip.search(lines[j]) or len(lines[j]) > 14 or re.fullmatch(r"\d{1,2}점", lines[j])):
            if re.fullmatch(r"\d{1,2}점", lines[j]):
                break
            if not skip.search(lines[j]) or lines[j].startswith("-"):
                crit.insert(0, lines[j])
            j -= 1
        name = lines[j] if j > start else ""
        if j - 1 > start and len(lines[j - 1]) <= 8 and lines[j - 1].endswith("및"):
            name = lines[j - 1] + " " + name
        if not crit:  # (가) 형식: 점수 뒤에 심사기준
            crit = [y for y in lines[i + 1:i + 7] if not re.fullmatch(r"\d{1,2}점", y)][:4]
        if "소 계" in name or "소계" in name:
            continue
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


KEYS = ["page_limit", "format", "joint_bid_banned", "subcontract_banned", "own_staff_only", "vague_banned", "presentation", "weights", "qualify_pct", "eval_total"]


def diff(old_txt, new_txt):
    """초안 RFP ↔ 최종 RFP 비교: 검출 항목 변화 + 바뀐 조항 줄(숫자·금액·자격이 든 줄 우선)."""
    import difflib
    a, b = detect(old_txt), detect(new_txt)
    changes = [{"key": k, "old": a.get(k), "new": b.get(k)} for k in KEYS if a.get(k) != b.get(k)]
    ea = {e["item"]: e["points"] for e in a["eval"]}
    eb = {e["item"]: e["points"] for e in b["eval"]}
    evd = [{"item": k, "old": ea.get(k), "new": eb.get(k)} for k in sorted(set(ea) | set(eb)) if ea.get(k) != eb.get(k)]
    la = [x.strip() for x in old_txt.splitlines() if x.strip()]
    lb = [x.strip() for x in new_txt.splitlines() if x.strip()]
    lines = []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, la, lb, autojunk=False).get_opcodes():
        if op == "equal":
            continue
        old_l, new_l = la[i1:i2], lb[j1:j2]
        hot = any(re.search(r"\d|원|공동|하도급|자격|페이지|배점|점$|회|개교", x) for x in old_l + new_l)
        lines.append({"op": op, "old": old_l[:6], "new": new_l[:6], "hot": hot})
    return {"detected_changes": changes, "eval_changes": evd, "line_changes": lines,
            "hot_count": sum(1 for x in lines if x["hot"])}


def main(src, out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    t = text_of(src)
    (out / "rfp.txt").write_text(t, encoding="utf-8")
    d = detect(t)
    (out / "spec_auto.json").write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    return d


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "diff":  # python -m proposal_studio.spec diff <초안> <최종> <출력.json>
        r = diff(text_of(sys.argv[2]), text_of(sys.argv[3]))
        Path(sys.argv[4]).write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
        print(json.dumps({"detected_changes": r["detected_changes"], "eval_changes": r["eval_changes"], "hot_count": r["hot_count"]}, ensure_ascii=False, indent=1))
        sys.exit(0)
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    print(json.dumps(main(sys.argv[1], sys.argv[2]), ensure_ascii=False, indent=1))
