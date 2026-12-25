#!/usr/bin/env python3
"""관리 › 교사 생태계 › '🌉 샘브릿지 ver2' 칸 (사용자 지시 2026-12-24, 위치·데이터 범위 사용자 확인 뒤 제작).

신입 교사(임용 1~8년차) 발굴·육성·네트워크 사업의 전략·진행판·볼 데이터·서비스 연계 요청안·바로 가기.
- 내부 자료(방향 원문·목표·실적·단계·대학·측정표)는 모두 비공개 저장소 strategy_room/sambridge_v2.{md,json} 에서만 읽는다.
  이 공개 파일에는 내용이 없다. 실명은 적지 않는다(역할로). 외부 AI 사용 없음, 비용 0, 규칙 기반.
- 자동 데이터: 공개 입찰(history/training_bids.jsonl) 중 신입·신규 교사 연수 공고 신호.
- 서비스 내부 수치(샘보드·샘포트·연구대회)는 API 가 없어 직접 입력(채팅)·집계 파일 요청으로 채운다.
- 링크는 https + claude.ai/나라장터만, 모든 글자 escape. 결과는 관리 암호문 안에만 실린다.
"""
import json
import re
from datetime import date, datetime, timedelta
from pathlib import Path

import creator_stage as cs
import ring_diagram as rd

HERE = Path(__file__).parent
E = cs.E
KW = re.compile(r"신규\s?교사|신입\s?교사|초임|저경력|예비\s?교사|신규\s?교원|신임\s?교원|임용\s?(전|후)|교직\s?입문|(?<!고)교생|교사\s?멘토|멘토\s?교사|1~8년차")
LINK_OK = re.compile(r"^https://(claude\.ai|www\.g2b\.go\.kr)/[^\s\"'<>]*$")
ST = {"완료": "#15803d", "진행": "#0f6cbd", "준비": "#b45309", "대기": "var(--muted)", "보류": "#b91c1c",
      "검토": "#b45309", "후속 검토": "#b45309", "협의": "#0f6cbd"}


def _json():
    p = cs._private()
    try:
        return json.loads((p / "strategy_room/sambridge_v2.json").read_text(encoding="utf-8")) if p else {}
    except (OSError, ValueError):
        return {}


def _won(a):
    try:
        a = float(a)
    except (TypeError, ValueError):
        return "-"
    return f"{a / 1e8:.2f}억" if a >= 1e8 else f"{a / 1e4:,.0f}만"


def _kpis(D):
    tg = {t.get("year"): t for t in D.get("targets") or []}
    act = D.get("actual") or {}
    t27 = (tg.get(2027) or {}).get("n")
    found = act.get("신입 교사 발굴(명)")
    box = []
    if t27:
        pct = f" ({found / t27 * 100:.0f}%)" if isinstance(found, (int, float)) and t27 else ""
        box.append(f"<div><b>{E(found if found is not None else '입력 전')}{'명' if found is not None else ''} / {E(t27)}명{E(pct)}</b>"
                   f"<span class='cs-s'>2027 신입 교사 발굴(구상치, 확정 목표 아님)</span></div>")
    for k, v in act.items():
        if k.startswith("신입 교사 발굴"):
            continue
        box.append(f"<div><b>{E(v) if v is not None else '입력 전'}</b><span class='cs-s'>{E(k)}</span></div>")
    ramp = " → ".join(f"{E(t.get('year'))} {E(t.get('n'))}명" for t in D.get("targets") or [])
    return f"<div class='cs-k'>{''.join(box)}</div>" + (f"<p class='cs-s' style='margin:0 0 10px'>규모 구상: {ramp}</p>" if ramp else "")


def _ring(D):
    """순환 도식 — 단계 이름·설명은 비공개 json 의 cycle, 숫자는 actual(직접 입력)에서만."""
    act = D.get("actual") or {}
    tg = {t.get("year"): t.get("n") for t in D.get("targets") or []}
    N = []
    for i, x in enumerate(D.get("cycle") or [], 1):
        v, goal = act.get(x.get("key")), x.get("goal")
        num = isinstance(v, (int, float))
        N.append(dict(n=i, t=x.get("t"), v=f"{v:,}{x.get('unit') or ''}" if num else "–",
                      st="none" if not num else "warn" if goal and v < goal else "ok",
                      body=(f"<p>{E(x.get('what'))}</p><dl><dt>보는 숫자</dt><dd>{E(x.get('key'))}"
                            + (f" · 구상 {E(goal)}{E(x.get('unit'))}" if goal else "") + f"</dd><dt>다음 행동</dt><dd><b>{E(x.get('do'))}</b></dd></dl>")))
    if len(N) < 3:
        return ""
    empty = sum(1 for x in N if x["st"] == "none")
    note = (f"<p class='cs-s'>{len(N)}단계 중 {empty}단계가 아직 숫자 입력 전입니다(점선). 숫자를 채팅으로 주시면 채워집니다.</p>" if empty else "")
    return rd.ring("sbRing", N, "신입 교사 네트워크", f"2027 구상 {tg[2027]}명" if tg.get(2027) else "",
                   {"ok": "진행", "warn": "구상 미달"}) + note


def _stages(D):
    items = D.get("stages") or []
    if not items:
        return "<p style='color:var(--muted)'>데이터 준비 중</p>"
    today = date.today().isoformat()[:7]
    rows = ""
    for x in items:
        late = x.get("status") in ("준비", "대기") and (x.get("due") or "9999") < today
        rows += (f"<tr><td>{E(x.get('phase'))}단계</td><td><b>{E(x.get('item'))}</b></td><td>{E(x.get('owner'))}</td>"
                 f"<td><span style='color:{ST.get(x.get('status'), 'inherit')};font-weight:700'>{E(x.get('status'))}</span></td>"
                 f"<td>{E(x.get('due'))}{' ⚠️ 기한 지남' if late else ''}</td></tr>")
    done = sum(1 for x in items if x.get("status") == "완료")
    nxt = next((x for x in items if x.get("status") not in ("완료",)), None)
    head = f"<p style='margin:0 0 6px;font-size:13px'>진행 {done}/{len(items)} 완료" + (f" · 지금 단계: <b>{E(nxt.get('phase'))}단계</b>" if nxt else "") + " · 상태는 채팅으로 알려 주시면 갱신합니다.</p>"
    return head + ("<div class='tbl-wrap'><table class='cs-t'><thead><tr><th>단계</th><th>할 일</th><th>담당</th><th>상태</th><th>기한</th></tr></thead>"
                   f"<tbody>{rows}</tbody></table></div>")


def _signals():
    """공개 입찰 중 신입·신규 교사 연수 신호(최근 공고순). 자동."""
    p = HERE / "history" / "training_bids.jsonl"
    rows = []
    try:
        for ln in p.read_text(encoding="utf-8").splitlines():
            if not ln.strip():
                continue
            try:
                r = json.loads(ln)
            except ValueError:
                continue
            if KW.search(str(r.get("t") or "")) and ("교육" in str(r.get("o") or "")):
                rows.append(r)
    except OSError:
        return "<p style='color:var(--muted)'>데이터 준비 중</p>"
    rows.sort(key=lambda r: str(r.get("d") or ""), reverse=True)
    if not rows:
        return "<p style='color:var(--muted)'>최근 신입·신규 교사 관련 공고가 없습니다.</p>"
    cut = (date.today() - timedelta(days=90)).isoformat()
    recent = [r for r in rows if str(r.get("d") or "") >= cut]
    tr = ""
    for r in rows[:12]:
        u = str(r.get("u") or "")
        link = f"<a href='{E(u)}' target='_blank' rel='noopener noreferrer'>공고</a>" if LINK_OK.match(u) else ""
        tr += (f"<tr><td>{E(r.get('d'))}</td><td>{E(r.get('o'))}</td><td>{E(r.get('t'))}</td>"
               f"<td style='text-align:right'>{_won(r.get('a'))}</td><td>{link}</td></tr>")
    big = sum(1 for r in recent if (r.get("a") or 0) >= 3.5e8)
    return (f"<p style='margin:0 0 6px;font-size:13px'>최근 90일 <b>{len(recent)}건</b>(전체 {len(rows)}건)"
            + (f" · 3.5억 이상 {big}건" if big else "")
            + " — 교육청이 신입 교사 연수를 직접 발주하는 흐름입니다. 대학·교사 중심 모델과 겹치는지 보는 신호입니다.</p>"
            "<div class='tbl-wrap'><table class='cs-t'><thead><tr><th>공고일</th><th>기관</th><th>사업명</th><th>금액</th><th></th></tr></thead>"
            f"<tbody>{tr}</tbody></table></div>")


def _univ(D):
    us = D.get("universities") or []
    if not us:
        return "<p style='color:var(--muted)'>데이터 준비 중</p>"
    tr = "".join(f"<tr><td><b>{E(u.get('name'))}</b></td><td>{E(u.get('region'))}</td>"
                 f"<td><span style='color:{ST.get(u.get('status'), 'inherit')};font-weight:700'>{E(u.get('status'))}</span></td><td>{E(u.get('note'))}</td></tr>" for u in us)
    return ("<div class='tbl-wrap'><table class='cs-t'><thead><tr><th>대학</th><th>지역</th><th>단계</th><th>메모</th></tr></thead>"
            f"<tbody>{tr}</tbody></table></div>")


def _measures(D):
    ms = D.get("measures") or []
    if not ms:
        return "<p style='color:var(--muted)'>데이터 준비 중</p>"
    col = {"자동": "#15803d", "직접": "#0f6cbd", "서비스": "#b45309"}
    tr = ""
    for m in ms:
        s = str(m.get("source") or "")
        c = next((v for k, v in col.items() if k in s), "inherit")
        tr += (f"<tr><td><b>{E(m.get('area'))}</b></td><td>{E(m.get('metric'))}</td>"
               f"<td><span style='color:{c};font-weight:700'>{E(s)}</span></td><td>{E(m.get('cycle'))}</td><td>{E(m.get('why'))}</td></tr>")
    api = D.get("api_request") or []
    req = ("<details style='margin-top:10px'><summary style='cursor:pointer;font-weight:700'>서비스 팀에 요청할 집계 규격(복사해서 전달)</summary>"
           "<pre class='cs-pre'>" + E("\n".join(f"- {x}" for x in api)) + "</pre></details>") if api else ""
    return ("<div class='tbl-wrap'><table class='cs-t'><thead><tr><th>영역</th><th>볼 지표</th><th>가져오는 방법</th><th>주기</th><th>왜 보나</th></tr></thead>"
            f"<tbody>{tr}</tbody></table></div>"
            "<p class='cs-s' style='margin-top:6px'>서비스 내부 수치(샘보드·샘포트·연구대회)는 이 대시보드에 연결된 API가 없어 '직접 입력' 또는 '집계 파일 요청'으로 채웁니다. "
            "집계 숫자만 받고 교사 개인정보는 받지 않습니다.</p>" + req)


def _links(D):
    b = []
    for x in D.get("links") or []:
        u = str(x.get("url") or "")
        if LINK_OK.match(u):
            b.append(f"<a class='sm' href='{E(u)}' target='_blank' rel='noopener noreferrer'>{E(x.get('label'))} ↗</a>")
    for k, lab in (("ipool", "🎓 우리 강사 지도"), ("cwatch", "🛰️ 크리에이터·교사 블로거"), ("pulse", "🏛️ 교사 생태계 한 칸"), ("rebuy", "🔁 재구매 후보·🗺️ 교육청 접점 지도"), ("plan", "📅 2027 계획·예산")):
        b.append(f"<button type='button' class='sm' onclick='admPane(\"{k}\")'>{lab} →</button>")
    return "<div style='display:flex;flex-wrap:wrap;gap:8px'>" + "".join(b) + "</div>"


def build(sec=None):
    D = _json()
    txt = cs._ptxt("strategy_room/sambridge_v2.md")
    if not D and not txt:
        return ""
    sec = sec or (lambda t, s, b: f"<section><h3>{t}</h3><p>{s}</p>{b}</section>")
    as_of = D.get("as_of") or ""
    out = cs.CSS
    out += sec("🌉 샘브릿지 ver2 — 신입 교사 발굴·육성·네트워크",
               f"연수 강사 확보가 아니라 임용 1~8년차 신입 교사를 키우고 비바샘 서비스와 잇는 사업. 기준일 {E(as_of)} · 내부 자료(비밀번호 뒤) · 구상 수치는 확정 목표 아님",
               _kpis(D) + _ring(D) + "<details open><summary style='cursor:pointer;font-weight:700'>단계별 진행판</summary>" + _stages(D) + "</details>")
    if txt:
        out += sec("🧭 전략 한 장", "관점 전환·서비스 연결·육성 방식·교수 피드백(기여도 측정 설계)·3자산",
                   "<div class='cs-doc'>" + cs._md(txt) + "</div>")
    out += sec("📊 볼 데이터와 가져오는 방법", "영역별 지표 · 자동 / 직접 입력 / 서비스 팀 집계 요청", _measures(D))
    out += sec("📡 공개 신호 — 신입·신규 교사 연수 공고", "공개 입찰에서 매일 갱신(교육 기관 발주만)", _signals())
    out += sec("🏫 대학 협력", "충청권 연계 검토·대구 후속 검토", _univ(D))
    out += sec("🔗 볼 페이지 바로 가기", "백서·연결 칸", _links(D))
    return out


if __name__ == "__main__":
    print(len(build()))
