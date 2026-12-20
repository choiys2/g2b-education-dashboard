"""논리 점검(2026-12-20, 1단계) — 형식이 아니라 '주장→근거→평가기준' 사슬을 본다. 규칙 기반, AI 호출 0.

qa.check 가 호출한다: issues 목록에 (sev, cat, msg, where) 를 더한다.
- 승부 메시지(plan.win_themes) 가 장(章)마다 반복되는지(0회 = 높음, 일부 장만 = 중간)
- 평가항목(spec.eval)에 답하는 쪽(page.eval)이 하나도 없으면 높음
- 쪽의 첫 주장(lead/tagbar/headbar)이 있는데 수치·표·도식 근거가 없으면 낮음(5쪽 이상이면 중간)
- 배점이 큰 절(상위)에 도식이 없으면 중간, 도식은 있으나 결론 한 줄(band·callout·summary·note)이 없으면 낮음
"""
import re

from . import diagram_hint

QTY = re.compile(r"\d[\d,\.]*\s*(%|명|개교|개|회|건|억|만|천|원|점|시간|차시|분|일|주|개월|배|단계|권역|종)")
STOP = {"사업", "운영", "제안", "교육", "지원", "체계", "구축", "프로그램", "통한", "위한", "기반"}


def _words(s):
    return [w for w in re.findall(r"[가-힣A-Za-z0-9]{2,}", re.sub(r"\*\*|__", "", s or "")) if w not in STOP]


def _theme_keys(t):
    """승부 메시지 하나 → 찾을 핵심어(제목 우선, 없으면 본문 앞쪽). 최대 4개."""
    ws = _words(t.get("title", "")) or _words(t.get("body", ""))[:4]
    return list(dict.fromkeys(ws))[:4]


def _chapter_texts(doc, texts):
    out = []
    for ch in doc.get("chapters", []):
        out.append((ch.get("title", ""), "\n".join(texts(ch.get("sections", [])))))
    return out


def run(doc, spec, plan, secs, add, texts, evidence_types, diagram_types):
    # 1) 승부 메시지 반복
    themes = (plan or {}).get("win_themes") or []
    chs = [c for c in _chapter_texts(doc, texts) if c[1].strip()]
    body_chs = [c for c in chs if not re.search(r"일반\s*현황|증빙|참고", c[0])] or chs
    for t in themes:
        keys = _theme_keys(t)
        if not keys or not body_chs:
            continue
        hit = [c[0] for c in body_chs if any(k in c[1] for k in keys)]
        name = (t.get("title") or t.get("tag") or "승부 메시지")[:30]
        if not hit:
            add("H", "논리", f"승부 메시지 '{name}'({'/'.join(keys[:3])})이 본문 어느 장에도 나오지 않음 — 평가위원이 기억할 메시지가 사라짐")
        elif len(hit) * 2 < len(body_chs):
            add("M", "논리", f"승부 메시지 '{name}'이 {len(hit)}/{len(body_chs)}개 장에만 나옴 — 장마다 한 번은 증거와 함께 반복")
    # 2) 평가항목 대응 쪽
    refs = []
    for ch in doc.get("chapters", []):
        for sec in ch.get("sections", []):
            for pg in sec.get("pages", []):
                if pg.get("eval"):
                    refs.append(str(pg["eval"]))
    if refs:
        blob = re.sub(r"\s+", "", " ".join(refs))
        for e in spec.get("eval", []):
            item = re.sub(r"\s+", "", e.get("item", ""))
            if item and item not in blob and e.get("points", 0) > 0:
                add("H", "논리", f"평가항목 '{e['item']}'({e.get('points')}점)에 답한다고 표시한 쪽(eval)이 없음 — 어느 쪽이 답하는지 연결", ",".join(e.get("sections", [])))
    # 3) 주장은 있는데 근거 없는 쪽
    weak = []
    for ch in doc.get("chapters", []):
        for sec in ch.get("sections", []):
            for pg in sec.get("pages", []):
                if pg.get("evidence"):
                    continue
                bl = pg.get("blocks", [])
                if not bl:
                    continue
                claim = bl[0].get("type") in ("lead", "tagbar", "headbar") or any(b.get("type") in ("lead", "tagbar") for b in bl[:2])
                txt = "\n".join(texts([pg]))
                has_ev = any(b.get("type") in evidence_types or b.get("type") in diagram_types for b in bl) or len(QTY.findall(txt)) >= 2
                if claim and not has_ev:
                    weak.append((sec.get("id", ""), pg.get("heading", "")))
    if weak:
        names = ", ".join(f"{h or s}" for s, h in weak[:4])
        add("M" if len(weak) >= 5 else "L", "논리", f"주장만 있고 근거(수치 2개 이상·표·도식)가 없는 쪽 {len(weak)}개({names}{'…' if len(weak) > 4 else ''})")
    # 4) 배점 큰 절의 도식·결론 띠
    pts = {}
    for e in spec.get("eval", []):
        for i in e.get("sections", []):
            pts[i] = pts.get(i, 0) + e.get("points", 0) / max(len(e["sections"]), 1)
    big = sorted(pts, key=pts.get, reverse=True)[:3]
    for ch in doc.get("chapters", []):
        for sec in ch.get("sections", []):
            sid = sec.get("id")
            if sid not in big:
                continue
            blocks = [b for pg in sec.get("pages", []) for b in pg.get("blocks", [])]
            if not any(b.get("type") in diagram_types or b.get("type") in ("process", "gantt", "org") for b in blocks):
                add("M", "도식", f"배점 상위 절 '{sec.get('title')}'에 도식(흐름·체계·일정)이 없음 — 심사위원이 한눈에 보는 그림 1개", sid)
            for pg in sec.get("pages", []):
                bl = pg.get("blocks", [])
                if any(b.get("type") in diagram_types or b.get("type") in ("process", "cycle", "hub") for b in bl) and \
                        not any(b.get("type") in ("band", "callout", "summary", "note") or b.get("result") for b in bl):
                    add("L", "도식", f"'{pg.get('heading', '')}' 도식 아래에 결론 한 줄(band·callout)이 없음", sid)
                    break
    # 5) 도식 유형 추천(근거 없는 글머리 쪽)
    for sid, heading, kind, why in diagram_hint.suggest_doc(doc, evidence_types | diagram_types)[:5]:
        add("L", "도식", f"'{heading}' 쪽은 글머리만 있음 — '{kind}' 도식 추천({why})", sid)
