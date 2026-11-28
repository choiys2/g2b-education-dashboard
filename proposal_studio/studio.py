#!/usr/bin/env python3
"""제안서 스튜디오 한 번에 돌리기.

  python -m proposal_studio.studio themes                                   # 테마 목록
  python -m proposal_studio.studio analyze <RFP파일> <실행폴더>              # 텍스트 + 자동 검출
  python -m proposal_studio.studio make <실행폴더> [--themes story,trust] [--formats body,summary,slides]
      실행폴더의 proposal.json · spec.json 으로 테마별 본문·요약서·발표 PDF + 점검 리포트까지 만든다.
"""
import json
import sys
from pathlib import Path

from . import qa, render, spec


def make(run, themes=None, formats=("body", "summary", "slides")):
    run = Path(run)
    doc = json.loads((run / "proposal.json").read_text(encoding="utf-8"))
    themes = themes or [doc["meta"].get("theme") or "story"]
    res = {}
    for t in themes:
        out = run / "out" / t
        rr = render.build(run / "proposal.json", out, t, formats, shots=3)
        q = qa.run(run / "proposal.json", run / "spec.json", out, t) if (run / "spec.json").exists() else None
        res[t] = {"pages": {k: v["pages"] for k, v in rr["outputs"].items()},
                  "overflow": sum(len(v["overflow"]) for v in rr["outputs"].values()),
                  "qa": {"score": q["score"], "progress": q["progress"], "count": q["count"]} if q else None}
    (run / "out" / "summary.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    return res


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    opt = dict(zip(a[1::2], a[2::2])) if a[0] == "themes" else dict(zip(a[2::2], a[3::2]))
    if a[0] == "themes":
        for t in render.themes():
            print(f"{t['id']:7s} {t['name']} — {t['desc']} (추천: {t['best_for']})")
    elif a[0] == "analyze":
        print(json.dumps(spec.main(a[1], a[2]), ensure_ascii=False, indent=1))
    elif a[0] == "make":
        th = opt.get("--themes", "").split(",") if opt.get("--themes") else None
        fm = tuple(opt.get("--formats", "body,summary,slides").split(","))
        print(json.dumps(make(a[1], th, fm), ensure_ascii=False, indent=1))
    else:
        sys.exit(__doc__)
