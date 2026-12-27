#!/usr/bin/env python3
"""'0. 전체흐름' 탭(일반 화면): 이번 주 새 흐름 → 읽는 법 → 열어볼 화면.

해석 글은 비공개 strategy_room/weekly_flow.json 의 cp 에서만 읽는다(공개 저장소에 두지 않는다). 매주 월요일 갱신.
오늘 줄(새 공고·교육청 소식 1건·마감 전 공고)만 공개 history 로 매일 새로 계산한다. AI 호출 없음.
"""
import json
import os
import re
from datetime import date, datetime, timedelta, timezone
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
H = HERE / "history"
ROLES = (("plan", "콘텐츠 기획"), ("ops", "운영"), ("sales", "영업"), ("lead", "셀 리더"))
STALE = 8  # 월요일 갱신이 빠지면 화면에 표시


def _lines(name):
    try:
        return [json.loads(x) for x in (H / name).read_text(encoding="utf-8").splitlines() if x.strip()]
    except (OSError, ValueError):
        return []


def kst_today():
    return datetime.now(timezone(timedelta(hours=9))).date()


def load():
    """비공개 주간 해석. 없거나 깨졌으면 빈 값."""
    for d in (os.environ.get("PRIVATE_DATA_DIR", "").strip(), HERE / "_private", HERE / "private.local"):
        if d and Path(d).is_dir():
            try:
                return json.loads((Path(d) / "strategy_room" / "weekly_flow.json").read_text(encoding="utf-8"))
            except (OSError, ValueError):
                return {}
    return {}


def rich(t):
    """이스케이프한 뒤 **굵게** 와 ==형광펜== 만 되살린다."""
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", escape(str(t or "")))
    return re.sub(r"==(.+?)==", r"<mark>\1</mark>", s)


# 신문 지면(사용자 지시 2026-12-25). 일반·관리 '0. 전체흐름'이 함께 쓴다. 외부 글꼴을 받지 않는다.
NP_CSS = """<style>
.wk{--ink:#1b1a17;--soft:#57534a;--rule:#1b1a17;--hair:#c9c2b2;--hl:#ffe66b;--hl2:#c9ecd9;--red:#a3231b;background:#fbf8f0;color:var(--ink);padding:clamp(14px,3vw,34px);border:1px solid var(--hair);box-shadow:0 10px 30px rgba(0,0,0,.14);word-break:keep-all;line-height:1.75;font-family:'Malgun Gothic','Apple SD Gothic Neo',sans-serif;font-size:15px}
.wk *{box-sizing:border-box}.wk p,.wk li,.wk h2,.wk h3,.wk h4{color:inherit}.wk p{margin:0 0 10px}
.wk-ser,.wk h2,.wk h3,.wk h4,.wk-mast b{font-family:'Nanum Myeongjo','Noto Serif KR','KoPubWorld Batang',AppleMyungjo,Batang,serif;letter-spacing:-.02em}
.wk-mast{display:flex;align-items:flex-end;justify-content:space-between;flex-wrap:wrap;gap:4px 16px;border-bottom:4px double var(--rule);padding-bottom:8px}.wk-mast b{padding:0;margin:0;font-size:clamp(28px,4.4vw,46px);font-weight:800;line-height:1.1}.wk-mast span{font-size:12px;color:var(--soft)}
.wk-line{display:flex;flex-wrap:wrap;gap:4px 18px;border-bottom:1px solid var(--rule);padding:6px 0;font-size:12.5px;color:var(--soft)}.wk-line a{color:inherit;text-decoration:underline;text-underline-offset:2px;overflow-wrap:anywhere}
.wk h2{font-size:clamp(24px,3.6vw,40px);line-height:1.32;font-weight:800;margin:18px 0 8px;text-align:center}.wk-deck{text-align:center;max-width:62em;margin:0 auto 6px!important;font-size:16px;color:var(--soft)}
.wk-sec{display:flex;align-items:center;gap:12px;margin:26px 0 12px;border-top:2px solid var(--rule);padding-top:8px}.wk h3{font-size:19px;font-weight:800;margin:0}.wk-sec small{font-size:12px;color:var(--soft)}
.wk-cols{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,290px),1fr));column-gap:33px;overflow:hidden}.wk .wk-cols>*{min-width:0;padding:0 0 8px;border:0;position:relative}.wk .wk-cols>*::before{content:'';position:absolute;left:-17px;top:0;bottom:0;width:1px;background:var(--hair)}.wk .wk-4{grid-template-columns:repeat(auto-fit,minmax(min(100%,210px),1fr))}
.wk h4{font-size:20px;line-height:1.42;font-weight:800;margin:0 0 8px}.wk-cols>.wk-lead h4{font-size:25px}
.wk mark{background:linear-gradient(transparent 46%,var(--hl) 46%,var(--hl) 92%,transparent 92%);color:inherit;font-weight:700;padding:0 1px;-webkit-box-decoration-break:clone;box-decoration-break:clone}
.wk-kick{display:inline-block;font-size:12px;font-weight:700;color:var(--red);border-bottom:2px solid var(--red);margin-bottom:6px}.wk-lb{display:block;font-size:12px;font-weight:700;color:var(--soft);border-top:1px solid var(--hair);padding-top:6px;margin-top:8px}
.wk small.wk-src{display:block;font-size:12px;color:var(--soft);margin-top:6px}
.wk .f0-go,.wk .af-go,.wk .f0-roles button,.wk .af-ck button{font:inherit;font-size:13px;min-height:40px;padding:5px 14px;margin:4px 6px 4px 0;border:1px solid var(--ink);border-radius:2px;background:transparent;color:var(--ink);cursor:pointer}
.wk button:hover:not(:disabled){background:var(--ink);color:#fbf8f0}.wk button:focus-visible,.wk summary:focus-visible{outline:3px solid #1d5fbf;outline-offset:2px}.wk button[aria-pressed=true]{background:var(--ink);color:#fbf8f0}.wk button:disabled{opacity:.45;cursor:default}
.wk .wk-q{font-family:'Nanum Myeongjo','Noto Serif KR','KoPubWorld Batang',AppleMyungjo,Batang,serif;font-weight:700;font-size:16px;line-height:1.6}.wk p.wk-q{border-left:3px solid var(--red);padding-left:10px;margin:8px 0 10px}.wk-todo{margin:0;padding-left:1.3em}.wk-todo li{padding:4px 0}.wk .f0-roles{justify-content:center;display:flex;flex-wrap:wrap;margin-top:10px}.wk-list{list-style:none;margin:0;padding:0}.wk .wk-list li{display:grid;grid-template-columns:128px minmax(0,1fr) auto;gap:6px 22px;align-items:start;margin:0;padding:16px 8px 16px 12px;border-bottom:1px solid var(--hair);border-left:4px solid transparent;box-shadow:none}
.wk .wk-list li.wk-first{border-left-color:var(--red);background:#fffdf3}.wk-list li>b{font-size:15px;line-height:1.6}.wk-list em{display:block;width:max-content;margin-top:6px;font:700 12px/1.6 'Malgun Gothic',sans-serif;font-style:normal;color:#fff;background:var(--red);padding:0 7px;border-radius:2px}
.wk .wk-list .wk-q{margin:0 0 6px;border:0;padding:0;font-size:19px;line-height:1.55}.wk-list div>span{display:block;font-size:14px}.wk-list div>small{margin-top:2px;font-size:13px}.wk-list li>button{align-self:center}
@media(max-width:760px){.wk{padding:14px 12px}.wk .wk-cols>*::before{display:none}.wk .wk-cols>*{padding:0 0 14px;border-bottom:1px solid var(--hair);margin-bottom:14px}.wk .wk-list li{grid-template-columns:minmax(0,1fr) auto;padding:14px 4px 14px 10px}.wk-list li>div{grid-column:1/-1;grid-row:2}.wk .wk-list .wk-q{font-size:17px}}
</style>"""


def chain(items):
    return '<p class="f0-ch">' + "<i aria-hidden='true'>→</i>".join(f"<span>{escape(str(x))}</span>" for x in items or []) + "</p>" if items else ""


def stale(as_of, today):
    try:
        return (today - date.fromisoformat(str(as_of))).days > STALE
    except ValueError:
        return True


def open_bids(today):
    """마감 전 교원연수 공고(공개 자료). 재공고로 두 번 든 것은 하나로."""
    out = {}
    for b in _lines("training_bids.jsonl"):
        t = b.get("t", "")
        if str(b.get("c") or "")[:10] >= today.isoformat() and re.search("교원|교사|교직|연수원", t) and "현장체험" not in t:
            out[re.sub(r"\W|긴급|재공고", "", t)] = b
    return sorted(out.values(), key=lambda b: b["c"])


# '오늘' 줄에 올리지 않는 말(사건·징계류). 엉뚱한 기사는 static_data/today_skip.json 에 주소를 넣으면 빠진다.
NOT_NEWS = re.compile("사건|사고|징계|폭행|폭력|고발|고소|수사|경찰|검찰|비리|횡령|사망|감사원|의혹|논란|갈등|선거|압수")


def _link(url, text):
    text = escape(text)
    if not str(url or "").startswith("https://"):
        return text
    return f'<a href="{escape(str(url), quote=True)}" target="_blank" rel="noopener noreferrer">{text}</a>'


def _cut(t, n=30):
    return t[:n] + ("…" if len(t) > n else "")


def edu_news(today):
    """어제 이후 들어온 교육청 새 소식 1건(수업·연수·평가·교사 관련). 없으면 None."""
    since = (today - timedelta(days=1)).isoformat()
    try:
        skip = set(json.loads((HERE / "static_data" / "today_skip.json").read_text(encoding="utf-8")))
    except (OSError, ValueError):
        skip = set()
    cand = [n for n in _lines("edu_office_signals.jsonl")
            if since <= str(n.get("d") or "") <= today.isoformat() and str(n.get("u") or "").startswith("https://")
            and n["u"] not in skip and re.search("연수|교원|교사|수업|평가", n.get("t", "")) and not NOT_NEWS.search(n.get("t", ""))]
    # 연수·교원이 제목에 있는 것 → 주제가 붙은 것 → 최신 순
    cand.sort(key=lambda n: (bool(re.search("연수|교원", n["t"])), bool(n.get("tp")), n["d"]), reverse=True)
    return cand[0] if cand else None


def today_line(today):
    """'오늘' 줄: 새로 생긴 사실만. 알림·배지·요청 문구를 넣지 않는다(사용자 결정 2026-12-28)."""
    bids = open_bids(today)
    since = (today - timedelta(days=1)).isoformat()
    new = [b for b in bids if str(b.get("d") or "")[:10] >= since]
    rest = [b for b in bids if b not in new]
    news = edu_news(today)

    def item(b):
        return f"<span>{escape(b['c'][5:10].replace('-', '/'))} 마감 {escape(b.get('r', ''))} {_link(b.get('u'), _cut(b['t']))}</span>"

    out = []
    if new:
        out.append("<span>새 공고</span>" + "".join(item(b) for b in new[:2]))
    if news:
        out.append(f"<span>교육청 소식 · {escape(str(news.get('s') or ''))} {_link(news['u'], _cut(news['t'], 40))}</span>")
    if not out:
        out.append("<span>새 소식 없음</span>")
    out.append(f"<span>마감 전 교원연수 공고 {len(bids)}건</span>" if bids else "<span>마감 전 교원연수 공고가 없습니다</span>")
    out.extend(item(b) for b in rest[:max(0, 3 - len(new[:2]))])
    return "<div class='wk-line'><b>오늘</b>" + "".join(out) + "</div>"


def row(name, o, button, sub="read"):
    """면별 질문 한 줄: 이름(먼저 볼 것 표시) · 질문 크게 · 그 아래 사실과 읽는 법."""
    first = o.get("lv") == 1
    q = rich(o.get("q") or o.get(sub))
    return (f'<li class="{"wk-first" if first else ""}"><b class="wk-ser">{escape(str(name or ""))}{"<em>먼저 볼 것</em>" if first else ""}</b>'
            f'<div><p class="wk-q">{"<mark>" + q + "</mark>" if first else q}</p><span>{rich(o.get("new"))}</span><small class="wk-src">{rich(o.get(sub))}</small></div>{button}</li>')


def build(today=None):
    today = today or kst_today()
    W = load()
    C = W.get("cp") or {}
    live = today_line(today)
    mast = f"<div class='wk-mast'><b>비바샘 연수 주간</b><span>0. 전체흐름 · 기준 {escape(str(W.get('as_of') or today))} · 매주 월요일 발행</span></div>"
    if not C.get("title"):
        return f'{NP_CSS}<div class="f0 wk">{mast}{live}<p>데이터 준비 중</p></div>'

    def go(tab, label):
        return f'<button type="button" class="f0-go" data-go="{escape(str(tab))}">{escape(str(label))} →</button>'

    def sec(t, sub=""):
        return f"<div class='wk-sec'><h3>{t}</h3><small>{sub}</small></div>"

    warn = '<p class="wk-kick">지난주 지면입니다 · 갱신 필요</p>' if stale(W.get("as_of"), today) else ""
    chips = '<button type="button" data-role="" aria-pressed="true">전체</button>' + "".join(
        f'<button type="button" data-role="{k}" aria-pressed="false">{n}</button>' for k, n in ROLES)
    stories = "".join(
        f'<article class="f0-card{" wk-lead" if i == 0 else ""}" data-roles="{escape(" ".join(s.get("roles") or []))}"><span class="wk-kick">{escape(" → ".join(map(str, s.get("chain") or [])))}</span>'
        f'<h4>{rich(s.get("h"))}</h4><p>{rich(s.get("new"))}</p><span class="wk-lb">왜 봐야 하나</span><p>{rich(s.get("read"))}</p>'
        f'{go(s.get("tab"), s.get("go") or "자세히 보기")}<small class="wk-src">근거: {escape(str(s.get("ev") or ""))}</small></article>' for i, s in enumerate(C.get("stories") or []))
    pages = "".join(row(p.get("name"), p, go(p.get("tab"), "열기")) for p in C.get("pages") or [])
    todo = "".join(f'<div class="f0-card" data-roles="{k}"><h4>{n}</h4><p>{rich((C.get("roles") or {}).get(k))}</p></div>'
                   for k, n in ROLES if (C.get("roles") or {}).get(k))
    def ask(o):
        return f'<p class="wk-q">{rich(o.get("q"))}</p>' if o.get("q") else ""

    def view(k, v):
        cards = "".join(f'<article class="f0-card{" wk-lead" if i == 0 else ""}"><h4>{rich(x.get("h"))}</h4><p>{rich(x.get("new"))}</p><span class="wk-lb">이 자리에서 볼 것</span>'
                        f'<p>{rich(x.get("read"))}</p>{ask(x)}{go(x.get("tab"), x.get("go") or "자세히 보기")}<small class="wk-src">근거: {escape(str(x.get("ev") or ""))}</small></article>'
                        for i, x in enumerate(v.get("items") or []))
        lis = "".join(f"<li>{rich(x)}</li>" for x in v.get("todo") or [])
        return (f'<div data-view="{k}" hidden><h2>{rich(v.get("title"))}</h2><p class="wk-deck">{rich(v.get("lead"))}</p>'
                f'{sec(dict(ROLES)[k] + " 면", "원문을 확인하고 쓰세요")}<div class="wk-cols">{cards}</div>{sec("이번 주 할 일")}<ul class="wk-todo">{lis}</ul></div>')

    V = C.get("views") or {}
    views = "".join(view(k, V[k]) for k, _ in ROLES if V.get(k))
    return (f'{NP_CSS}<div class="f0 wk">{mast}{live}{warn}'
            f'<div class="f0-roles" role="group" aria-label="내 역할">{chips}</div>'
            f'{views}<div data-view=""><h2>{rich(C["title"])}</h2><p class="wk-deck">{rich(C.get("lead"))}</p>'
            f'{sec("이번 주 세 가지 흐름", "AI 분석 · 원문을 확인하고 쓰세요 · <mark>형광펜</mark>은 먼저 읽을 곳")}<div class="wk-cols">{stories}</div>'
            f'{sec("면마다 하나씩, 이번 주 질문", "답은 옆의 열기에서 찾아보세요")}<ul class="wk-list">{pages}</ul>'
            f'{sec("내 자리에서 할 일")}<div class="wk-cols wk-4">{todo}</div>'
            f'<small class="wk-src">해석은 결론이 아니라 확인할 거리입니다. {escape(str(C.get("note") or ""))}</small></div></div>')


if __name__ == "__main__":
    print(build()[:300])
