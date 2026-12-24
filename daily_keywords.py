#!/usr/bin/env python3
"""오늘의 키워드 — 일반 사용자(CP) '오늘의 소식'용 데이터 만들기 (규칙 기반, 비용 0, 외부 AI 없음).

공개 자료만 쓴다(교육 뉴스 태그·교육청 공개 게시·공고·경쟁 연수원 공개 강좌·교원단체 기사).
내부 자료(매출·영업·주간보고)는 읽지 않는다. 화면에는 출처·수집 방식을 적지 않고 기준일·건수·원문 링크만 낸다.

결과(dict): {asof, groups:[{id,name,color,items:[{k,w,p,nw,t,u,d}]}]}
  k=키워드, w=최근 7일 언급 건수, p=그 앞 7일 건수, nw=새로 뜸(앞 30일 없음), t=대표 제목, u=https 원문, d=대표 날짜

사용: python daily_keywords.py [출력.json]
"""
import glob
import json
import re
import sys
from collections import defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path

HIST = Path("history")
WIN = 7          # 최근 구간(일)
LOOK = 37        # 읽는 기간(일): 최근 7 + 앞 7 + 새로 뜸 판정 30
TOP_PER_GROUP = 10
MIN_W = 1

GROUPS = [
    ("policy", "정책·이슈", "#4f8cff"),
    ("office", "교육청 현장", "#10b981"),
    ("order", "조달·발주", "#ff7a4d"),
    ("market", "경쟁·시장", "#a974c2"),
    ("teacher", "교원 단체", "#00b7e6"),
]

# 읽기 쉬운 구(句) 사전: (표시 문구, 정규식). 소스 제목·본문에서 찾는다.
LEX = [
    ("AI 디지털교과서", r"AI\s?디지털\s?교과서|AIDT|AI\s?교과서"),
    ("수능·입시", r"수능|모의평가|대입|입시|논술"),
    ("AI 부정행위 대책", r"AI\s?부정|부정행위"),
    ("개정 교육과정", r"개정\s?교육과정|2022\s?개정|교육과정"),
    ("고교학점제", r"학점제"),
    ("늘봄학교", r"늘봄|돌봄|방과후"),
    ("교권 보호", r"교권|교원\s?보호|악성\s?민원|교육활동\s?보호"),
    ("학교폭력", r"학교\s?폭력|학폭"),
    ("AI 교육", r"인공지능|생성형|AI\s?(교육|활용|역량|리터러시)|AI"),
    ("디지털 교육", r"디지털|에듀테크|스마트|하이러닝|이러닝"),
    ("진로·진학", r"진로|진학|직업\s?교육"),
    ("기초학력", r"기초\s?학력|문해력|난독|학습\s?결손"),
    ("특수·통합교육", r"특수\s?교육|통합\s?교육|장애|배움이\s?느린"),
    ("학생 마음건강", r"마음|정서|상담|위기\s?학생|자살|우울|웰니스"),
    ("안전·재난", r"안전|재난|화재|감염"),
    ("독서·인문", r"독서|인문|도서관|책"),
    ("다문화·국제", r"다문화|국제|해외|글로벌|유학생"),
    ("체육·예술", r"체육|예술|음악|미술|문화예술"),
    ("과학·수학", r"과학|수학|STEAM|메이커"),
    ("민주시민·역사", r"민주시민|역사|인권|평화|통일"),
    ("학부모·가정", r"학부모|가정|돌봄\s?교실"),
    ("교육 예산·재정", r"예산|교부금|재정|추경"),
    ("교원 인사·정원", r"교원\s?(수급|정원|임용|인사)|임용|정원|명예퇴직"),
    ("교원 연수", r"교원\s?(연수|역량)|직무\s?연수|연수\s?(과정|프로그램|지원)|원격\s?연수|연수원"),
    ("역량 강화 교육", r"역량\s?강화|컨설팅|리더십"),
    ("연수 콘텐츠 개발", r"콘텐츠\s?(개발|제작)|영상\s?(제작|개발)|교육\s?콘텐츠"),
    ("원격·온라인 교육", r"원격|온라인|비대면|화상"),
    ("법정 의무교육", r"법정|의무\s?교육|필수\s?연수|안전\s?연수"),
    ("교재·교과서", r"교재|교과서|발행|검정"),
    ("통학·급식·시설", r"통학|급식|시설|공사|리모델링|냉난방|석면"),
    ("학교 정보화", r"정보화|네트워크|무선망|인프라|PC|노트북|태블릿|기기"),
    ("위탁·운영 대행", r"위탁|운영\s?대행|사업\s?대행"),
    ("컨소시엄·협약", r"컨소시엄|협약|MOU|업무\s?협약|협력"),
    ("공모·선정", r"공모|선정|지정|시범\s?학교|선도\s?학교|연구\s?학교"),
    ("자격·학위", r"자격|학위|학점|인증"),
    ("신규 강좌", r"신규|신설|개설|오픈|출시"),
    ("할인·이벤트", r"할인|이벤트|특가|프로모션|혜택"),
    ("직무연수", r"직무\s?연수"),
    ("교사 연구회", r"연구회|학습\s?공동체|동아리|모임|협의회"),
    ("수업 혁신", r"수업\s?(혁신|나눔|설계|개선)|프로젝트\s?수업|하브루타|거꾸로"),
    ("평가·기록", r"평가|생활기록|학생부|성취도|IB"),
    ("바이브 코딩·앱 제작", r"바이브|코딩|앱\s?제작|앱\s?개발|프롬프트"),
]
LEX_RX = [(k, re.compile(v, re.I)) for k, v in LEX]

# 너무 뭉뚱그리는 'AI' 단독 패턴은 AI 교육보다 뒤에 두고, 더 구체적인 구가 이미 잡히면 건너뛴다.
SPECIFIC_FIRST = {"AI 교육": {"AI 디지털교과서", "AI 부정행위 대책"}}

# 조달·발주는 연수·교육 수요와 관련된 제목만 본다(통학버스·급식·시설 등 학교 일상 발주는 제외).
ORDER_KEEP = re.compile(r"연수|역량|교원|교직원|콘텐츠|원격|AI|인공지능|디지털|에듀테크|컨설팅|교육과정|직무|진로|독서|안전\s?교육|인성|리더십|강사|프로그램\s?운영")
ORDER_DROP = re.compile(r"통학|급식|공사|리모델링|냉난방|석면|청소|경비|임차|버스|구입|물품|식자재|집기|방과후학교\s?(강사|위탁)|온돌봄|돌봄")

JUNK = re.compile(r"^(교육|학교|교육청|사업|지원|운영|추진|개최|실시|확대)$")


def _d(s):
    try:
        return datetime.strptime(str(s)[:10], "%Y-%m-%d").date()
    except Exception:
        return None


def _jl(path):
    out = []
    p = Path(path)
    if not p.exists():
        return out
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            out.append(json.loads(line))
        except Exception:
            pass
    return out


def _js(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except Exception:
        return None


def _https(u):
    u = (u or "").strip()
    return u if u.startswith("https://") and len(u) < 600 else ""


def _clean(t):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", str(t or ""))).strip()[:120]


def collect(base="."):
    """소스별 항목 모으기: (그룹id, 날짜, 제목, 링크, 직접 키워드 목록)."""
    items = []
    b = Path(base)
    # 1) 정책·이슈: 조간 브리핑(최근 호) 기사 제목·태그, AI 일일 키워드
    for f in sorted(glob.glob(str(b / "briefings" / "20*.json")))[-40:]:
        j = _js(f) or {}
        day = _d(j.get("date"))
        for sec in j.get("sections") or []:
            for it in sec.get("items") or []:
                items.append(("policy", day, _clean(it.get("title")), "",
                              [_clean(x) for x in (it.get("tags") or []) if _clean(x)]))
    for r in _jl(b / HIST / "news_ai.jsonl")[-40:]:
        day = _d(r.get("date"))
        for kw in r.get("keywords") or []:
            items.append(("policy", day, _clean(kw), "", [_clean(kw)]))
    # 2) 교육청 현장: 교육청 공개 게시
    for r in _jl(b / HIST / "edu_office_signals.jsonl")[-4000:]:
        items.append(("office", _d(r.get("d")), _clean(r.get("t")), _https(r.get("u")), []))
    # 3) 조달·발주: 발주계획·입찰공고·계약
    for r in _jl(b / HIST / "order_plans.jsonl")[-3000:]:
        t = _clean(r.get("t"))
        if ORDER_KEEP.search(t) and not ORDER_DROP.search(t):
            items.append(("order", _d(r.get("d")), t, "", []))
    for r in _jl(b / HIST / "training_bids.jsonl")[-800:]:
        t = _clean(r.get("t"))
        if not ORDER_DROP.search(t):
            items.append(("order", _d(r.get("d")), t, _https(r.get("u")), []))
    # 4) 경쟁·시장: 경쟁 연수원 공개 강좌·행사, 협력 기관 기사
    for r in _jl(b / HIST / "competitor_new_courses.jsonl")[-300:]:
        items.append(("market", _d(r.get("first_seen")), _clean(r.get("title")), _https(r.get("url")), []))
    for r in _jl(b / HIST / "competitor_events.jsonl")[-200:]:
        items.append(("market", _d(r.get("first_seen")), _clean(r.get("title")), "", []))
    pn = _js(b / HIST / "partner_news.json") or {}
    for v in (pn.get("items") or {}).values():
        for a in (v or {}).get("items") or []:
            items.append(("market", _d(a.get("d")), _clean(a.get("t")), _https(a.get("u")), []))
    # 5) 교원 단체: 교원단체 관련 기사
    tg = _js(b / HIST / "teacher_group_news.json") or {}
    for v in (tg.get("orgs") or {}).values():
        for a in (v or {}).get("items") or []:
            items.append(("teacher", _d(a.get("d")), _clean(a.get("t")), _https(a.get("u")), []))
    return [x for x in items if x[1] and x[2]]


def phrases(title, direct):
    """한 항목에서 키워드 문구 뽑기: 직접 태그 + 사전 매칭(더 구체적인 구가 있으면 일반 구 생략)."""
    got = []
    for k in direct:
        if 2 <= len(k) <= 18 and not JUNK.match(k):
            got.append(k)
    hit = [k for k, rx in LEX_RX if rx.search(title)]
    for g, specifics in SPECIFIC_FIRST.items():
        if g in hit and specifics & set(hit):
            hit.remove(g)
    got.extend(hit)
    seen, out = set(), []
    for k in got:
        key = k.replace(" ", "")
        if key not in seen:
            seen.add(key)
            out.append(k)
    return out[:4]


def build(base=".", today=None):
    today = today or date.today()
    items = collect(base)
    cutoff = today - timedelta(days=LOOK)
    items = [x for x in items if cutoff < x[1] <= today]
    # 가장 최근 자료 날짜를 기준일로(수집이 하루 늦어도 화면이 비지 않게)
    asof = max((x[1] for x in items), default=today)
    cur0 = asof - timedelta(days=WIN - 1)
    prv0 = cur0 - timedelta(days=WIN)
    stat = defaultdict(lambda: {"w": 0, "p": 0, "old": 0, "t": "", "u": "", "d": None, "ts": None})
    for gid, day, title, url, direct in items:
        if day > asof:
            continue
        for k in phrases(title, direct):
            s = stat[(gid, k)]
            if day >= cur0:
                s["w"] += 1
                better = (day, bool(url)) > ((s["d"] or date.min), bool(s["u"]))
                if better and not JUNK.match(title):
                    s["t"], s["u"], s["d"] = title, url, day
            elif day >= prv0:
                s["p"] += 1
            else:
                s["old"] += 1
    groups = []
    for gid, name, color in GROUPS:
        rows = []
        for (g, k), s in stat.items():
            if g != gid or s["w"] < MIN_W:
                continue
            rows.append({
                "k": k, "w": s["w"], "p": s["p"],
                "nw": bool(s["p"] == 0 and s["old"] == 0),
                "t": s["t"], "u": s["u"], "d": s["d"].isoformat() if s["d"] else "",
            })
        rows.sort(key=lambda r: (-r["w"], -(r["w"] - r["p"]), r["k"]))
        groups.append({"id": gid, "name": name, "color": color, "items": rows[:TOP_PER_GROUP]})
    return {"asof": asof.isoformat(), "groups": groups}


if __name__ == "__main__":
    out = build()
    txt = json.dumps(out, ensure_ascii=False, indent=1)
    if len(sys.argv) > 1:
        Path(sys.argv[1]).write_text(txt, encoding="utf-8")
    for g in out["groups"]:
        print(g["name"], len(g["items"]), [(r["k"], r["w"], r["p"], "N" if r["nw"] else "") for r in g["items"][:6]])
