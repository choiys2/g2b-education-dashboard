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
            "개조식: ■ 가. 소제목 → ○ 주장 한 줄 → - 근거·방법(~함/~임). 한 쪽=한 주장, 첫 블록 lead 는 자연스러운 설명글 2~3문장 + 증거(표·수치·도식). "
            "표준안 ver2 도식 fig 를 먼저 쓴다: {type:'fig',fig:종류,text:'한 줄에 하나, 칸은 | '}. 관계로 고름 — 선발 funnel(단계|숫자|설명), 비중 donut(항목|값|설명), 시간 ratio(활동|값), 크기 bars(이름|값|표시), 전후 dumbbell(항목|이전|이후), 수준 stairs(단계|재는 방법|목표), 긴 순서 serpent(단계|시기|묶음번호), 개선 loop4(이름|일|걸리는 시간, 4줄), 위험 riskmap(위험|가능성1~4|영향1~4), 보고 timeline(이름|때|내용|내용), 일정 gantt(작업|YYYY-MM-DD|YYYY-MM-DD|기한), 겹치는 날 calendar(이름|시작일|끝일|1줄·2줄|색), 시간표 timetable(# 1일차|2일차 / 시각|09|10… / 날번호|시작칸|칸수|제목|설명|색), 동시 진행 dayline(줄 이름|9|13:30|할 일|색). 색은 진한색·하늘색·파랑·청록·회색·연한색. 값은 근거가 있을 때만, 앞 쪽과 다른 종류. "
            "그 밖의 도식은 cycle·hub·roadmap·pyramid·venn·funnel·bars·donut 중 내용에 맞는 것을 한 쪽 1~2개, 같은 도식 연속 금지, bars·donut 은 실제 값만. "
            "수주작 문법: 도식 = 제목(핵심어만 강조) → 전제 띠 → 본체(강조 카드 1개) → 결론 띠 한 문장. 도식 쪽과 글·표 쪽을 번갈아. 본문 핵심 구는 __밑줄 굵게__. "
            "논리 사슬: 현황 데이터 → 문제 3개 → 핵심 요소 → 전략 3개 → 차별성 → 실행. 앞의 문제·전략이 뒤의 KPI·관리에 다시 나와야 함. "
            "통계·정책 인용엔 ※ 출처(기관·문서·연도). 아직 없는 수치는 '계획/목표'로 쓰고 결과처럼 쓰지 않음. 사업 규모 수치는 RFP 기준값 하나로 통일. "
            "관리 장치: 위험(영역×책임자×사전점검-실시간대응-사후보고, 체크리스트), 품질(PDCA·교차검증·변경관리), 성과(사전-사후 같은 문항·만족도·3개월 후 현업적용·KPI표·환류), "
            "강사(리더강사·사전 워크숍·예비 강사풀·교체 기준·범죄경력 조회), 운영(D-14/7/1 안내·당일 타임라인·출결 이중 확인). 큰 표 아래 '표 해설' 1줄, 절마다 핵심 한 줄. "
            "사람이 쓴 제안서처럼: 표가 주인공(회사 kv표·연혁표·재무표(단위)·실적표·이력표), 표 아래 명사형 한 줄 정리(summary 블록), 근거·기준·한계는 ※ note 블록, "
            "제목은 평범하게(슬로건형 금지), 수업안은 학생에게 던질 질문을 따옴표로·발표 틀 제공, 숫자는 원자료 단위 그대로. "
            "금지: 영문 라벨(Win Theme·Key Point·STRATEGY·STEP), 이모지, '단순 ~이 아닌', '~를 넘어', 혁신적·획기적·극대화·시너지, 굵게 남발, 매 쪽 같은 레이아웃. "
            "독서 스타일(사람 제작 기준본 학습): 절 첫머리만 lead(~하겠습니다 약속 1~2문장), 이후 쪽은 tagbar(연두 주장 띠: [태그] 평가위원이 채점표에 옮겨 적을 한 문장, 고객 이익 먼저·경쟁사가 못 하는 말)로 시작해 아래 • 근거 2~3줄(수치·고유명사로 꽉 찬 긴 문장). "
            "문장 끝은 명사형·수치(운영·확보·80회)를 섞고 '~함'만 반복하지 않음. 프로그램 이름은 '주제 - 부제'(예: 같은 책, 다른 시선 - 이야기로 나를 말하다), 교안은 lesson2(▶열기·▶자료 비교·▶모둠 토론·▶발표 + 학생 질문 따옴표). "
            "영역 구분은 areapill, 강사진은 people(이름·직함·사진), 설문지·서식은 form(example:true), 운영 화면은 shots(캡션에 무엇을 보여주는지), 프로그램 목록은 numlist. 핵심 문장 한두 개는 !!노란 강조!!. "
            "최대 배점 항목에 분량 30~40% 집중, 실물 근거(사진·화면·서식) 쪽 30% 이상, 쪽 아래를 비우지 않음.")


def skill_rules():
    """제안서 표준 스킬의 글쓰기·쪽 짜임·점검 규칙을 그대로 가져온다(스킬을 고치면 다시 빌드하면 된다)."""
    ref = HERE.parent / ".claude" / "skills" / "visang-proposal-standard" / "references"
    w = (ref / "writing.md").read_text(encoding="utf-8")
    part = {m.group(1).split("(")[0].strip(): m.group(2).strip() for m in re.finditer(r"^## (.+?)\n(.*?)(?=^## |\Z)", w, re.M | re.S)}
    out = [f"[{k}]\n{part[k]}" for k in ("한 쪽의 짜임", "글쓰기 일곱 가지", "쪽 머리의 설명글") if k in part]
    chk = (ref / "check.md").read_text(encoding="utf-8")
    out.append("[점검]\n" + "\n".join(l[:120] for l in chk.split("\n") if re.match(r"\d+\. ", l)))
    return "\n".join(out)[:7000]


def doc_css():
    t = (HERE / "templates" / "doc.html.j2").read_text(encoding="utf-8")
    css = t[t.index("<style>") + 7:t.index("</style>")]
    css = "\n".join(l for l in css.split("\n") if not (l.startswith(":root{ {%") or l.startswith("@page")))
    css = css.replace("html,body{background:#e9eaee}", ".root{background:transparent}").replace("body{font-family", ".root{font-family")
    css = css.replace("@media print{html,body{background:#fff}.pg{margin:0}}", "")
    return re.sub(r"(^|\n)\.slides ", r"\1.root.slides ", css)


def js(v):
    return json.dumps(v, ensure_ascii=False).replace("<", "\\u003c")


def _uri(path):
    import base64, mimetypes
    path = Path(path)
    if not path.is_file():
        return ""
    mt = mimetypes.guess_type(path.name)[0] or "image/png"
    return f"data:{mt};base64," + base64.b64encode(path.read_bytes()).decode()


def build(out, mascot=None, intel=None):
    """mascot: 캐릭터 이미지 경로(저장소에 넣지 않는 자산 — 실행 때만 경로로 받는다)."""
    s = (HERE / "artifact" / "app.html").read_text(encoding="utf-8")
    s = s.replace("/*@THEMES*/[]", js(json.loads((HERE / "themes.json").read_text(encoding="utf-8"))["themes"]))
    s = s.replace("/*@PATTERNS*/[]", js(json.loads((HERE / "patterns.json").read_text(encoding="utf-8"))["patterns"]))
    s = s.replace('/*@DOC_CSS*/""', js(doc_css()))
    s = s.replace('/*@PLAYBOOK*/""', js(PLAYBOOK))
    s = s.replace('/*@RULES*/""', js(skill_rules()))
    s = s.replace("/*@BAR*/{}", js(json.loads((HERE / "quality_bar.json").read_text(encoding="utf-8"))))
    logos = [u for u in (_uri(HERE / "assets" / "logo_visang.png"), _uri(HERE / "assets" / "logo_vivasam.jpg")) if u]
    s = s.replace("/*@LOGOS*/[]", js(logos))
    try:
        if intel:
            snap = json.loads(Path(intel).read_text(encoding="utf-8"))
        else:
            from proposal_studio.bid_intel import snapshot
            snap = snapshot(120)
    except Exception as e:  # noqa: BLE001
        print("입찰 데이터 없이 빌드:", type(e).__name__)
        snap = {"asof": "", "bids": []}
    s = s.replace("/*@INTEL*/{}", js(snap))
    s = s.replace("/*@OPSKIT*/", (HERE / "ops_kit.js").read_text(encoding="utf-8").replace("</script", "<\\/script"))
    try:
        import workflows
        off = next(w for w in workflows.WORKFLOWS if w["id"] == "off")
        steps = [{"name": ph["name"], "steps": [(re.sub(r"^[^:>?]+:", "", x.split("|")[0]).replace("?", "").strip() + (" 확인" if x.strip().startswith("?") else ""))
                                                for lane in ph["lanes"] for x in lane.split(" > ")]} for ph in off["phases"]]
    except Exception as e:  # noqa: BLE001
        print("오프라인 업무 흐름 없이 빌드:", type(e).__name__)
        steps = []
    s = s.replace("/*@OFFLINE*/[]", js(steps))
    s = s.replace("/*@ICONS*/{}", js(json.loads((HERE / "assets" / "icons.json").read_text(encoding="utf-8"))["icons"]))
    s = s.replace("/*@DIAGRAMS*/", ((HERE / "std" / "figs.js").read_text(encoding="utf-8") + (HERE / "diagrams.js").read_text(encoding="utf-8")).replace("</script", "<\\/script"))
    names = [("cover", "표지"), ("divider", "장 나눔 쪽"), ("p1", "선발과 비교"), ("p2", "순서와 개선"), ("p3", "조직과 일정"), ("p4", "위험과 공간"), ("p5", "단계와 표"), ("p6", "판단과 약속"), ("p7", "추가 제안")]
    s = s.replace("/*@COMPANY*/{}", js(json.loads((HERE / "std" / "company.json").read_text(encoding="utf-8"))))
    s = s.replace("/*@STDPAGES*/[]", js([{"name": n, "src": _uri(HERE / "assets" / "std" / f"{k}.jpg")} for k, n in names]))
    from proposal_studio.std import theme as TH
    from proposal_studio.std import dio as DI, dio_samples as DS
    s = s.replace("/*@DIO*/{}", js({"rel": DI.REL, "list": [{"id": k, "name": n, "rel": r, "src": _uri(HERE / "assets" / "std" / "dio" / f"{k}.jpg")} for k, n, r, _ in DS.S]}))
    from proposal_studio.std import iso_types as IT, fig_plan as FP
    s = s.replace("/*@ISO*/{}", js({"groups": IT.GROUP, "words": json.loads((HERE / "std" / "fig_words.json").read_text(encoding="utf-8")), "light": sorted(FP.LIGHT), "list": [{"id": m["id"], "name": m["name"], "g": m["g"], "kw": m["kw"], "lo": m["lo"], "hi": m["hi"], "v": m["v"], "src": _uri(HERE / "assets" / "std" / "iso" / f"{m['id']}.webp")} for m in IT.T.values()]}))
    look = HERE / "assets" / "std" / "look"
    s = s.replace("/*@STDLOOK*/{}", js({"themes": [{"id": k, "name": v["name"], "from": v["src"], "src": _uri(look / f"th_{k}.jpg")} for k, v in TH.THEMES.items()],
                                        "covers": [{"id": k, "name": v, "src": _uri(look / f"cv_{k}.jpg")} for k, v in TH.COVERS.items() if (look / f"cv_{k}.jpg").exists()]}))
    s = s.replace('/*@MASCOT*/""', js(_uri(mascot) if mascot else ""))
    # 게시 서버는 온전한 HTML 문서만 받는다
    s = ('<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
         '<style>:root{color-scheme:light;box-sizing:border-box;padding-top:env(safe-area-inset-top,0px);padding-bottom:env(safe-area-inset-bottom,0px)}'
         'html{scroll-padding-top:env(safe-area-inset-top,0px)}body{margin:0;padding:0;font:14px -apple-system,BlinkMacSystemFont,sans-serif;background:#fff;color:#000}'
         'img{max-width:100%}[hidden]:not([hidden=until-found i]){display:none!important}</style></head><body>\n') + s
    Path(out).write_text(s, encoding="utf-8")
    return len(s)


if __name__ == "__main__":
    print(build(sys.argv[1] if len(sys.argv) > 1 else "proposal_studio_app.html", sys.argv[2] if len(sys.argv) > 2 else None), "bytes")
