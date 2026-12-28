#!/usr/bin/env python3
"""
AI 공간 자료 묶음(2026-12-11) — 두 저장소의 수집본·정리본을 검색용 조각(JSONL)으로 묶는다.
결과는 저장소 밖 폴더에만 쓴다(내부 자료 포함 — 공개 저장소 커밋 금지). Claude 전용 비공개 페이지가 읽는다.
제외: 암호화본(*.enc.*), 상태·캐시·사용량 파일, 설정·워크플로·도구, 이미지.
  python ai_space_bundle.py OUT_DIR [PRIVATE_DIR]
"""
import html
import json
import os
import re
import sys
import subprocess
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKIP = re.compile(r"(\.enc\.|_status\.json|_cache|usage|probe|_state|geo\.json|pipeline_|ai_drafts|daily_stats|\.rules$|cf_headers)")
SKIP_DIR = {"status", ".git", ".github", "config", "tools", "images", "brand", "seed"}
SECRET = re.compile(r"(api[_-]?key|token|password|secret|serviceKey)", re.I)
CH = 900

# 출처 설명(AI 가 어디를 찾아야 할지 고르는 데 씀)
DESC = {
    "history": "매일·매주 자동 수집본(입찰·계약·뉴스·교사 커뮤니티·경쟁사·교육청 신호 등)",
    "static_data": "정리된 기준 자료(AI 학교·지역·샘몰/샘메이드 큐레이션·교사단체·업계 트렌드)",
    "strategy_room": "내부 전략 정리본(2027 경영계획·CG 셀별 계획·예산·니즈 아이디어·지시사항·회원 분석)",
    "weekly_data": "셀별 주간보고(프로젝트·공정률·리스크·결정사항)",
    "exec_pack": "일일 경영 종합 팩",
    "data_pack": "주제별 데이터 팩(시장·발주·경쟁사·교사트렌드·영업·샘몰·매출)",
    "my_weekly": "사업총괄 주간 초안", "reports": "보고서(가상 이사회·품질 점검 등)", "proposals": "제안서 초안",
    "decisions": "결정 기록", "content_pl": "콘텐츠 손익", "branch": "총판", "textbook": "교과서", "guides": "가이드",
    "archive": "보관 자료", "alerts": "알림", "my_schedule": "일정", "design": "디자인 용어·스타일 정리",
}


def _flat(v, depth=0):
    if isinstance(v, dict):
        return "; ".join(f"{k}: {_flat(x, depth + 1)}" for k, x in v.items() if not SECRET.search(str(k)))
    if isinstance(v, list):
        return " | ".join(_flat(x, depth + 1) for x in v[:60])
    return str(v)


def _date(o, fallback=""):
    if isinstance(o, dict):
        for k in ("date", "as_of", "updated", "pub", "published", "posted", "d", "ts", "at", "dt", "openDate", "bidNtceDt"):
            if o.get(k):
                return str(o[k])[:10]
    return fallback


_GIT = {}


def _file_date(p, rel, o=None):
    """파일 자료일: 파일 이름의 날짜 → 안에 적힌 생성일 → 마지막 커밋일 → 파일 시각.
    새로 받은 저장소는 파일 시각이 모두 '오늘'이라, 옛 자료가 최신으로 보이지 않게 뒤로 미룬다."""
    m = re.search(r"20\d\d-\d\d-\d\d", rel)
    if m:
        return m.group(0)
    for x in ((o, o.get("meta")) if isinstance(o, dict) else ()):
        if isinstance(x, dict):
            for k in ("generated", "generated_at", "collected_at", "built", "date_start"):
                if re.match(r"20\d\d-\d\d-\d\d", str(x.get(k) or "")):
                    return str(x[k])[:10]
    return _git_dates(p).get(str(p)) or date.fromtimestamp(p.stat().st_mtime).isoformat()


def _git_dates(p):
    top = next((q for q in p.parents if (q / ".git").exists()), None)
    if top is None:
        return {}
    if top not in _GIT:
        _GIT[top], day = {}, ""
        try:
            log = subprocess.run(["git", "-C", str(top), "-c", "core.quotepath=off", "log", "--format=@%cs", "--name-only"],
                                 capture_output=True, text=True, timeout=300).stdout
        except (OSError, subprocess.SubprocessError):
            log = ""
        for ln in log.splitlines():
            if ln.startswith("@"):
                day = ln[1:]
            elif ln:
                _GIT[top].setdefault(str(top / ln), day)
    return _GIT[top]


def _title(o, fallback):
    if isinstance(o, dict):
        for k in ("title", "name", "bidNtceNm", "cntrctNm", "headline", "idea", "need", "course", "label", "k", "id"):
            if o.get(k):
                return str(o[k])[:120]
    return fallback


def _chunks(text):
    text = re.sub(r"\s+", " ", text).strip()
    return [text[i:i + CH] for i in range(0, len(text), CH)] or [""]


def _emit(out, src, file, title, d, text):
    for n, c in enumerate(_chunks(text)):
        if len(c) < 20:
            continue
        out.append({"id": f"{len(out)}", "src": src, "file": file, "title": title + (f" ({n + 1})" if n else ""), "date": d, "text": c})


def _json_file(out, src, p, rel):
    try:
        if p.suffix == ".jsonl":
            fd = _file_date(p, rel)
            recs = [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]
            for r in recs[-1500:]:
                _emit(out, src, rel, _title(r, p.stem), _date(r, fd), _flat(r))
            return
        o = json.loads(p.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return
    top = _date(o) or _file_date(p, rel, o)
    if isinstance(o, list):
        for r in o[:1500]:
            _emit(out, src, rel, _title(r, p.stem), _date(r, top), _flat(r))
    elif isinstance(o, dict):
        for k, v in o.items():
            if SECRET.search(str(k)):
                continue
            if isinstance(v, list) and len(v) > 3 and all(isinstance(x, dict) for x in v[:3]):
                for r in v[:1500]:
                    _emit(out, src, rel, f"{p.stem} › {k} › {_title(r, '')}", _date(r, top), _flat(r))
            else:
                _emit(out, src, rel, f"{p.stem} › {k}", top, f"{k}: {_flat(v)}")


def _text_file(out, src, p, rel):
    t = p.read_text(encoding="utf-8", errors="ignore")
    if p.suffix == ".html":
        t = html.unescape(re.sub(r"<(script|style)[\s\S]*?</\1>|<[^>]+>", " ", t))
    d = _file_date(p, rel)
    parts = re.split(r"\n(?=#{1,3} )", t) if p.suffix == ".md" else [t]
    for s in parts:
        head = s.strip().split("\n", 1)[0].lstrip("# ").strip()[:80] if p.suffix == ".md" else p.stem
        _emit(out, src, rel, f"{p.stem} › {head}" if head and head != p.stem else p.stem, d, s)


def walk(out, root, label_fn):
    for p in sorted(root.rglob("*")):
        if not p.is_file() or set(p.relative_to(root).parts) & SKIP_DIR or SKIP.search(p.name):
            continue
        rel = str(p.relative_to(root))
        src = label_fn(rel)
        if src is None:
            continue
        if p.suffix in (".json", ".jsonl"):
            _json_file(out, src, p, rel)
        elif p.suffix in (".md", ".html") and p.stat().st_size < 600_000:
            _text_file(out, src, p, rel)


def main(out_dir, priv):
    out = []
    walk(out, HERE / "history", lambda r: "history")
    walk(out, HERE / "static_data", lambda r: "static_data")
    if priv and priv.is_dir():
        walk(out, priv, lambda r: (r.split("/")[0] if "/" in r else None))
    srcs = {}
    for d in out:
        s = srcs.setdefault(d["src"], {"src": d["src"], "desc": DESC.get(d["src"], ""), "n": 0, "files": set(), "min": "9999", "max": ""})
        s["n"] += 1
        s["files"].add(d["file"])
        if d["date"][:4].isdigit():
            s["min"], s["max"] = min(s["min"], d["date"]), max(s["max"], d["date"])
    meta = {"built": date.today().isoformat(), "docs": len(out),
            "sources": [{**v, "files": len(v["files"]), "min": v["min"] if v["min"] != "9999" else ""} for v in srcs.values()]}
    od = Path(out_dir)
    od.mkdir(parents=True, exist_ok=True)
    with open(od / "corpus.json", "w", encoding="utf-8") as f:
        f.write("[\n" + ",\n".join(json.dumps(d, ensure_ascii=False) for d in out) + "\n]\n")
    (od / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"조각 {len(out)}개 · {(od / 'corpus.json').stat().st_size / 1e6:.1f}MB · 출처 {len(srcs)}개")
    # 신선도 표식(U2, 2026-12-11): 날짜·조각 수만 — 내용 없음. 07:00 루틴이 올리기에 성공한 뒤 비공개 저장소에 커밋하면
    # 배포 때 pipeline_watch 'AI 공간 자료' 항목이 이 날짜로 2일 이상 밀림을 알린다.
    if priv and priv.is_dir():
        (priv / "status").mkdir(exist_ok=True)
        (priv / "status" / "ai_space.json").write_text(json.dumps({"built": meta["built"], "docs": len(out), "sources": len(srcs)}, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    env = os.environ.get("PRIVATE_DATA_DIR", "").strip()
    priv = Path(sys.argv[2]) if len(sys.argv) > 2 else (Path(env) if env else HERE.parent / "vs-insight-private")
    main(sys.argv[1], priv)
