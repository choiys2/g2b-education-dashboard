"""교사 블로거 발굴(사용자 지시 2026-12-14): 17개 시도 × 초·중·고 교사 블로그를 매일 쌓아
① 지역별 대표(활동량 큰) 블로거 = 바이럴 후보, ② '찐 교사'(학생 중심 수업·학급 이야기, 협찬 글 적음)를 찾는다.

- 공개 블로그 검색 결과(제목·요약·블로그 이름·주소·날짜)만 쓴다. 본문·연락처·실명은 모으지 않는다.
- 팔로워 수는 검색 결과에 없으므로 '활동량(최근 60일 글 수) + 주제 폭'을 영향력 대리 지표로 쓴다(화면에 명시).
- 결과는 공개키 암호화(history/teacher_influencer.enc.json), 화면은 관리 › 교사 생태계에만(복호화는 빌드 때 STRATEGY_KEY).
- 호출: 하루 약 115회(검색 무료 한도 2.5만의 0.5%), 실행당 상한 NAVER_MAX_CALLS.
"""
import html
import json
import os
import re
import sys
import urllib.parse
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import naver_api

HERE = Path(__file__).resolve().parent
OUT = HERE / "history" / "teacher_influencer.enc.json"
KST = timezone(timedelta(hours=9))
E = html.escape

SIDO = ["서울", "부산", "대구", "인천", "광주", "대전", "울산", "세종", "경기", "강원",
        "충북", "충남", "전북", "전남", "경북", "경남", "제주"]
SIDO_RX = {s: re.compile(p) for s, p in {
    "서울": r"서울", "부산": r"부산", "대구": r"대구", "인천": r"인천", "광주": r"광주(?!시 [가-힣]+구)", "대전": r"대전",
    "울산": r"울산", "세종": r"세종(?!대왕)", "경기": r"경기(?:도|교육)|수원|성남|용인|고양|화성|부천|안산|남양주|평택|의정부|파주|김포",
    "강원": r"강원|춘천|원주|강릉", "충북": r"충북|충청북도|청주|충주", "충남": r"충남|충청남도|천안|아산|공주",
    "전북": r"전북|전라북도|전주|익산|군산", "전남": r"전남|전라남도|순천|여수|목포", "경북": r"경북|경상북도|포항|구미|경주|안동",
    "경남": r"경남|경상남도|창원|김해|진주|양산", "제주": r"제주"}.items()}
LEVEL = {"초등": "초등", "중등": "중학교", "고등": "고등학교"}
LEVEL_RX = {"초등": re.compile(r"초등|초\d|[1-6]학년|저학년|고학년"), "중등": re.compile(r"중학|중\d|중등"),
            "고등": re.compile(r"고등|고\d|고교|수능|입시")}
# 학생 중심(찐 교사) 신호 / 상업·기관 신호
GENUINE = re.compile(r"우리\s?반|아이들(?:과|이|의|은)|학생(?:들)?(?:과|이|의|이랑)|학급\s?경영|수업\s?(?:나눔|성찰|기록|일기)|"
                     r"프로젝트\s?수업|학생\s?주도|배움|교실\s?이야기|담임|학급\s?활동|성장\s?기록|피드백|상담")
COMMERCIAL = re.compile(r"협찬|체험단|원고료|광고|제공\s?받|소정의|쿠폰|구매\s?링크|할인\s?코드|수강\s?신청|모집\s?중|상담\s?문의")
TEACHER = re.compile(r"교사|선생님|쌤|담임|교실|수업|학급|우리\s?반")
ORG = re.compile(r"학원|교습소|공부방|과외|출판|교육청|연수원|에듀|컴퍼니|주식회사|\(주\)|센터|협회|재단|대학교|입시|컨설팅|"
                 r"티처빌|아이스크림|비바샘|천재|미래엔|동아|지학|뉴스|신문|방송")
THEMES = ["학급경영 우리반 이야기", "수업 나눔 교사", "학생 주도 수업 교사", "프로젝트 수업 우리반", "교사 성장 기록",
          "담임 일기 아이들", "수업 성찰 선생님", "교실 이야기 초등 교사", "중학교 수업 나눔", "고등학교 수업 기록 교사"]


def _key():
    return os.environ.get("STRATEGY_KEY", "")


def _load():
    if not OUT.exists() or not _key():
        return {}
    try:
        import strategy_crypto
        return strategy_crypto.decrypt(json.loads(OUT.read_text(encoding="utf-8")), _key())
    except Exception:  # noqa: BLE001
        return {}


def _strip(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", s or ""))).strip()


def _blog(link):
    link = (link or "").strip()
    if not link:
        return ""
    if not link.startswith("http"):
        link = "https://" + link.lstrip("/")
    return link.replace("http://", "https://", 1).rstrip("/")


def queries():
    qs = []
    for s in SIDO:
        for lv, kw in LEVEL.items():
            qs.append((f"{s} {kw} 교사 수업", s, lv))
            qs.append((f"{s} {kw} 우리반", s, lv))
    qs += [(t, "", "") for t in THEMES]
    return qs


def collect(state):
    today = datetime.now(KST).date().isoformat()
    B = state.setdefault("bloggers", {})
    seen_new, calls = 0, 0
    for q, sido, lv in queries():
        url = "https://openapi.naver.com/v1/search/blog.json?" + urllib.parse.urlencode({"query": q, "display": 100, "sort": "date"})
        try:
            d = naver_api.fetch_json(url)
            calls += 1
        except Exception as e:  # noqa: BLE001
            print(f"  [블로거 검색 실패] {q}: {getattr(e, 'code', type(e).__name__)}")
            continue
        for it in d.get("items") or []:
            name, bl = _strip(it.get("bloggername")), _blog(it.get("bloggerlink"))
            title, desc = _strip(it.get("title")), _strip(it.get("description"))
            txt = f"{title} {desc}"
            if not bl or not TEACHER.search(txt) or ORG.search(name):
                continue
            pd = it.get("postdate") or ""
            pd = f"{pd[:4]}-{pd[4:6]}-{pd[6:8]}" if len(pd) == 8 else today
            b = B.get(bl)
            if b is None:
                b = B[bl] = {"name": name, "first": today, "posts": {}, "reg": {}, "lv": {}, "q": [], "gen": 0, "com": 0}
                seen_new += 1
            b["name"], b["last"] = name or b["name"], today
            pu = it.get("link") or ""
            if pu in b["posts"]:
                continue
            b["posts"][pu] = [pd, title[:80]]
            g, c = len(GENUINE.findall(txt)), len(COMMERCIAL.findall(txt))
            b["gen"] += min(g, 3)
            b["com"] += min(c, 3)
            regs = [s for s, rx in SIDO_RX.items() if rx.search(txt)] or ([sido] if sido else [])
            for s in regs[:2]:
                b["reg"][s] = b["reg"].get(s, 0) + 1
            lvs = [k for k, rx in LEVEL_RX.items() if rx.search(txt)] or ([lv] if lv else [])
            for k in lvs[:1]:
                b["lv"][k] = b["lv"].get(k, 0) + 1
            if q not in b["q"]:
                b["q"] = (b["q"] + [q])[-12:]
            if len(b["posts"]) > 40:  # 오래된 글은 날짜순으로 덜어냄
                b["posts"] = dict(sorted(b["posts"].items(), key=lambda x: x[1][0])[-40:])
    # 180일 넘게 안 보인 블로거는 정리, 최대 1,500명
    cut = (date.fromisoformat(today) - timedelta(days=180)).isoformat()
    B = {k: v for k, v in B.items() if v.get("last", today) >= cut}
    if len(B) > 1500:
        B = dict(sorted(B.items(), key=lambda x: (x[1].get("last", ""), len(x[1]["posts"])))[-1500:])
    state["bloggers"] = B
    state["date"] = today
    state.setdefault("runs", {})[today] = {"calls": calls, "new": seen_new}
    state["runs"] = dict(sorted(state["runs"].items())[-30:])
    return calls, seen_new


def score(b, today):
    since = (date.fromisoformat(today) - timedelta(days=60)).isoformat()
    p60 = sum(1 for d, _ in b["posts"].values() if d >= since)
    n = max(len(b["posts"]), 1)
    infl = p60 + 2 * len(b.get("q") or [])
    gen = round((b.get("gen", 0) - 2 * b.get("com", 0)) / n, 2)
    region = max(b["reg"], key=b["reg"].get) if b.get("reg") else ""
    lv = max(b["lv"], key=b["lv"].get) if b.get("lv") else ""
    return {"p60": p60, "infl": infl, "gen": gen, "region": region, "lv": lv, "n": len(b["posts"])}


def main():
    if not naver_api.has_key():
        print("[교사 블로거] 검색 키 미설정 — 건너뜀")
        return 0
    if not _key() and OUT.exists():
        print("[교사 블로거] 복호화 키 미설정 — 기존 기록 보호를 위해 건너뜀")
        return 0
    state = _load()
    calls, new = collect(state)
    import strategy_crypto
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(strategy_crypto.encrypt(state), ensure_ascii=False), encoding="utf-8")
    print(f"[교사 블로거] 검색 {calls}회 · 누적 {len(state['bloggers'])}명 · 오늘 새로 {new}명")
    return 0


# ---------------- 화면(관리 › 교사 생태계 › 📣 교사 블로거 발굴) ----------------
def _a(b, link):
    nm = E(b.get("name") or "이름 없음")
    return f"<a href='{E(link)}' target='_blank' rel='noopener noreferrer'>{nm}</a>" if link.startswith("https://") else nm


def build(sec):
    st = _load()
    B = st.get("bloggers") or {}
    if not B:
        return sec("📣 교사 블로거 발굴", "17개 시도 초·중·고 교사 블로그", "<p style='color:var(--muted)'>데이터 준비 중 — 매일 갱신</p>")
    today = st.get("date") or date.today().isoformat()
    S = {k: score(v, today) for k, v in B.items()}
    wk = (date.fromisoformat(today) - timedelta(days=7)).isoformat()
    new7 = sum(1 for v in B.values() if v.get("first", "") >= wk)
    cover = len({s["region"] for s in S.values() if s["region"]})
    css = ("<style>.ti-k{display:flex;gap:10px;flex-wrap:wrap;margin:0 0 10px}.ti-k div{background:var(--card,#f8fafc);border:1px solid var(--line,#e2e8f0);"
           "border-radius:8px;padding:6px 12px;font-size:12px;color:var(--muted)}.ti-k b{display:block;font-size:18px;color:var(--ink,#0f172a)}"
           ".ti-t{width:100%;border-collapse:collapse;font-size:13px}.ti-t td,.ti-t th{padding:4px 6px;border-bottom:1px solid var(--line,#e2e8f0);text-align:left;vertical-align:top}"
           ".ti-g{color:#047857;font-weight:700}.ti-m{color:var(--muted);font-size:12px}</style>")
    kpi = (f"<div class='ti-k'><div>쌓인 교사 블로거<b>{len(B):,}</b></div><div>최근 7일 새로 발견<b>{new7}</b></div>"
           f"<div>지역 확인<b>{cover}/17</b></div><div>기준일<b>{E(today[5:])}</b></div></div>")
    # ① 시도별 대표(활동량) — 시도마다 상위 3
    rows = ""
    for s in SIDO:
        top = sorted((k for k in B if S[k]["region"] == s), key=lambda k: (-S[k]["infl"], -S[k]["p60"]))[:3]
        cells = " · ".join(f"{_a(B[k], k)} <span class='ti-m'>{E(S[k]['lv'] or '?')} · 60일 {S[k]['p60']}글</span>" for k in top)
        rows += f"<tr><td><b>{s}</b></td><td>{cells or '<span class=ti-m>아직 없음</span>'}</td></tr>"
    reg = sec("📣 지역 대표 교사 블로거(바이럴 후보)",
              "17개 시도 × 초·중·고 교사 블로그를 매일 쌓아, 시도마다 최근 60일 활동량과 주제 폭이 큰 순서로 3명. "
              "팔로워 수는 알 수 없어 활동량으로 대신합니다 — 연락 전 블로그 방문자·댓글 수를 직접 확인하세요.",
              css + kpi + f"<div style='overflow:auto'><table class='ti-t'><tr><th>시도</th><th>대표 블로거(학교급 · 최근 60일 글)</th></tr>{rows}</table></div>")
    # ② 찐 교사 — 글 3개 이상, 협찬 신호 없음, 학생 중심 점수 순
    gen = sorted((k for k in B if S[k]["n"] >= 3 and B[k].get("com", 0) == 0 and S[k]["gen"] > 0),
                 key=lambda k: (-S[k]["gen"], -S[k]["p60"]))[:20]
    li = ""
    for k in gen:
        t = sorted(B[k]["posts"].values(), key=lambda x: x[0])[-1]
        li += (f"<tr><td>{_a(B[k], k)}</td><td>{E(S[k]['region'] or '?')} · {E(S[k]['lv'] or '?')}</td>"
               f"<td class='ti-g'>{S[k]['gen']}</td><td>{S[k]['n']}</td><td class='ti-m'>{E(t[0][5:])} {E(t[1][:40])}</td></tr>")
    real = sec("🌱 찐 교사 후보(학생 중심)",
               "우리반·아이들·학급경영·수업 나눔처럼 학생 이야기가 많고 협찬·광고 글이 없는 교사(글 3개 이상). "
               "점수 = 글당 학생 중심 표현 수 − 협찬 신호×2. 크리에이터 무대·연수 강사 후보로 먼저 살펴볼 분들입니다.",
               (f"<div style='overflow:auto'><table class='ti-t'><tr><th>블로거</th><th>지역·학교급</th><th>학생 중심</th><th>모은 글</th><th>최근 글</th></tr>{li}</table></div>"
                if li else "<p class='ti-m'>후보가 쌓이는 중입니다(글 3개 이상 모인 분부터 표시).</p>"))
    return reg + real


if __name__ == "__main__":
    sys.exit(main())
