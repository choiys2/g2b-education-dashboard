#!/usr/bin/env python3
"""아티팩트(제안서 스튜디오 웹 앱) 빌드: artifact/app.html 에 테마·절 패턴·문서 CSS·플레이북 요약을 주입.

  python -m proposal_studio.build_artifact <출력 html>

테마(themes.json)·패턴(patterns.json)·문서 디자인(templates/doc.html.j2)을 바꾸면 이 스크립트로 다시 빌드해 같은 URL 로 재게시한다.
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).parent

PLAYBOOK = ("공공 입찰 제안서. 누락=해당 항목 최하점, 모호표현(~할 수 있다·가능하다·고려 중)=불가능 간주, 기술점수 85% 미만 탈락. "
            "개조식: ■ 가. 소제목 → ○ 주장 한 줄 → - 근거·방법(~함/~임). 한 쪽=한 주장(lead) + 증거(표·수치·도식). "
            "논리 사슬: 현황 데이터 → 문제 3개 → 핵심 요소 → 전략 3개 → 차별성 → 실행. 앞의 문제·전략이 뒤의 KPI·관리에 다시 나와야 함. "
            "통계·정책 인용엔 ※ 출처(기관·문서·연도). 아직 없는 수치는 '계획/목표'로 쓰고 결과처럼 쓰지 않음. 사업 규모 수치는 RFP 기준값 하나로 통일. "
            "관리 장치: 위험(영역×책임자×사전점검-실시간대응-사후보고, 체크리스트), 품질(PDCA·교차검증·변경관리), 성과(사전-사후 같은 문항·만족도·3개월 후 현업적용·KPI표·환류), "
            "강사(리더강사·사전 워크숍·예비 강사풀·교체 기준·범죄경력 조회), 운영(D-14/7/1 안내·당일 타임라인·출결 이중 확인). 큰 표 아래 '표 해설' 1줄, 절마다 Key Point 1개.")


def doc_css():
    t = (HERE / "templates" / "doc.html.j2").read_text(encoding="utf-8")
    css = t[t.index("<style>") + 7:t.index("</style>")]
    css = "\n".join(l for l in css.split("\n") if not (l.startswith(":root{ {%") or l.startswith("@page")))
    css = css.replace("html,body{background:#e9eaee}", ".root{background:transparent}").replace("body{font-family", ".root{font-family")
    css = css.replace("@media print{html,body{background:#fff}.pg{margin:0}}", "")
    return re.sub(r"(^|\n)\.slides ", r"\1.root.slides ", css)


def js(v):
    return json.dumps(v, ensure_ascii=False).replace("<", "\\u003c")


def build(out):
    s = (HERE / "artifact" / "app.html").read_text(encoding="utf-8")
    s = s.replace("/*@THEMES*/[]", js(json.loads((HERE / "themes.json").read_text(encoding="utf-8"))["themes"]))
    s = s.replace("/*@PATTERNS*/[]", js(json.loads((HERE / "patterns.json").read_text(encoding="utf-8"))["patterns"]))
    s = s.replace('/*@DOC_CSS*/""', js(doc_css()))
    s = s.replace('/*@PLAYBOOK*/""', js(PLAYBOOK))
    Path(out).write_text(s, encoding="utf-8")
    return len(s)


if __name__ == "__main__":
    print(build(sys.argv[1] if len(sys.argv) > 1 else "proposal_studio_app.html"), "bytes")
