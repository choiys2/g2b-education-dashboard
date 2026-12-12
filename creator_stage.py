#!/usr/bin/env python3
"""신규 기획 '교사 크리에이터 × 연수원 확성기' (사용자 지시 2026-12-12) — 관리 탭 두 곳.

  build_plan(sec)  : 경영 판단 › 2027 계획·예산 맨 위 — 비공개 strategy_room/creator_stage_plan.md(기획 원문) + 진행판
  build_watch(sec) : 교사 생태계 › '🛰️ 크리에이터 생태계 움직임' — 우리 진행판(비공개 flow_chain.json stage_plan)
                     + 틸더스·넥스트 그라운드·트라이팟·사내 CP A·교사 B 주간 움직임(history/creator_watch.enc.json, STRATEGY_KEY 복호화)
실명은 화면·저장소 어디에도 평문으로 두지 않는다(역할 이름만). 링크는 https + 허용 도메인만, 모든 글자 escape.
"""
import html
import json
import os
import re
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).parent
E = lambda s: html.escape(str(s if s is not None else ""))
SITE_OK = re.compile(r"^https://([a-z0-9-]+\.)*(tuilders\.com|vivagrownd\.com|trpd\.me|lopapps\.com|lovable\.app)(/[^\s\"'<>]*)?$", re.I)
ST_COL = {"완료": "#15803d", "진행": "#0f6cbd", "준비": "#b45309", "대기": "var(--muted)", "보류": "#b91c1c"}


def _private():
    env = os.environ.get("PRIVATE_DATA_DIR", "").strip()
    for d in ([Path(env)] if env else []) + [HERE / "_private", HERE / "private.local", HERE.parent / "vs-insight-private"]:
        if d.is_dir():
            return d
    return None


def _ptxt(rel):
    p = _private()
    try:
        return (p / rel).read_text(encoding="utf-8") if p else ""
    except OSError:
        return ""


def _md(t):
    """아주 작은 마크다운 → HTML(제목·목록·인용·굵게·코드 블록). 모든 글자 escape 후 굵게만 되살림."""
    out, ul, pre = [], False, False
    for ln in t.splitlines():
        if ln.startswith("```"):
            out.append("</pre>" if pre else "<pre class='cs-pre'>")
            pre = not pre
            continue
        if pre:
            out.append(E(ln))
            continue
        s = E(ln.strip())
        s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
        if ul and not re.match(r"^(\d+\)|-|\d+\.)\s", ln.strip()):
            out.append("</ul>")
            ul = False
        if not s:
            continue
        m = re.match(r"^(#{1,3})\s+(.*)", s)
        if m:
            lv = len(m.group(1))
            out.append(f"<h{lv + 2} class='cs-h'>{m.group(2)}</h{lv + 2}>")
        elif re.match(r"^(\d+\)|-|\d+\.)\s", ln.strip()):
            if not ul:
                out.append("<ul class='cs-ul'>")
                ul = True
            out.append("<li>" + re.sub(r"^(-|\d+\)|\d+\.)\s", "", s) + "</li>")
        elif s.startswith("&gt;"):
            out.append(f"<p class='cs-note'>{s[4:].strip()}</p>")
        else:
            out.append(f"<p>{s}</p>")
    if ul:
        out.append("</ul>")
    return "\n".join(out)


CSS = ("<style>.cs-doc{font-size:13.5px;line-height:1.65}.cs-doc .cs-h{margin:14px 0 6px}.cs-doc h3.cs-h{font-size:16px}.cs-doc h4.cs-h{font-size:14.5px}"
       ".cs-ul{margin:4px 0 8px;padding-left:20px}.cs-note{color:var(--muted);font-size:12.5px}.cs-pre{background:var(--surface-2);padding:10px;border-radius:8px;font-size:12px;overflow:auto}"
       ".cs-t{width:100%;border-collapse:collapse;font-size:13px}.cs-t th,.cs-t td{padding:6px 8px;border-bottom:1px solid var(--border);text-align:left;vertical-align:top}.cs-t th{font-size:12px;color:var(--muted)}"
       ".cs-s{font-size:12px;color:var(--muted)}.cs-k{display:flex;flex-wrap:wrap;gap:10px;margin:0 0 12px}.cs-k div{border:1px solid var(--border);border-radius:8px;padding:8px 12px;font-size:12.5px}.cs-k b{display:block;font-size:20px}"
       ".cs-cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:10px}.cs-c{border:1px solid var(--border);border-radius:10px;padding:10px 12px;font-size:12.5px}"
       ".cs-c h5{margin:0 0 4px;font-size:14px}.cs-c ul{margin:4px 0;padding-left:18px}.cs-new{color:#b45309;font-weight:700}.cs-spark{font-family:ui-monospace,monospace;letter-spacing:1px;color:var(--accent)}</style>")


def _flow():
    p = _private()
    try:
        return json.loads((p / "strategy_room/flow_chain.json").read_text(encoding="utf-8")) if p else {}
    except (OSError, ValueError):
        return {}


def board():
    F = _flow()
    items = F.get("stage_plan") or []
    if not items:
        return "<p style='color:var(--muted)'>데이터 준비 중</p>"
    rows = "".join(f"<tr><td>{x.get('phase')}단계</td><td><b>{E(x.get('item'))}</b></td><td>{E(x.get('owner'))}</td>"
                   f"<td><span style='color:{ST_COL.get(x.get('status'), 'inherit')};font-weight:700'>{E(x.get('status'))}</span></td><td>{E(x.get('due'))}</td></tr>" for x in items)
    done = sum(1 for x in items if x.get("status") == "완료")
    ev = (F.get("events") or [])
    evs = "".join(f"<li>{E(e.get('date'))} {E(e.get('name'))} — {e.get('n')}명(초 {e.get('elem')}·중 {e.get('mid')}·고 {e.get('high')})</li>" for e in ev[-4:])
    return (f"<p style='margin:0 0 6px;font-size:13px'>진행 {done}/{len(items)} 완료 · 상태는 채팅으로 알려 주시면 갱신합니다.</p>"
            f"<div class='tbl-wrap'><table class='cs-t'><thead><tr><th>단계</th><th>할 일</th><th>담당</th><th>상태</th><th>기한</th></tr></thead><tbody>{rows}</tbody></table></div>"
            + (f"<p style='margin:10px 0 2px;font-size:13px'><b>우리 무대 기록</b></p><ul class='cs-ul'>{evs}</ul>" if evs else ""))


def build_plan(sec):
    t = _ptxt("strategy_room/creator_stage_plan.md")
    if not t:
        return ""
    return CSS + sec("🎤 신규 기획 — 교사 크리에이터 × 연수원 확성기",
                     "교사는 아이디어 창조자, 연구회·틸더스·그라운드는 공방, 연수원은 무대·홍보·유통, 비상은 교과서·교육청·대형 사업으로 판을 키우는 구조입니다. "
                     "외부 움직임은 교사 생태계 › '🛰️ 크리에이터 생태계 움직임'에서 매주 봅니다.",
                     "<details open><summary style='cursor:pointer;font-weight:700'>진행판</summary>" + board() + "</details>"
                     + "<details><summary style='cursor:pointer;font-weight:700;margin-top:8px'>기획 원문 펼치기</summary><div class='cs-doc'>" + _md(t) + "</div></details>"
                     + "<p style='margin-top:8px'><button type='button' class='sm' onclick='admPane(\"cwatch\")'>🛰️ 생태계 움직임 보기 →</button></p>")


def _watch():
    key = os.environ.get("STRATEGY_KEY", "")
    p = HERE / "history" / "creator_watch.enc.json"
    if not key or not p.exists():
        return None
    try:
        import strategy_crypto
        return strategy_crypto.decrypt(json.loads(p.read_text(encoding="utf-8")), key)
    except Exception:  # noqa: BLE001
        return None


def _spark(hist, k):
    v = [h.get(k) or 0 for h in hist[-12:]]
    if not v:
        return ""
    bars = "▁▂▃▄▅▆▇█"
    m = max(v) or 1
    return "".join(bars[min(7, int(x / m * 7))] for x in v)


def build_watch(sec):
    W = _watch()
    head = sec("🗺️ 우리 진행판 — 교사 크리에이터 사업", "우리 쪽 움직임입니다. 아래는 같은 방향으로 움직이는 바깥 무대의 주간 변화입니다.", board())
    if not W:
        return CSS + head + sec("🛰️ 크리에이터 생태계 움직임", "", "<p style='color:var(--muted)'>데이터 준비 중 — 매주 월요일 갱신</p>")
    T = W.get("targets") or {}
    wk = (date.today() - timedelta(days=7)).isoformat()
    chg = sum(1 for t in T.values() for s in t.get("sites") or [] if (s.get("changed_at") or "") >= wk)
    nn = sum(1 for t in T.values() for x in t.get("news") or [] if x.get("d", "") >= wk)
    igs = sorted({h for t in T.values() for h in (t.get("ig") or {})})
    kpi = (f"<div class='cs-k'><div>추적 대상<b>{len(T)}</b></div><div>이번 주 사이트 변화<b>{chg}</b></div><div>최근 7일 뉴스 언급<b>{nn}</b></div>"
           f"<div>찾은 인스타그램 계정<b>{len(igs)}</b></div></div>")
    cards = []
    for t in T.values():
        sl = []
        for s in t.get("sites") or []:
            u = s.get("url", "")
            a = f"<a href='{E(u)}' target='_blank' rel='noopener noreferrer'>{E(re.sub(r'^https://', '', u)[:40])}</a>" if SITE_OK.match(u) else E(u[:40])
            if not s.get("ok"):
                sl.append(f"<li>{a} <span class='cs-s'>열리지 않음</span></li>")
                continue
            new = "".join(f"<div class='cs-new'>＋ {E(h)}</div>" for h in (s.get("new_heads") or [])[:4])
            fresh = " <span class='cs-new'>이번 주 바뀜</span>" if (s.get("changed_at") or "") >= wk else ""
            sl.append(f"<li>{a}{fresh}<div class='cs-s'>{E(s.get('title') or '')}{(' · ' + E(s['desc'][:70])) if s.get('desc') else ''}</div>{new}</li>")
        ig = []
        for hdl, m in (t.get("ig") or {}).items():
            link = f"<a href='https://www.instagram.com/{E(hdl)}/' target='_blank' rel='noopener noreferrer'>@{E(hdl)}</a>" if re.match(r"^[A-Za-z0-9._]{2,30}$", hdl) else E(hdl)
            if m and not m.get("err"):
                ig.append(f"<li>{link} 팔로워 {m.get('followers') or '-'} · 게시물 {m.get('posts') or '-'} · 최근 7일 {m.get('posts_7d', 0)}건</li>")
            else:
                ig.append(f"<li>{link} <span class='cs-s'>{E((m or {}).get('err') or '지표는 공식 연결 키가 있어야 자동 — 직접 확인')}</span></li>")
        nw = "".join(f"<li>{E(x.get('d', '')[5:])} " + (f"<a href='{E(x['u'])}' target='_blank' rel='noopener noreferrer'>{E(re.sub(r'<[^>]+>', '', x['t'])[:60])}</a>" if str(x.get("u", "")).startswith("https://") else E(re.sub(r'<[^>]+>', '', x['t'])[:60])) + "</li>"
                     for x in (t.get("news") or [])[:4])
        hist = t.get("hist") or []
        cards.append(f"<div class='cs-c'><h5>{E(t.get('label'))} <span class='cs-s'>{E(t.get('kind'))}</span></h5>"
                     + (f"<div class='cs-s'>12주 변화 <span class='cs-spark'>{_spark(hist, 'chg')}</span> · 뉴스 <span class='cs-spark'>{_spark(hist, 'news')}</span></div>" if len(hist) > 1 else "")
                     + (f"<b>사이트</b><ul>{''.join(sl)}</ul>" if sl else "") + (f"<b>인스타그램</b><ul>{''.join(ig)}</ul>" if ig else "")
                     + (f"<b>뉴스</b><ul>{nw}</ul>" if nw else "<div class='cs-s'>최근 90일 뉴스 없음</div>") + "</div>")
    return (CSS + head + sec("🛰️ 크리에이터 생태계 움직임 (매주 월요일)",
                             f"기준 {E(W.get('as_of'))}. 틸더스·넥스트 그라운드·트라이팟·사내 CP A·교사 B·우리 랩파티의 공개 사이트 변화, 뉴스 언급, 인스타그램 공개 지표입니다. "
                             "공개된 활동만 보고 게시물 본문은 저장하지 않습니다. 새 대상은 채팅으로 추가합니다.",
                             kpi + "<div class='cs-cards'>" + "".join(cards) + "</div>"))
