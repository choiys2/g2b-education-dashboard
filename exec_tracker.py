#!/usr/bin/env python3
"""
2027 CG 실행안 원장(관리 › 경영 판단 › 📅 시계열 원장 안, 2026-12-20) — 셀별 실행안(핵심 과제·KPI·분기 흐름)을 과제 단위로 쪼개
상태·진행률·실적을 날짜별로 누적한다. 원본 정리본은 비공개 strategy_room/cg_plan_2027.json(내부 자료 — 외부 AI 금지).

- 과제 목록(registry): 계획 파일에서 자동 생성 → 원장에 암호문으로 날짜별 보존(계획이 바뀐 이력도 남음).
- 상태 갱신: 사용자가 채팅으로 알려 주면 Claude 가 아래 명령으로 암호문 한 줄을 추가(공개키 암호화, 평문 없음).
      python exec_tracker.py list                       # 과제 id 목록(내용은 출력하지 않고 id·종류만)
      python exec_tracker.py set <과제id> <상태> <진행률> [메모] [YYYY-MM-DD]
      상태: not_started | on_track | at_risk | delayed | done      KPI 실적은 메모에 '실적 값' 으로
- 화면은 data_ledger.build 가 이어 붙인다. 0 AI 호출.
"""
import html
import re
import sys
from datetime import date

E = html.escape
ST = {"not_started": ("#94a3b8", "미착수"), "on_track": ("#10b981", "정상"), "at_risk": ("#f59e0b", "주의"),
      "delayed": ("#dc2626", "지연"), "done": ("#64748b", "완료")}
QRE = re.compile(r"([1-4])\s*(?:Q|분기)", re.I)


def _plan():
    try:
        import cg_plan
        return cg_plan.load()
    except Exception:  # noqa: BLE001
        return None


def tasks(D=None):
    """계획 → [{id, cell, cname, dept, ours, kind(g|k|r), text, target, q}]"""
    D = D if D is not None else _plan()
    out = []
    for d in (D or {}).get("depts") or []:
        for c in d.get("cells") or []:
            cid = str(c.get("id") or c.get("name"))
            base = {"cell": cid, "cname": str(c.get("name") or cid), "dept": str(d.get("name") or ""), "ours": bool(d.get("ours"))}
            for i, g in enumerate(c.get("goals") or []):
                out.append({**base, "id": f"{cid}-g{i + 1}", "kind": "g", "text": str(g), "target": "", "q": ""})
            for i, kp in enumerate(c.get("kpi") or []):
                try:
                    a, b = kp[0], kp[1]
                except (TypeError, IndexError, KeyError):
                    continue
                out.append({**base, "id": f"{cid}-k{i + 1}", "kind": "k", "text": str(a), "target": str(b), "q": ""})
            for i, r in enumerate(c.get("road") or []):
                m = QRE.search(str(r))
                out.append({**base, "id": f"{cid}-r{i + 1}", "kind": "r", "text": str(r), "target": "", "q": m.group(1) if m else ""})
    return out


def registry_rows(encrypt, as_of=None):
    """원장에 넣을 과제 목록 → [(day, ent, key, None, 암호문)]. 계획 기준일(as_of) 하루치."""
    D = _plan()
    if not D:
        return []
    day = str(as_of or D.get("as_of") or date.today().isoformat())[:10]
    if not re.match(r"^\d{4}-\d{2}-\d{2}$", day):
        day = date.today().isoformat()
    return [(day, f"cg:{t['cell']}", f"plan:{t['id']}", None,
             encrypt({k: t[k] for k in ("text", "target", "kind", "q", "cname", "dept", "ours")})) for t in tasks(D)]


def _latest(data, ent, tid):
    s = data.get((ent, f"task:{tid}")) or {}
    ser = [(d, p) for d, (v, p) in sorted(s.items()) if p]
    return ser


def _age(day, today):
    try:
        return (today - date.fromisoformat(day)).days
    except (TypeError, ValueError):
        return None


def build_html(data, today):
    D = _plan()
    if not D:
        return ""
    ts = tasks(D)
    cnt = {k: 0 for k in ST}
    stale, rows_by_cell = [], {}
    for t in ts:
        ser = _latest(data, f"cg:{t['cell']}", t["id"])
        last = ser[-1][1] if ser else None
        st = (last or {}).get("s", "not_started")
        cnt[st if st in cnt else "not_started"] += 1
        age = _age(ser[-1][0], today) if ser else None
        if t["ours"] and st not in ("done",) and (age is None or age > 30) and t["kind"] != "r":
            stale.append((t, age))
        rows_by_cell.setdefault((t["dept"], t["cname"], t["ours"]), []).append((t, ser, last, age))
    tot = sum(cnt.values()) or 1
    chips = "".join(f"<span class='lg-chip' style='border-color:{c}'><b style='color:{c}'>{cnt[k]}</b> {lab}</span>" for k, (c, lab) in ST.items())
    head = (f"<p class='lg-n'>실행안 {len(ts)}건(과제·KPI·분기 흐름) · 상태 입력률 {100 - round(cnt['not_started'] / tot * 100)}% · "
            f"계획 기준 {E(str(D.get('as_of', '')))}</p><div class='lg-chips'>{chips}</div>")
    warn = ""
    if stale:
        li = "".join(f"<li>{E(t['cname'])} — {E(t['text'][:60])} <span style='color:var(--muted)'>"
                     f"({'입력 없음' if a is None else f'{a}일 전 갱신'})</span></li>" for t, a in stale[:10])
        warn = f"<div class='lg-c' style='margin:10px 0'><b>⏰ 연수원 쪽 갱신이 필요한 과제 {len(stale)}건 (최대 10건 표시)</b><ul class='lg-ul'>{li}</ul></div>"
    parts = []
    for (dept, cname, ours), items in sorted(rows_by_cell.items(), key=lambda kv: (not kv[0][2], kv[0][0], kv[0][1])):
        tr = ""
        for t, ser, last, age in items:
            st = (last or {}).get("s", "not_started")
            col, lab = ST.get(st, ST["not_started"])
            kind = {"g": "과제", "k": "KPI", "r": "분기"}[t["kind"]]
            tgt = f" → <b>{E(t['target'])}</b>" if t["target"] else ""
            pg = f"{last['pg']}%" if last and last.get("pg") is not None else "—"
            note = E((last or {}).get("note", "")[:60])
            tr += (f"<tr><td>{kind}</td><td>{E(t['text'][:80])}{tgt}</td><td><span class='lg-chip' style='border-color:{col}'>"
                   f"<b style='color:{col}'>{lab}</b></span></td><td class='num'>{pg}</td>"
                   f"<td>{note}</td><td class='num'>{len(ser)}</td></tr>")
        parts.append(f"<details{' open' if ours else ''} class='lg-c' style='margin:8px 0'><summary><b>{'⭐ ' if ours else ''}{E(cname)}</b> "
                     f"<span style='color:var(--muted);font-size:12px'>{E(dept)} · {len(items)}건</span></summary>"
                     "<table><thead><tr><th>구분</th><th>내용</th><th>상태</th><th class='num'>진행</th><th>메모</th><th class='num'>기록</th></tr></thead>"
                     f"<tbody>{tr}</tbody></table></details>")
    css = ("<style>.lg-chips{display:flex;flex-wrap:wrap;gap:8px;margin:6px 0}.lg-chip{display:inline-block;padding:2px 10px;border:1px solid;"
           "border-radius:999px;font-size:12.5px}.lg-c summary{cursor:pointer}</style>")
    return (css + "<h4 style='margin:16px 0 4px'>🗂️ 2027 CG 실행안 원장</h4>" + head + warn + "".join(parts)
            + "<p class='lg-n'>상태·진행·실적은 채팅으로 알려 주시면 날짜와 함께 한 줄씩 누적합니다(이전 값은 지워지지 않고 이력으로 남음).</p>")


def _cli():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "list"
    ts = tasks()
    if cmd == "list":
        print(f"[실행안] 과제 {len(ts)}건")
        for t in ts:
            print(f"{t['id']}\t{t['kind']}\t{'ours' if t['ours'] else ''}")
        return
    if cmd == "set":
        tid, st, pg = sys.argv[2], sys.argv[3], int(sys.argv[4])
        note = sys.argv[5] if len(sys.argv) > 5 else ""
        day = sys.argv[6] if len(sys.argv) > 6 else date.today().isoformat()
        t = next((x for x in ts if x["id"] == tid), None)
        if not t or st not in ST:
            sys.exit("과제 id 또는 상태가 올바르지 않습니다")
        import json
        from pathlib import Path
        import strategy_crypto as sc
        mp = Path(__file__).parent / "history/ledger_manual.enc.jsonl"
        with mp.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"day": day, "ent": f"cg:{t['cell']}", "key": f"task:{tid}",
                                "enc": sc.encrypt({"s": st, "pg": pg, "note": note[:200]})}, ensure_ascii=False) + "\n")
        print(f"[실행안] {tid} → {st} {pg}% ({day}) 암호문으로 추가")


if __name__ == "__main__":
    _cli()
