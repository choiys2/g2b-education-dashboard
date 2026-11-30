#!/usr/bin/env python3
"""관리 탭 '📝 제안서 스튜디오' 칸(사용자 결정 2026-11-28: 관리 페이지 전용, ADMIN_PASSWORD 암호문 안).

원천: 비공개 저장소 proposals/studio/index.json — 채팅의 제안서 스튜디오(.claude/skills/proposal-studio)가 실행마다 갱신.
  {"runs": [{"date","title","client","bidder","themes":[],"formats":[],"status","score","H","M","pages","page_limit","path","files":[]}],
   "ideas": [{"rfp","idea","status":"후보|채택|보류","note"}]}
구성: 실행 방법 안내 · 생성 이력·내려받기 · 점검 점수판 · 테마 미리보기 · 전략 아이디어판.
모든 글자는 escape. 내려받기 링크는 비공개 저장소(로그인 필요) 주소만 만든다.
"""
import json
import os
from html import escape as h
from pathlib import Path

HERE = Path(__file__).parent
REPO = os.environ.get("PRIVATE_DATA_REPO", "choiys2/vs-insight-private")


def _load():
    try:
        from strategy_room import _private
        d = _private()
        f = d / "proposals" / "studio" / "index.json" if d else None
        return json.loads(f.read_text(encoding="utf-8")) if f and f.exists() else {}
    except Exception:  # noqa: BLE001
        return {}


def _themes():
    try:
        return json.loads((HERE / "proposal_studio" / "themes.json").read_text(encoding="utf-8"))["themes"]
    except Exception:  # noqa: BLE001
        return []


def _link(path, name):
    if not path or not name or "/" in name or ".." in name:
        return h(name or "")
    url = f"https://github.com/{REPO}/blob/main/{path.strip('/')}/{name}"
    if not url.startswith("https://github.com/"):
        return h(name)
    return f'<a href="{h(url)}" target="_blank" rel="noopener noreferrer">{h(name)}</a>'


def _app_url():
    """웹 도구(아티팩트) 주소 — 비공개 저장소 config/links.json 의 'proposal_studio' 키에서만 읽는다(공개 저장소에 주소 없음)."""
    try:
        from strategy_room import _private
        d = _private()
        f = d / "config" / "links.json" if d else None
        u = (json.loads(f.read_text(encoding="utf-8")).get("proposal_studio") or "").strip() if f and f.exists() else ""
        return u if u.startswith("https://claude.ai/") else ""
    except Exception:  # noqa: BLE001
        return ""


def guide():
    steps = [("1", "레이더에서 공고 고르기", "아래 입찰 레이더나 스튜디오 첫 화면에서 공고를 고르면 경쟁사·낙찰률·기관 맥락이 담긴 프로젝트가 시작됩니다. RFP(HWPX·PDF)를 올리면 분석이 시작됩니다."),
             ("2", "전략 → 기획 → 집필", "입찰 판단표·가격 시뮬레이터·평가위원 3인 예상 채점으로 전략을 정하고, 과거 제안서 문단을 참고해 절별 AI 초안을 씁니다."),
             ("3", "디자인·점검·제출", "테마를 고르고 점검 90점·높음 0건을 맞춘 뒤 PDF·한글(본문·별지) 파일, 제출 점검표, 발표 세트로 마무리합니다. 결과를 기록하면 다음 판단에 반영됩니다.")]
    u = _app_url()
    btn = (f'<p style="margin:0 0 10px"><a href="{h(u)}" target="_blank" rel="noopener noreferrer" style="display:inline-block;background:#23458f;color:#fff;border-radius:8px;padding:8px 14px;font-weight:700;text-decoration:none">📝 제안서 스튜디오 열기</a> '
           '<span style="font-size:12.5px;color:var(--muted,#64748b)">RFP 업로드·분석·기획·AI 집필·테마·점검을 한 화면에서</span></p>') if u else ""
    return btn + '<div style="display:grid;grid-template-columns:repeat(3,1fr);gap:10px">' + "".join(
        f'<div style="border:1px solid var(--line,#e2e8f0);border-radius:10px;padding:10px 12px"><div style="font-weight:800;color:#0f6cbd">STEP {n}</div>'
        f'<div style="font-weight:700;margin:2px 0 4px">{h(t)}</div><div style="font-size:12.5px;color:var(--muted,#64748b)">{b}</div></div>'
        for n, t, b in steps) + "</div>"


def history(runs):
    if not runs:
        return '<p style="color:var(--muted);font-size:13px">데이터 준비 중 — 첫 제안서를 만들면 여기에 쌓입니다.</p>'
    rows = "".join(
        f"<tr><td>{h(r.get('date', ''))}</td><td><b>{h(r.get('title', ''))}</b><br><span style='color:var(--muted);font-size:12px'>{h(r.get('client', ''))} · {h(r.get('bidder', ''))}</span></td>"
        f"<td>{h(', '.join(r.get('themes', [])))}</td><td>{h(r.get('status', ''))}</td>"
        f"<td style='font-size:12px'>{'<br>'.join(_link(r.get('path'), f) for f in r.get('files', [])[:8])}</td></tr>"
        for r in sorted(runs, key=lambda r: r.get("date", ""), reverse=True)[:30])
    return f'<div class="tbl-wrap"><table class="tbl"><thead><tr><th>날짜</th><th>사업</th><th>테마</th><th>단계</th><th>파일(비공개 저장소)</th></tr></thead><tbody>{rows}</tbody></table></div>'


def scoreboard(runs):
    done = [r for r in runs if r.get("score") is not None]
    if not done:
        return '<p style="color:var(--muted);font-size:13px">데이터 준비 중</p>'
    def col(s):
        return "#15803d" if s >= 90 else ("#c2410c" if s >= 70 else "#b91c1c")
    cards = "".join(
        f'<div style="border:1px solid var(--line,#e2e8f0);border-radius:10px;padding:10px 12px">'
        f'<div style="font-size:12px;color:var(--muted)">{h(r.get("date", ""))}</div><div style="font-weight:700;font-size:13px;margin:2px 0 6px">{h(r.get("title", ""))}</div>'
        f'<div style="font-size:26px;font-weight:900;color:{col(int(r["score"]))}">{int(r["score"])}<small style="font-size:12px">점</small></div>'
        f'<div style="font-size:12px">제출 전 필수 수정 {int(r.get("H", 0))}건 · 감점 위험 {int(r.get("M", 0))}건 · {h(str(r.get("pages", "-")))}/{h(str(r.get("page_limit", "-")))}쪽</div></div>'
        for r in sorted(done, key=lambda r: r.get("date", ""), reverse=True)[:8])
    return f'<div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));gap:10px">{cards}</div>'


def theme_preview():
    out = []
    for t in _themes():
        v = t["vars"]
        dark = v.get("cover-bg", "#fff").lower() not in ("#fff", "#ffffff")
        ink = "#fff" if dark else v["ink"]
        out.append(
            f'<div style="border:1px solid var(--line,#e2e8f0);border-radius:10px;overflow:hidden">'
            f'<div style="background:{h(v["cover-bg"])};height:150px;position:relative;padding:14px;color:{ink}">'
            f'<div style="font-weight:900;font-size:15px;line-height:1.3">OO 교육 활성화<br>위탁운영 사업</div>'
            f'<span style="display:inline-block;margin-top:8px;background:{h(v["cover-band"])};color:#fff;border-radius:20px;padding:2px 10px;font-size:11px">「찾아가는 특강」</span>'
            f'<div style="position:absolute;left:0;right:0;bottom:0;height:34px;background:linear-gradient(90deg,{h(v["primary"])} 0 40%,{h(v["secondary"])} 40% 75%,{h(v["accent"])} 75%)"></div></div>'
            f'<div style="padding:8px 10px;font-size:12.5px"><div style="font-weight:800">{h(t["name"])} <code style="font-size:11px">{h(t["id"])}</code></div>'
            f'<div style="color:var(--muted)">{h(t["desc"])}</div><div style="margin-top:3px">추천: {h(t["best_for"])}</div>'
            f'<div style="display:flex;gap:4px;margin-top:6px">' + "".join(f'<span title="{h(k)}" style="width:18px;height:18px;border-radius:4px;background:{h(v[k])};border:1px solid #0001"></span>' for k in ("primary", "secondary", "accent", "soft", "ink")) + "</div></div></div>")
    return f'<div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:10px">{"".join(out)}</div>'


def ideas(items):
    if not items:
        return '<p style="color:var(--muted);font-size:13px">데이터 준비 중 — 1차 승인(목차·전략) 때 나온 차별화 아이디어가 쌓입니다.</p>'
    order = {"채택": 0, "후보": 1, "보류": 2}
    col = {"채택": "#15803d", "후보": "#0f6cbd", "보류": "#94a3b8"}
    rows = "".join(
        f"<tr><td><b style='color:{col.get(i.get('status'), '#64748b')}'>{h(i.get('status', '후보'))}</b></td><td>{h(i.get('idea', ''))}</td>"
        f"<td style='font-size:12px'>{h(i.get('rfp', ''))}</td><td style='font-size:12px;color:var(--muted)'>{h(i.get('note', ''))}</td></tr>"
        for i in sorted(items, key=lambda i: order.get(i.get("status"), 9))[:60])
    return f'<div class="tbl-wrap"><table class="tbl"><thead><tr><th>상태</th><th>아이디어</th><th>사업</th><th>메모</th></tr></thead><tbody>{rows}</tbody></table></div>'


def radar(limit=15):
    """입찰 레이더 — 최근 공고별 입찰 판단 점수·예상 경쟁사·낙찰률(공개 조달 데이터 계산). 관리 탭 전용."""
    try:
        from proposal_studio.bid_intel import snapshot
        snap = snapshot(120)
    except Exception as e:  # noqa: BLE001
        print(f"[경고] 입찰 레이더 실패: {type(e).__name__}")
        return '<p style="color:var(--muted);font-size:13px">데이터 준비 중</p>'
    col = {"참여": "#15803d", "조건부": "#c2410c", "불참 검토": "#94a3b8"}
    def won(x):
        return f"{x / 1e8:.1f}억" if x and x >= 1e7 else (f"{x / 1e4:,.0f}만" if x else "-")
    rows = []
    for b in snap["bids"][:limit]:
        g = b["go"]
        comp = ", ".join(h(c["name"]) + (f"({c['wins']})" if c["wins"] else "") for c in b["competitors"][:3] if not c["ours"]) or "-"
        rt = b["rate"]
        title = h(b["title"])
        u = b.get("u") or ""
        if u.startswith("https://"):
            title = f'<a href="{h(u)}" target="_blank" rel="noopener noreferrer">{title}</a>'
        rows.append(f"<tr><td><b style='color:{col.get(g['verdict'], '#64748b')}'>{g['total']}</b><br><span style='font-size:11px'>{h(g['verdict'])}</span></td>"
                    f"<td>{title}<br><span style='font-size:12px;color:var(--muted)'>{h(b['orgctx']['short'])} · {h(b.get('d') or '')} · {won(b.get('budget'))}</span></td>"
                    f"<td style='font-size:12px'>{comp}</td><td style='font-size:12px'>{h(str(rt['p50'] or '-'))}%<br><span style='color:var(--muted)'>{h(rt['basis'])} {rt['n']}건</span></td>"
                    f"<td style='font-size:11.5px;color:var(--muted)'>{h(' · '.join(f'{p[0]} {p[1]}/{p[2]}' for p in g['parts']))}</td></tr>")
    head = f"<p style='font-size:12.5px;color:var(--muted);margin:0 0 6px'>기준일 {h(snap['asof'])} · 최근 120일 공고 {snap['count']}건 · 비교 기록 {snap['corpus']}건. 점수는 경쟁 강도·적합도·관계·규모·준비 기간 합계(정량점수·투입 여력은 스튜디오에서 보정).</p>"
    return head + ('<div class="tbl-wrap"><table class="tbl"><thead><tr><th>판단</th><th>공고</th><th>예상 경쟁사(유사 수주)</th><th>낙찰률 중앙값</th><th>점수 구성</th></tr></thead>'
                   f'<tbody>{"".join(rows)}</tbody></table></div>')


def rfp_brief(limit=8):
    """RFP 요약본(⑥, 2026-11-30) - 공개 제안요청서를 무료 AI로 미리 읽어 둔 결과. 스튜디오 시작 때 그대로 붙여 쓴다."""
    try:
        rows = [json.loads(l) for l in (HERE / "history" / "rfp_analysis.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    except (OSError, ValueError):
        rows = []
    rows = [r for r in rows if isinstance(r.get("ai"), dict)]
    rows.sort(key=lambda r: r.get("d") or "", reverse=True)
    if not rows:
        return '<p style="color:var(--muted);font-size:13px">데이터 준비 중</p>'
    def li(v):
        if isinstance(v, list):
            v = " · ".join(str(x) for x in v[:5])
        return h(str(v or "")[:220]) or "-"
    out = []
    for r in rows[:limit]:
        a = r["ai"]
        u = r.get("u") or ""
        t = h(r.get("t", ""))
        if u.startswith("https://"):
            t = f'<a href="{h(u)}" target="_blank" rel="noopener noreferrer">{t}</a>'
        out.append("<details style='margin:6px 0;padding:8px 12px;border:1px solid var(--border);border-radius:10px'>"
                   f"<summary style='cursor:pointer'><b>{t}</b> <span style='font-size:12px;color:var(--muted)'>{h(r.get('o', ''))} · 공고 {h(r.get('d', ''))} · 분석 {h(r.get('at', ''))}</span></summary>"
                   "<table class='tbl' style='font-size:12.5px;margin-top:6px'><tbody>"
                   + "".join(f"<tr><th style='white-space:nowrap'>{k}</th><td>{li(a.get(f))}</td></tr>" for k, f in
                             [("대상", "target"), ("규모·인원", "headcount"), ("방식", "format"), ("기간·시수", "period"), ("예산", "budget"),
                              ("과업 요구", "requirements"), ("참가 자격", "qualifications"), ("평가 기준", "evaluation"), ("산출물", "deliverables"), ("승부 포인트", "pitch")])
                   + "</tbody></table><p style='font-size:12px;color:var(--muted);margin:4px 0 0'>스튜디오 시작 때 이 요약을 그대로 붙여 넣으면 분석 단계를 건너뛸 수 있습니다(AI 초안 — 원문 확인 후 사용).</p></details>")
    return "".join(out)


def build(sec):
    d = _load()
    runs, idea = d.get("runs", []), d.get("ideas", [])
    return (sec("제안서 스튜디오 — 실행 방법", "RFP를 올리면 분석·기획·집필·디자인·점검까지 장별 승인으로 완성합니다.", guide())
            + sec("RFP 요약본 (자동)", "새 연수 제안요청서를 매일 미리 읽어 과업·평가 기준·필수 요건을 정리해 둡니다. 펼쳐서 확인하세요.", rfp_brief())
            + sec("입찰 레이더", "최근 공고를 입찰 판단 점수 순으로. 공고를 골라 스튜디오에서 프로젝트를 시작하면 이 전략 묶음이 함께 들어갑니다.", radar())
            + sec("점검 점수판", "형식 요건 준비도(목차·필수 요구·쪽수·빈칸·모호표현·수치). 90점 이상 + 필수 수정 0건이 제출 기준.", scoreboard(runs))
            + sec("생성 이력·내려받기", "버전(테마·형식)별 결과 파일. 링크는 비공개 저장소로 연결됩니다(로그인 필요).", history(runs))
            + sec("전략 아이디어판", "사업별 차별화 아이디어와 채택 여부. 다음 제안서 기획 때 재사용합니다.", ideas(idea))
            + sec("테마 미리보기", "실행 때 고를 수 있는 디자인 테마. 테마는 계속 늘려 갑니다.", theme_preview()))


if __name__ == "__main__":
    print(build(lambda t, d, b: f"<h3>{h(t)}</h3><p>{h(d)}</p>{b}")[:400])
