"""증분 처리(2026-12-20, 3단계 · 토큰 절약) — 바뀐 절만 다시 초벌·검수하고, Claude 에는 고칠 목록만 넘긴다.

  python -m proposal_studio.incremental <실행폴더>   # 바뀐 절 + 그 절의 높음·중간 점검 항목(압축)만 출력
캐시: <실행폴더>/.cache/sections.json  {절id: 내용해시}. 점검 실행 때마다 갱신하지 않고 'mark' 때만 저장한다(검수 끝낸 뒤).
"""
import hashlib
import json
import sys
from pathlib import Path


def _h(sec):
    return hashlib.sha256(json.dumps(sec, ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:16]


def section_hashes(doc):
    out = {}
    for ci, ch in enumerate(doc.get("chapters", [])):
        for si, sec in enumerate(ch.get("sections", [])):
            out[sec.get("id") or f"{ci + 1}.{si + 1}"] = _h(sec)
    return out


def changed(doc, cache_path):
    cur, old = section_hashes(doc), {}
    p = Path(cache_path)
    if p.exists():
        try:
            old = json.loads(p.read_text(encoding="utf-8"))
        except ValueError:
            old = {}
    return [k for k, v in cur.items() if old.get(k) != v], cur


def mark(doc, cache_path):
    p = Path(cache_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(section_hashes(doc), ensure_ascii=False), encoding="utf-8")


def review_list(doc, qa_report, cache_path, limit=40):
    """Claude 검수용 압축 목록: 바뀐 절의 H·M 항목 + 절 무관(전체) H 항목. 낮음(L)은 제외."""
    ids, _ = changed(doc, cache_path)
    keep = [i for i in qa_report.get("issues", []) if i["sev"] in ("H", "M") and (not i.get("where") or any(w in ids for w in i["where"].split(",")))]
    keep.sort(key=lambda i: "HM".index(i["sev"]))
    return {"changed_sections": ids, "n_total_issues": len(qa_report.get("issues", [])), "n_shown": min(len(keep), limit),
            "issues": [f"[{i['sev']}] {i['cat']} {i.get('where', '')}: {i['msg'][:110]}" for i in keep[:limit]]}


if __name__ == "__main__":
    run = Path(sys.argv[1])
    doc = json.loads((run / "proposal.json").read_text(encoding="utf-8"))
    qp = next(iter(sorted((run / "out").glob("*/qa_report.json"))), None)
    q = json.loads(qp.read_text(encoding="utf-8")) if qp else {"issues": []}
    r = review_list(doc, q, run / ".cache/sections.json")
    print(json.dumps(r, ensure_ascii=False, indent=1))
    if "--mark" in sys.argv:
        mark(doc, run / ".cache/sections.json")
        print("검수 기준 저장(다음부터 바뀐 절만 표시)")
