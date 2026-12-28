#!/usr/bin/env python3
"""스튜디오 화면 시험에 쓰는 가상 자료를 만든다. 모든 이름·금액·기관은 지어낸 것이다.
  python3 proposal_studio/tests/make_fixtures.py <폴더>
"""
import base64
import json
import sys
from pathlib import Path

TOC = [("1.1", "사업의 이해", ["추진 배경"]), ("1.2", "추진 목표 및 전략", ["추진 목표"]), ("2.1", "일반 현황 및 주요 연혁", ["연혁"]), ("2.2", "유사 사업 수행 실적", ["수행 실적"]),
       ("3.1", "연수 과정 설계", ["과정 설계"]), ("3.2", "강사 선정 및 관리", ["강사"]), ("3.3", "학교 모집 및 현장 운영", ["운영"]), ("3.4", "안전 및 개인정보 관리", ["안전"]),
       ("4.1", "추진 일정", ["일정"]), ("4.2", "조직 및 인력", ["인력"]), ("4.3", "품질 및 성과 관리", ["성과"]), ("4.4", "결과 보고 및 환류", ["환류"])]


def spec(limit=40):
    ev = [("정성", "사업 이해도", 15, ["1.1", "1.2"]), ("정성", "과정 설계", 25, ["3.1"]), ("정성", "운영 방안", 20, ["3.2", "3.3", "3.4"]), ("정성", "추진 관리", 10, ["4.1", "4.2", "4.3", "4.4"]),
          ("정량", "수행 실적", 10, ["2.1", "2.2"]), ("가격", "가격평가", 20, [])]
    return {"rfp": {"title": "가온시 교원 독서 연수 위탁 운영", "client": "가온교육청(가상)", "budget": "200,000천원", "period": "2027. 3. ~ 2027. 12.", "due": "2027. 2. 26.", "version": "본공고"},
            "page_limit": limit, "vague_banned": True, "presentation": "15분", "qualify_pct": 85,
            "chapters": [{"no": n, "title": t} for n, t in zip("ⅠⅡⅢⅣ", ["사업 개요", "일반 현황", "수행 계획", "관리 계획"])],
            "toc": [{"id": i, "title": t, "must": m} for i, t, m in TOC],
            "eval": [{"group": g, "item": n, "points": p, "criteria": [f"{n}의 구체성"], "sections": s} for g, n, p, s in ev],
            "must": [{"id": "M1", "text": "사전 진단을 할 것", "keywords": ["진단"], "sections": ["3.1"]}, {"id": "M2", "text": "강사를 권역별로 배치할 것", "keywords": ["권역"], "sections": ["3.2"]}],
            "numbers": [{"label": "참여 학교", "value": 80, "unit": "개교", "pattern": "총\\s*(\\d[\\d,]*)\\s*개교"}],
            "forbid": [{"pattern": "하도급", "why": "하도급을 할 수 없음"}], "joint_bid": {"allowed": False}, "risks": ["제출 서류 원본 확인", "마감 당일 접수 혼잡"]}


PLAN = {"one_liner": "**학교 80곳**을 찾아가는 **독서 수업** 연수", "win_themes": [{"icon": "", "tag": f"공략 {t}(20점)", "title": t, "body": f"{t}을 권역마다 같은 기준으로 운영함"} for t in ("지역 균형 배정", "학교별 사전 진단", "강사 예비 배치")],
        "answers": {"사업 이해도": "학교 80곳을 네 권역으로 나눔", "과정 설계": "학교마다 진단 뒤 주제를 정함", "운영 방안": "학교마다 담당자 1명", "추진 관리": "달마다 보고", "수행 실적": "공개 자료 기준"},
        "ideas": [{"idea": "사전 진단표", "target": "과정 설계", "status": "후보"}, {"idea": "예비 강사", "target": "운영 방안", "status": "채택"}],
        "questions": [{"text": "**학교 수** 변동 여부", "sub": "→ 권역별 조정"}], "areas": ["읽기 수업", "토론 수업"], "area_topics": [["읽기 수업", "그림책", "신문"]], "flow": [{"title": "진단", "body": "설문"}, {"title": "운영", "body": "방문"}]}
LIB = {"key": "visang", "name": "가상 연수 회사", "ceo": "", "founded": "2001", "address": "가온시", "biz": "교원 연수", "credit_grade": "", "projects": [["사업명", "기간", "발주기관", "금액(천원)"], ["가상 연수", "2026", "가상 기관", "10,000"]], "staff_rows": []}


def rfp():
    head = "가온시 교원 독서 연수 위탁 운영 제안요청서(가상 시험 자료)\n총 40 페이지 이내로 작성한다. 공동수급은 불허하며 하도급은 금지한다. 배점한도의 85% 이상인 자를 협상적격자로 한다.\n"
    return head + "".join(f"{i} {t}\n{'·'.join(m)}을 구체적으로 적는다. 참여 학교는 총 80개교이며 학교마다 2회 운영한다. 권역별 강사를 두고 사전 진단을 한다.\n" for i, t, m in TOC) * 3


def short_store():
    """쪽수 한도 5쪽인 짧은 계획서: 9쪽이 이미 쓰여 있고 [확인] 자리와 절 미지정 요구가 있다."""
    sp = spec(5)
    sp["toc"] = [{"id": i, "title": t, "must": []} for i, t in (("1.1", "연구 배경"), ("1.2", "연구 방법"), ("1.3", "추진 일정"))]
    sp["eval"] = [{"group": "정성", "item": "연구 계획 — 타당성", "points": 100, "criteria": [], "sections": ["1.1", "1.2", "1.3"]}]
    sp["must"] = [{"id": "M1", "text": "연구 윤리 준수", "keywords": ["윤리서약"], "sections": []}]
    sp.update(numbers=[], forbid=[], chapters=[{"no": "Ⅰ", "title": "연구 계획"}])
    def page(s, k):
        own = f"{s}절 {k}번째 쪽은 조사 {k * 7}회와 면담 {k * 3}명을 다룸"
        return {"heading": f"세부 계획 {s}-{k}", "eval": "연구 계획 — 타당성(100점)", "blocks": [{"type": "lead", "text": own}, {"type": "bullets", "items": [f"자료 {k * 11}건 수집", ("[확인] 책임자 경력" if s == "1.1" else "[확인] 장비 보유 수") if k == 1 else f"분석 {k * 5}일"]}, {"type": "table", "head": ["구분", "내용"], "rows": [[f"과제 {k}", f"{k * 9}회"]]}]}
    st = {"projects/sp": {"id": "sp", "title": "가상 연구 계획", "theme": "brand", "updated": "2027-01-01", "chapters": [{"no": "Ⅰ", "title": "연구 계획", "sections": ["1.1", "1.2", "1.3"]}]},
          "projects/sp/data/rfp": {"name": "가상.txt", "text": rfp(), "at": "2027-01-01"}, "projects/sp/data/spec": {"spec": sp}, "projects/sp/data/plan": {"plan": {**PLAN, "approved": True}}}
    for s in ("1.1", "1.2", "1.3"):
        st[f"projects/sp/sections/{s}"] = {"id": s, "title": {"1.1": "연구 배경", "1.2": "연구 방법", "1.3": "추진 일정"}[s], "status": "초안", "pages": [page(s, k) for k in (1, 2, 3)]}
    return st


def main(out):
    o = Path(out); (o / "keris_final").mkdir(parents=True, exist_ok=True); (o / "library").mkdir(exist_ok=True)
    w = lambda p, v: (o / p).write_text(v if isinstance(v, str) else json.dumps(v, ensure_ascii=False), encoding="utf-8")
    w("keris_final/spec.json", spec()); w("keris_final/plan.json", PLAN); w("keris_final/rfp.txt", rfp()); w("library/비상교육.json", LIB); w("store.json", short_store())
    from PIL import Image
    Image.new("RGB", (640, 420), "#88aacc").save(o / "own.jpg")
    src = "data:image/jpeg;base64," + base64.b64encode((o / "own.jpg").read_bytes()).decode()
    ph = {"q": "수업", "title": "가상 사진", "creator": "Kim", "license": "CC BY 4.0", "source": "https://example.org/a"}
    w("pack.json", {"kind": "studio-photos", "photos": [{**ph, "data": src}, {**ph, "data": "javascript:alert(1)"}]})


if __name__ == "__main__":
    main(sys.argv[1])
