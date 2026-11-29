#!/usr/bin/env python3
"""1차 승인 패키지 자동 생성: spec.json + plan.json (+ alloc.json, rfp_diff.json) → '1차승인패키지' PDF.

  python -m proposal_studio.gate1 <실행폴더> [--theme trust]

plan.json (Claude 가 RFP 를 읽고 작성, 없으면 해당 쪽은 '[작성]' 자리로 나온다):
  {"one_liner": "사업 한 문장", "win_themes": [{"icon","tag","title","body"}], "answers": {"평가항목": "우리의 답"},
   "ideas": [{"idea","target","status":"후보|채택|보류"}], "questions": [{"text","sub"}], "areas": ["영역명", ...],
   "area_topics": [["영역","주제A","주제B"]], "flow": [{"title","body"}], "needs": [["필요 자료","용도","없으면"]]}
"""
import json
import re
import sys
from pathlib import Path

from . import render, scaffold


def _won(s):
    import re
    m = re.search(r"([\d,]+)\s*천원", s or "")
    return f"{int(m.group(1).replace(',', '')) / 100000:.2f}" if m else "-"


def build(spec, plan, alloc=None, diff=None):
    rfp = spec.get("rfp", {})
    alloc = alloc or scaffold.allocate(spec)
    nch = len({k.split(".")[0] for k in alloc})
    total = sum(alloc.values()) + 2 + nch
    P = []
    # 1. 요약
    ev_tech = [e for e in spec.get("eval", []) if e["item"] != "가격평가"]
    tech = sum(e["points"] for e in ev_tech)
    qual = round(tech * (spec.get("qualify_pct") or 85) / 100, 1)
    kv = [["사업명", rfp.get("title", "-"), "발주", rfp.get("client", "-")],
          ["예산", rfp.get("budget", "-"), "기간", rfp.get("period", "-")],
          ["마감", rfp.get("due", "-"), "발표", spec.get("presentation", "-")]]
    P.append({"stitle": "RFP 핵심 요약", "chlabel": "① 분석", "heading": "한눈에 보는 사업", "icon": "◎", "blocks": [
        {"type": "lead", "text": plan.get("one_liner") or "[작성] 사업을 한 문장으로"},
        {"type": "kpis", "items": [{"value": _won(rfp.get("budget")), "unit": "억", "label": "예산"},
                                   {"value": str(spec.get("page_limit", "-")), "unit": "쪽", "label": "본문 한도"},
                                   {"value": str(len(spec.get("toc", []))), "unit": "개", "label": "작성 목차"},
                                   {"value": str(qual), "unit": "점", "label": "협상 적격선", "note": f"기술 {tech}점의 {spec.get('qualify_pct') or 85}%"}]},
        {"type": "kv", "rows": kv},
        {"type": "callout", "title": "RFP 판본", "text": rfp.get("version", "-")}]})
    # 2. 판본 비교(있을 때)
    if diff:
        rows = [[c["key"], str(c["old"]), str(c["new"])] for c in diff.get("detected_changes", [])]
        rows += [[f"배점: {e['item']}", str(e["old"] or "-"), str(e["new"] or "-")] for e in diff.get("eval_changes", [])][:14]
        P.append({"stitle": "초안 대비 변경", "chlabel": "① 분석", "heading": f"공고 전 초안 → 최종 RFP 변경 (핵심 변경 {diff.get('hot_count', 0)}곳)", "icon": "Δ", "blocks": [
            {"type": "table", "head": ["항목", "초안", "최종"], "rows": rows or [["-", "-", "변경 없음"]], "widths": ["40%", "30%", "30%"]},
            {"type": "callout", "title": "조치", "text": "초안 기준으로 쓴 문장은 점검기의 '수치 불일치·금지 표현'으로 자동 검출됩니다."}]})
    # 3. 규정·위험
    risk_rows = [["🔴" if i < 2 else "🟡", r] for i, r in enumerate(spec.get("risks", []))]
    jb = spec.get("joint_bid") or {}
    P.append({"stitle": "자격·규정 위험", "chlabel": "① 분석", "heading": "제출 전 반드시 확인할 것", "icon": "!", "blocks": [
        {"type": "table", "head": ["등급", "내용"], "rows": risk_rows or [["-", "[작성]"]], "widths": ["8%", "92%"], "center": [0]},
        {"type": "kv", "rows": [["공동수급", ("허용" if jb.get("allowed") else "확인 필요") + (f" · {jb.get('max_members')}개사 이하 · 지분 {jb.get('min_share_pct')}%↑" if jb.get("allowed") else ""), "금지 표현", " / ".join(f["why"].split("—")[0].strip() for f in spec.get("forbid", [])) or "-"]]},
        {"type": "headbar", "text": "발주기관 질의 후보"},
        {"type": "bullets", "items": plan.get("questions") or ["[작성] RFP 안의 모순·미확정 사항"]}]})
    # 4. 승부 메시지 + 배점 공략
    ans = plan.get("answers", {})
    P.append({"stitle": "승부 메시지와 배점 공략", "chlabel": "② 전략", "heading": "제안의 특징과 장점", "icon": "■", "blocks": [
        {"type": "cards", "cols": max(1, len(plan.get("win_themes") or [1, 2, 3])), "items": plan.get("win_themes") or [{"title": "[작성] 승부 메시지"}] * 3},
        {"type": "table", "title": "배점표 심사기준 → 우리의 답", "head": ["평가 항목", "배점", "심사기준", "우리의 답", "절"],
         "rows": [[e["item"], str(e["points"]), " / ".join(e.get("criteria", []))[:70], ans.get(e["item"], "[작성]"), "·".join(e.get("sections", [])) or "-"] for e in spec.get("eval", [])],
         "widths": ["15%", "6%", "32%", "36%", "11%"], "center": [1, 4]}]})
    # 5. 쪽수 배분
    titles = {t["id"]: t["title"] for t in spec["toc"]}
    pts = {}
    for e in spec.get("eval", []):
        for s in e.get("sections", []):
            pts.setdefault(s, []).append(f"{e['item']} {e['points']}")
    P.append({"stitle": "목차·쪽수 배분", "chlabel": "② 전략", "heading": "배점 비례 쪽수 배분", "icon": "▤", "blocks": [
        {"type": "lead", "text": f"내용 **{sum(alloc.values())}쪽** + 표지·목차·장 표지 {2 + nch}쪽 = **{total}쪽 / 한도 {spec.get('page_limit', '-')}쪽**"},
        {"type": "table", "head": ["절", "제목", "쪽", "공략 배점", "패턴"], "rows": [[k, titles.get(k, ""), str(v), ", ".join(pts.get(k, [])) or "-", scaffold.pick(titles.get(k, "")).get("id")] for k, v in alloc.items()],
         "widths": ["7%", "38%", "6%", "35%", "14%"], "center": [0, 2]}]})
    # 5-1. 가격 시나리오(협상에 의한 계약, 80% 이상 입찰 산식) — 플레이북 1
    price = next((e for e in spec.get("eval", []) if "가격" in e["item"]), None)
    m = re.search(r"([\d,]+)\s*천원", rfp.get("budget") or "")
    if price and m:
        budget = int(m.group(1).replace(",", ""))
        est = int(rfp.get("est_k") or round(budget / 1.1))  # 추정가격(부가세 제외) — 공고값이 있으면 그것을 쓴다
        pts = price["points"]
        rows = []
        for own in (80, 85, 88, 90, 93, 95):
            cells = [f"{own}% ({est * own // 100:,}천원)"]
            for low in (80, 85, 90):
                lowv = max(low, 70)
                cells.append("원문 확인" if own < 80 else f"{pts * min(1, lowv / own):.2f}")
            rows.append(cells)
        P.append({"stitle": "가격 시나리오", "chlabel": "② 전략", "heading": f"입찰률별 가격 평점(배점 {pts}점)", "icon": "₩", "blocks": [
            {"type": "lead", "text": f"추정가격 **{est:,}천원**(예산 {budget:,}천원 ÷ 1.1) 기준. 평점 = 배점 × (최저입찰가 ÷ 자사 입찰가)"},
            {"type": "table", "head": ["자사 입찰률", "최저가 80%일 때", "최저가 85%일 때", "최저가 90%일 때"], "rows": rows, "center": [1, 2, 3]},
            {"type": "callout", "title": "판단", "text": f"기술 1점 = 가격 약 {100 / pts:.0f}%p 입찰률 차이에 해당(배점 {pts}점 기준). 기술 협상적격선(85%)을 먼저 확보하고, 가격은 최저가 예상 구간에 맞춰 결정합니다. 80% 미만 산식은 계약예규 원문으로 확인."}]})
    # 6. 아이디어 + 영역 골격
    blocks = [{"type": "table", "head": ["#", "아이디어", "공략 배점", "상태"], "rows": [[str(i + 1), x["idea"], x.get("target", ""), x.get("status", "후보")] for i, x in enumerate(plan.get("ideas", []))] or [["-", "[작성]", "", ""]],
               "widths": ["5%", "63%", "22%", "10%"], "center": [0, 3]}]
    if plan.get("area_topics"):
        blocks.append({"type": "table", "title": "프로그램 골격", "head": ["영역", "주제 A", "주제 B"], "rows": plan["area_topics"], "widths": ["22%", "39%", "39%"]})
    P.append({"stitle": "전략 아이디어판", "chlabel": "② 전략", "heading": "차별화 아이디어", "icon": "💡", "blocks": blocks})
    # 7. 다음 단계
    P.append({"stitle": "다음 단계", "chlabel": "승인 요청", "heading": "승인하면 골격 생성 → 장별 집필", "icon": "✓", "blocks": [
        {"type": "process", "steps": [{"title": "① 목차·전략", "body": "이 패키지 승인"}, {"title": "② 골격·집필", "body": "패턴 골격 → 장별 승인"}, {"title": "③ 디자인", "body": "이미지·요약서·발표"}, {"title": "제출", "body": "점검 90점↑·높음 0건"}]},
        {"type": "table", "title": "필요 자료", "head": ["자료", "용도", "없으면"], "rows": plan.get("needs") or [["회사 라이브러리", "Ⅰ장·인력", "[확인] 표시"]], "widths": ["38%", "27%", "35%"]}]})
    meta = {"title": rfp.get("title", "").split("-")[0].strip() or "제안서", "subtitle": "1차 승인 패키지 · 분석·전략·쪽수 배분", "client": rfp.get("client", ""),
            "bidder": plan.get("bidder", "제안서 스튜디오"), "date": plan.get("date", ""), "short": (rfp.get("title", "") + " · 1차 승인 패키지")[:60], "cover_label": "1차 승인 패키지"}
    return {"meta": meta, "chapters": [], "summary": P}


def main(run, theme="trust"):
    run = Path(run)
    spec = json.loads((run / "spec.json").read_text(encoding="utf-8"))
    plan = json.loads((run / "plan.json").read_text(encoding="utf-8")) if (run / "plan.json").exists() else {}
    alloc = json.loads((run / "alloc.json").read_text(encoding="utf-8")) if (run / "alloc.json").exists() else None
    diff = json.loads((run / "rfp_diff.json").read_text(encoding="utf-8")) if (run / "rfp_diff.json").exists() else None
    doc = build(spec, plan, alloc, diff)
    html, _ = render.render_html(doc, "summary", theme)
    hp = run / "1차승인패키지.html"
    hp.write_text(html, encoding="utf-8")
    return render.to_pdf(hp, hp.with_suffix(".pdf"), run / "shots_gate1", 9)


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    opt = dict(zip(a[1::2], a[2::2]))
    print(main(a[0], opt.get("--theme", "trust")))
