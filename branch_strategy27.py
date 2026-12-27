#!/usr/bin/env python3
"""
🔒 관리 탭 '총판 성적표' 아래 '2027 지사 전략·KPI' 묶음 (2026-11-30 사용자 지시)

  원자료: 비공개 저장소 branch/strategy_2027.json (2027 권역별 지사장 회의 발표 자료 수치화)
          - 지사 평가 기준·목표 부수·지사 이벤트 규모가 들어 있어 공개 저장소에 두지 않는다.
            배포 때 _private/ 로 내려받아 관리 비밀번호 암호문 안에만 싣는다.
  구성: ① 평가 KPI 표 + 점수 시뮬레이터 ② 브랜드별 목표·영업 포인트 ③ 인정교과서 × 지사 · 비바샘 가입률 · 교원연수 연계
        ④ 2027 실행 캘린더 + 교과서 실적 요약 ⑤ 시도별 목표 입력 틀(지사별 실적 자료가 오면 채움)
"""
import html
import json
from datetime import date, datetime, timedelta
from pathlib import Path

HERE = Path(__file__).parent
E = html.escape


def R(t):
    """자료 문장: 전부 이스케이프하고 굵은 글씨(<b>·<strong>)만 되살린다."""
    s = html.escape(str(t))
    for x in ("b", "strong"):
        s = s.replace(f"&lt;{x}&gt;", f"<{x}>").replace(f"&lt;/{x}&gt;", f"</{x}>")
    return s


NOTE = "color:var(--muted);font-size:12.5px;"
CAT_C = {"교과서": "#2563eb", "교재": "#10b981", "소통": "#8b5cf6", "보상": "#f59e0b"}
GRP_C = {"신간": "#ef4444", "육성": "#10b981", "메가": "#2563eb", "신규": "#8b5cf6", "선택과 집중": "#0ea5e9"}


def load():
    try:
        d = __import__("strategy_room")._private()
    except Exception:  # noqa: BLE001
        d = None
    for base in ([d] if d else []) + [HERE / "_private", HERE / "private.local"]:
        f = base / "branch" / "strategy_2027.json"
        if f.is_file():
            return json.loads(f.read_text(encoding="utf-8"))
    return None


def _summary():
    try:
        return json.loads((HERE / "static_data" / "branch_summary.json").read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return {}


def _h(t, s=""):
    return f"<h4 style='margin:16px 0 6px;font-size:14px;'>{E(t)}{f' <span style={chr(39)}{NOTE}font-weight:500;{chr(39)}>{E(s)}</span>' if s else ''}</h4>"


def _tile(lab, val, sub=""):
    return (f"<div style='padding:10px 12px;border:1px solid var(--border);border-radius:10px;min-width:0;'><div style='{NOTE}'>{E(lab)}</div>"
            f"<div style='font-size:21px;font-weight:800;line-height:1.3;'>{val}</div><div style='{NOTE}'>{E(sub)}</div></div>")


def _grid(*cols, minw=300):
    return (f"<div style='display:grid;grid-template-columns:repeat(auto-fit,minmax(min({minw}px,100%),1fr));gap:14px;'>"
            + "".join(f"<div style='min-width:0;'>{c}</div>" for c in cols) + "</div>")


def _box(t):
    return f"<div style='margin-top:10px;padding:10px 12px;border-left:3px solid var(--accent);background:var(--surface-2);border-radius:6px;font-size:13px;line-height:1.65;'>{t}</div>"


def _eval(D):
    ev = D["eval"]
    rows = ""
    for g in ev["groups"]:
        for i, it in enumerate(g["items"]):
            head = (f"<td rowspan='{len(g['items'])}' style='vertical-align:top;'><b>{E(g['name'])}</b><div style='{NOTE}'>{g['w']}% · {E(g['desc'])}</div></td>" if i == 0 else "")
            tag = " <span style='font-size:11px;padding:0 6px;border-radius:999px;background:#ef444422;color:#ef4444;font-weight:700;'>신간</span>" if it.get("new") else ""
            rows += (f"<tr>{head}<td>{E(it['name'])}{tag}<div style='{NOTE}'>{E(it['desc'])}</div></td><td class='num'><b>{it['w']}%</b></td>"
                     f"<td class='num'><input type='number' min='0' max='200' step='1' value='100' data-bs27='{E(it['k'])}' data-w='{it['w']}' "
                     f"style='width:70px;padding:3px 6px;border:1px solid var(--border);border-radius:6px;background:var(--surface);color:var(--text);text-align:right;'> %</td>"
                     f"<td class='num' data-bs27o='{E(it['k'])}'>{it['w']:.1f}</td></tr>")
    bar = "".join(f"<span title='{E(it['name'])} {it['w']}%' style='flex:{it['w']};background:{'#ef4444' if it.get('new') else ('#2563eb' if g['w'] == 80 else '#8b5cf6')};opacity:{0.95 - j * 0.12:.2f};"
                  f"color:#fff;font-size:11px;font-weight:700;display:flex;align-items:center;justify-content:center;white-space:nowrap;overflow:hidden;'>{E(it['name'])} {it['w']}</span>"
                  for g in ev["groups"] for j, it in enumerate(g["items"]))
    return (_h("① 2027 지사 평가 기준", ev["note"])
            + f"<div style='display:flex;height:26px;border-radius:8px;overflow:hidden;gap:2px;margin:4px 0 10px;'>{bar}</div>"
            + "<div class='bs27-sim' style='overflow-x:auto;'><table class='tbl' style='width:100%;font-size:13px;'><thead><tr><th>구분</th><th>항목</th><th>가중치</th><th>달성률 입력</th><th>환산 점수</th></tr></thead>"
            + f"<tbody>{rows}</tbody><tfoot><tr><td colspan='4' style='text-align:right;'><b>합계(100점 만점)</b></td><td class='num'><b data-bs27t style='font-size:16px;'>100.0</b></td></tr></tfoot></table>"
            + f"<p style='{NOTE}margin:6px 0 0;'>시뮬레이터 가정: 환산 점수 = 가중치 × min(달성률, 100%)(초과 달성 가산은 발표 자료에 없어 넣지 않음). 지사 면담·목표 협의 때 '어느 항목 1%p가 몇 점인지' 보는 용도.</p></div>"
            + (_box(R(ev["read"])) if ev.get("read") else ""))


def _brands(D):
    cards = ""
    for b in D["brands"]:
        c = GRP_C.get(b["group"], "#64748b")
        tg = " · ".join(f"{E(k)} <b>{v:,}{E(b.get('unit', ''))}</b>" for k, v in b.get("targets", []))
        cards += (f"<div style='border:1px solid var(--border);border-top:3px solid {c};border-radius:10px;padding:10px 12px;min-width:0;'>"
                  f"<div style='display:flex;gap:6px;align-items:center;flex-wrap:wrap;'><span style='font-size:11px;padding:0 7px;border-radius:999px;background:{c}22;color:{c};font-weight:700;'>{E(b['group'])}</span>"
                  f"<b style='font-size:13.5px;'>{E(b['name'])}</b><span style='{NOTE}'>{E(b['level'])}</span></div>"
                  + (f"<div style='margin:6px 0;font-size:13px;'>🎯 {tg}</div>" if tg else "")
                  + f"<div style='font-size:12.5px;line-height:1.6;margin-top:4px;'>{E(b['point'])}</div>"
                  + f"<div style='{NOTE}margin-top:4px;'>본사 지원: {E(b.get('support', ''))}</div>"
                  + (f"<div style='{NOTE}margin-top:2px;'>환산: {E(b['rule'])}</div>" if b.get("rule") else "")
                  + (f"<div style='margin-top:6px;font-size:12px;padding:4px 8px;border-radius:6px;background:#f59e0b1f;color:#b45309;'>🔒 {E(b['secret'])}</div>" if b.get("secret") else "")
                  + "</div>")
    return (_h("② 브랜드별 목표·영업 포인트")
            + f"<div style='display:grid;grid-template-columns:repeat(auto-fit,minmax(min(280px,100%),1fr));gap:10px;'>{cards}</div>")


def _link(D, S):
    A, V = D["approved_tb"], D["vivasam"]
    by = {r["sido"]: r for r in S.get("by_sido", [])}
    rows = ""
    for r in A["rows"]:
        kp = sum(by.get(s, {}).get("교판", 0) for s in r["sido"])
        rows += (f"<tr><td><b>{E('·'.join(r['sido']))}</b></td><td class='num'>{r['n']}</td><td style='font-size:12.5px;'>{E(r['items'])}</td>"
                 f"<td>{E(r['when'])}</td><td class='num'>{kp or '-'}</td></tr>")
    tot = sum(r["n"] for r in A["rows"])
    gap = V["target"] - V["now"]
    pct = V["now_pct"] / 100
    gauge = (f"<div style='position:relative;height:18px;background:var(--surface-2);border-radius:9px;overflow:hidden;margin:6px 0;'>"
             f"<span style='position:absolute;left:0;top:0;bottom:0;width:{pct * 100:.1f}%;background:var(--accent);'></span>"
             f"<span style='position:absolute;left:{V['target_pct']}%;top:-2px;bottom:-2px;width:2px;background:#ef4444;'></span></div>"
             f"<div style='{NOTE}display:flex;justify-content:space-between;'><span>현재 {V['now_pct']}% ({V['now']:,}명)</span><span style='color:#ef4444;'>목표 {V['target_pct']}% ({V['target']:,}명)</span></div>")
    steps = "".join(f"<li><b>{E(a)}</b> — {E(b)} <span style='{NOTE}'>({E(c)})</span></li>" for a, b, c in V["steps"])
    link = "".join(f"<li>{E(x)}</li>" for x in A["link"])
    viva = (f"<div style='border:1px solid var(--border);border-radius:10px;padding:10px 12px;'><b>비바샘 초등 교사 가입률</b> <span style='{NOTE}'>모수 {V['base']:,}명 · {E(V['cycle'])}</span>{gauge}"
            f"<div style='font-size:13px;margin-top:6px;'>남은 격차 <b>{gap:,}명</b> = 지사 1곳(교판 {S.get('by_sido') and sum(x.get('교판', 0) for x in S['by_sido']) or '-'}곳 기준) 평균 "
            f"<b>{gap / max(1, sum(x.get('교판', 0) for x in S.get('by_sido', [])) ):,.0f}명</b> · 분기당 약 {gap / 4:,.0f}명</div>"
            f"<ol style='margin:8px 0 0 18px;padding:0;font-size:12.5px;line-height:1.7;'>{steps}</ol></div>")
    return (_h("③ 인정교과서 × 지사 · 비바샘 가입률 · 교원연수 연계", A["note"])
            + _grid(f"<div style='overflow-x:auto;'><table class='tbl' style='width:100%;font-size:13px;'><thead><tr><th>교육청</th><th>책</th><th>학교급·과목</th><th>승인(예정)</th><th>교판 지사</th></tr></thead>"
                    f"<tbody>{rows}</tbody><tfoot><tr><td><b>합계</b></td><td class='num'><b>{tot}</b></td><td colspan='3' style='{NOTE}'>기준일 {E(D['as_of'])} · 교판 지사 수는 지사 주소록(시도별)</td></tr></tfoot></table></div>",
                    viva, minw=340)
            + _box("<b>교원연수(우리 셀) 연계 — 발표에서 본사 창구로 지목됨</b><ul style='margin:4px 0 0 18px;padding:0;'>" + link + "</ul>"
                   + (f"<div style='margin-top:6px;'><b>제안</b> {R(A['proposal'])}</div>" if A.get("proposal") else "")))


def _calendar(D):
    today = (datetime.utcnow() + timedelta(hours=9)).date()
    items = sorted(D["calendar"], key=lambda x: x[0])
    li = ""
    for d, t, c in items:
        dd = date.fromisoformat(d)
        past = dd < today
        soon = 0 <= (dd - today).days <= 30
        col = CAT_C.get(c, "#64748b")
        li += (f"<li style='display:flex;gap:8px;align-items:baseline;padding:3px 0;{'opacity:.45;' if past else ''}{'font-weight:700;' if soon else ''}'>"
               f"<span style='width:78px;flex:none;font-variant-numeric:tabular-nums;'>{dd.strftime('%y.%m.%d')}</span>"
               f"<span style='font-size:11px;padding:0 6px;border-radius:999px;background:{col}22;color:{col};flex:none;'>{E(c)}</span><span>{E(t)}{' 🔜' if soon else ''}</span></li>")
    T, R = D["textbook_review"], D["rewards"]
    tb = (f"<div style='display:grid;grid-template-columns:repeat(3,1fr);gap:8px;'>{_tile('지킨다', str(T['keep']), '현재 1위 과목')}{_tile('뒤집는다', str(T['flip']), '현재 2위 과목')}{_tile('넓힌다', str(T['expand']), '미출원 검토')}</div>"
          f"<div style='font-size:12.5px;line-height:1.7;margin-top:8px;'>{E(T['share'])}<br>· 방어: {E(T['keep_note'])}<br>· 전환: {E(T['flip_note'])}<br>· 확장: {E(T['expand_note'])}</div>"
          f"<p style='{NOTE}'>과목별 상세는 '3년차 교과서' 칸.</p>"
          f"<div style='margin-top:8px;font-size:12.5px;line-height:1.7;'><b>보상</b><br>· {E(R['award'])}<br>· {E(R['workshop'])}<br>· 🔒 {E(R['event'])}</div>"
          f"<div style='margin-top:8px;font-size:12.5px;line-height:1.7;'><b>지사 공지 5</b><ol style='margin:2px 0 0 18px;padding:0;'>" + "".join(f"<li>{E(n)}</li>" for n in D["notices"]) + "</ol></div>")
    return (_h("④ 2027 실행 캘린더 · 교과서 실적", "굵게 = 30일 안 · 흐리게 = 지난 일정")
            + _grid(f"<ul style='list-style:none;margin:0;padding:0;font-size:12.5px;'>{li}</ul>", tb, minw=320))


def _targets(D, S):
    bt = D.get("branch_targets") or {}
    sidos = S.get("by_sido", [])
    tot = sum(x.get("교판", 0) for x in sidos) or 1
    tg = {b["name"]: dict(b.get("targets", [])) for b in D["brands"]}
    cols = D.get("target_cols", [])
    gap = D["vivasam"]["target"] - D["vivasam"]["now"]
    rows = ""
    for x in sidos:
        s, k = x["sido"], x.get("교판", 0)
        sh = k / tot
        real = bt.get(s, {})
        cell = lambda key, est: (f"<b>{real[key]:,}</b>" if key in real else f"<span style='color:var(--muted);'>{est:,.0f}*</span>")
        rows += (f"<tr><td>{E(s)}</td><td class='num'>{x.get('학판', 0)}</td><td class='num'>{k}</td><td class='num'>{sh * 100:.1f}%</td>"
                 + "".join(f"<td class='num'>{cell(c['key'], (gap if c.get('viva') else tg.get(c.get('brand'), {}).get(c.get('lv'), 0)) * sh)}</td>" for c in cols)
                 + f"<td>{E(real.get('memo', '실적 자료 대기'))}</td></tr>")
    return (_h("⑤ 시도별 목표 틀", "지사별 목표·실적 자료가 오면 이 칸이 실제 값으로 바뀝니다")
            + "<div style='overflow-x:auto;'><table class='tbl' style='width:100%;font-size:12.5px;'><thead><tr><th>시도</th><th>학판</th><th>교판</th><th>교판 비중</th>"
            + "".join(f"<th>{E(c['label'])}</th>" for c in cols) + "<th>상태</th></tr></thead>"
            + f"<tbody>{rows}</tbody></table></div>"
            + f"<p style='{NOTE}margin-top:6px;'>* 추정: 전사 목표 × 시도별 교판 지사 수 비중(학교 수·시장 규모 미반영 단순 안분). 실제 지사 목표는 본사 '지역별 목표 설정' 결과를 비공개 저장소 branch/strategy_2027.json 의 branch_targets 에 넣으면 굵은 실제 값으로 표시됩니다.</p>")


def build(sec):
    D = load()
    if not D:
        return ""
    S = _summary()
    tg = {b["name"]: b.get("targets", []) for b in D["brands"]}
    newk = [it for g in D["eval"]["groups"] for it in g["items"] if it.get("new")]
    bt = lambda n: (f"{sum(v for _, v in tg.get(n, [])) / 10000:g}만 부", " · ".join(f"{k} {v / 10000:g}만" for k, v in tg.get(n, [])))
    head = ("<div style='display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:8px;'>"
            + _tile("평가 중 신간 브랜드", f"{sum(i['w'] for i in newk)}%", " · ".join(f"{i['name']} {i['w']}" for i in newk))
            + _tile("인정교과서 출원", f"{sum(r['n'] for r in D['approved_tb']['rows'])}책", D["approved_tb"].get("tile", ""))
            + _tile("비바샘 초등 가입률", f"{D['vivasam']['now_pct']}% → {D['vivasam']['target_pct']}%", f"+{D['vivasam']['target'] - D['vivasam']['now']:,}명")
            + "".join(_tile(f"{n} 2027 목표", *bt(n)) for n in tg if tg[n])
            + "</div>"
            + "<ul style='margin:10px 0 0 18px;padding:0;font-size:13px;line-height:1.7;'>" + "".join(f"<li>{E(x)}</li>" for x in D["headline"]) + "</ul>")
    body = head + _eval(D) + _brands(D) + _link(D, S) + _calendar(D) + _targets(D, S) + f"<p style='{NOTE}margin-top:10px;'>출처: {E(D['source'])} · 기준 {E(D['as_of'])}</p>"
    return sec("🏢 2027 지사 전략·KPI", "지사장 회의 발표 — 평가 기준·브랜드 목표·인정교과서·실행 일정", body)
