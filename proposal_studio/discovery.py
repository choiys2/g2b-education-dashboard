"""창의 발굴 시트(2026-12-20) — 집필 전에 차별화 후보를 구조적으로 넓히고 하나로 수렴하는 작업지.

  python -m proposal_studio.discovery make <spec.json> <out.md>      # RFP 분석에서 질문이 채워진 시트
  python -m proposal_studio.discovery check <시트.md>                  # 비어 있는 칸·선정 근거 점검
규칙 기반(AI 호출 0). 시트는 Claude 가 .claude/skills 의 analogical-thinking·scamper·backcasting·six-thinking-hats·premortem
방법으로 채우고, 사람이 하나를 확정한다. 결과 시트는 실행 폴더(비공개)에만 둔다 — 공개 저장소에 두지 않는다.
"""
import json
import re
import sys
from pathlib import Path

METHODS = [
    ("analogical-thinking", "다른 분야 차용", "이 사업의 핵심 문제(예: {core})를 이미 잘 푸는 다른 분야는? 구조(작동 원리)만 가져오고 한계도 적는다."),
    ("scamper", "기존 방식 변형", "경쟁사가 하는 통상 방식을 대체·결합·적응·변형·다른 용도·제거·뒤집기 7가지 질문으로 변형한다."),
    ("backcasting", "거꾸로 로드맵", "사업 종료 시점에 평가위원이 '해냈다'고 말할 모습(수치)을 먼저 쓰고, 거기서 거꾸로 분기별 이정표를 잇는다."),
    ("six-thinking-hats", "평가위원 관점", "사실·감정·우려·이점·창의·진행 6가지 모자로 후보를 한 번씩 본다. 특히 우려(검정)에서 탈락하면 보강안을 적는다."),
    ("premortem", "실패 가정", "사업이 실패했다고 가정하고 이유 5개와 사전 징후·예방책을 적는다. 예방책은 본문 '위험관리' 절로 옮긴다."),
]
SELECT_COLS = "후보 | 대응 평가항목 | 근거 자료(실적·수치) | 경쟁사가 따라 하기 어려운 이유 | 선정(○/×)"


def make(spec):
    ev = spec.get("eval", [])
    core = (spec.get("rfp") or {}).get("title") or spec.get("title") or "사업 핵심 과업"
    musts = [m.get("text", "") for m in spec.get("must", [])][:8]
    L = [f"# 창의 발굴 시트 — {core}", "",
         "> 후보는 방법마다 3개 이상 쓴다. 근거 없는 수치·실적은 쓰지 않고 `[확인]` 으로 남긴다. 내부 자료는 외부 AI 에 보내지 않는다.", "",
         "## 평가 기준(차별화가 닿아야 할 곳)"]
    L += [f"- {e.get('item', '')} ({e.get('points', '')}점)" for e in ev] or ["- (spec.eval 비어 있음 — 평가 기준부터 채우기)"]
    if musts:
        L += ["", "## 반드시 지킬 요구(후보가 어기면 탈락)"] + [f"- {m}" for m in musts]
    for i, (sk, name, q) in enumerate(METHODS, 1):
        L += ["", f"## {i}. {name} (`{sk}`)", q.format(core=core), "",
              "| # | 후보 | 한 줄 설명 | 한계·위험 |", "|---|---|---|---|"]
        L += [f"| {i}-{n} |  |  |  |" for n in (1, 2, 3)]
    L += ["", "## 6. 수렴 — 승부 메시지 후보 선정", f"| {SELECT_COLS} |", "|---|---|---|---|---|", "|  |  |  |  |  |", "|  |  |  |  |  |", "",
          "## 7. 확정(사람이 한다)", "- 승부 메시지(최대 3개, 문장):", "  1. ", "- 포기하는 후보와 이유:", ""]
    return "\n".join(L)


def check(md):
    out = []
    rows = [r for r in md.splitlines() if re.match(r"\|\s*\d+-\d+\s*\|", r)]
    empty = [r.split("|")[1].strip() for r in rows if not r.split("|")[2].strip()]
    if len(empty) == len(rows):
        out.append(("H", "후보가 하나도 안 채워짐"))
    elif empty:
        out.append(("L", f"비어 있는 후보 칸 {len(empty)}개({', '.join(empty[:6])})"))
    sel = [r for r in md.splitlines() if r.startswith("|") and re.search(r"[○O]\s*\|?\s*$", r.strip())]
    if not sel:
        out.append(("H", "수렴 표에 선정(○)된 후보가 없음"))
    for r in sel:
        c = [x.strip() for x in r.strip("|").split("|")]
        if len(c) >= 5 and (not c[2] or not c[3]):
            out.append(("M", f"선정 후보 '{c[0]}' 의 근거 자료 또는 모방 어려운 이유가 비어 있음"))
    if re.search(r"승부 메시지.*:\s*\n\s*1\.\s*$", md):
        out.append(("M", "7. 확정의 승부 메시지가 비어 있음"))
    return out


def main(a):
    if len(a) >= 3 and a[0] == "make":
        spec = json.loads(Path(a[1]).read_text(encoding="utf-8"))
        Path(a[2]).write_text(make(spec), encoding="utf-8")
        print("시트 생성:", a[2])
    elif len(a) >= 2 and a[0] == "check":
        r = check(Path(a[1]).read_text(encoding="utf-8"))
        for s, m in r:
            print(f"[{s}] {m}")
        print("통과" if not r else f"{len(r)}건")
        return 1 if any(s == "H" for s, _ in r) else 0
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
