#!/usr/bin/env python3
"""
데이터 원장(시계열 DB) — 매일 올라오는 지표·주간보고·경영 실적을 Cloudflare D1 `ledger` 표에 날짜별로 쌓고,
'연계 미래 연결고리'(틸더스·그라운드넥스트·샘포트·샘보드·비상 연계)를 관리 탭에서 모니터링한다. (사용자 지시 2026-12-20)

- 왜: history/ 파일은 대부분 '오늘 값'으로 덮어써서 지나간 값이 사라진다. 매일 한 줄씩 쌓아야 추이·전년 대비·선행 신호를 볼 수 있다.
- 표: ledger(day, ent, key, val, enc, upd, PRIMARY KEY(day, ent, key)) — 같은 날 다시 돌려도 덮어쓰기(멱등).
    · 공개 지표(공개 history 의 숫자)는 val 에 그대로.
    · 내부 자료(주간보고·경영 실적)는 val 을 비우고 enc 에 STRATEGY 공개키 암호문만 — DB 에는 평문이 없고,
      화면 조합 때만 STRATEGY_KEY 로 풀어 관리 탭(ADMIN_PASSWORD 암호화) 안에 싣는다. 외부 AI 로는 보내지 않는다.
- 비용 0: 규칙 기반, D1 무료 범위 안(하루 쓰기 수백 행 수준, 상한 MAX_ROWS).
- 사용:  python data_ledger.py load    (워크플로 data_ledger.yml 이 매일 실행)
        python data_ledger.py show    (로컬 점검: 오늘 쌓일 행 수만 출력, 값은 출력하지 않음)
"""
import html
import json
import os
import re
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).parent
E = html.escape
MAX_ROWS = 4000          # 한 번 실행에 쓰는 행 상한(무료 한도 보호)
STALE_DAILY, STALE_WEEKLY = 3, 10

# 연계 미래 연결고리 — (ent, 화면 이름, 성격)
LINKS = [("tilders", "틸더스", "외부 교사 메이커 플랫폼 — 교사·앱·연수 신호"),
         ("그라운드넥스트", "그라운드넥스트", "자사 프로젝트(주간보고) — 진행률·상태"),
         ("샘포트", "샘포트", "자사 프로젝트(주간보고) — 진행률·상태"),
         ("샘보드", "샘보드", "자사 서비스(주간보고) — 진행률·상태"),
         ("연계", "비상 연계(연수→서비스)", "주간보고 중 연계·연동·연결 과제 묶음")]
LINK_RE = re.compile(r"연계|연동|연결|통합|링크")
STATUS_CODE = {"on_track": 3, "at_risk": 2, "delayed": 1, "completed": 4}
STATUS_LAB = {"on_track": ("#10b981", "정상"), "at_risk": ("#f59e0b", "주의"), "delayed": ("#dc2626", "지연"),
              "completed": ("#64748b", "완료")}


# ---------------- 1) 수집(공개·내부 → 행) ----------------
def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _week_day(wid):
    """'2026-12-W3' → 그 달 (n-1)*7+1 일(주차 대표 날짜)."""
    m = re.match(r"^(\d{4})-(\d{2})-W(\d)$", wid)
    if not m:
        return None
    y, mo, n = int(m.group(1)), int(m.group(2)), int(m.group(3))
    try:
        return date(y, mo, min(28, (n - 1) * 7 + 1)).isoformat()
    except ValueError:
        return None


def public_rows():
    """공개 history 의 숫자 → [(day, ent, key, val, None)]."""
    rows = []
    p = HERE / "history/daily_stats.jsonl"
    if p.exists():
        for ln in p.read_text(encoding="utf-8").splitlines():
            try:
                d = json.loads(ln)
            except ValueError:
                continue
            day = str(d.get("date") or "")[:10]
            for k, v in d.items():
                if k != "date" and _num(v) and day:
                    rows.append((day, "시장", k, float(v), None))
    p = HERE / "history/teacher_pulse.json"
    if p.exists():
        try:
            tp = json.loads(p.read_text(encoding="utf-8"))
            for day, v in (tp.get("days") or {}).items():
                for ent, b in (v.get("by") or {}).items():
                    if _num((b or {}).get("n")):
                        rows.append((day, ent, "mentions", float(b["n"]), None))
        except (ValueError, AttributeError):
            pass
    p = HERE / "history/teacher_makers.json"
    if p.exists():
        try:
            tm = json.loads(p.read_text(encoding="utf-8"))
            day = str(tm.get("generated") or "")[:10]
            for sk, s in (tm.get("sites") or {}).items():
                ent = "tilders" if sk == "tuilders" else sk
                for k, v in (s.get("m") or {}).items():
                    if _num(v) and day:
                        rows.append((day, ent, k, float(v), None))
        except (ValueError, AttributeError):
            pass
    return rows


def internal_rows(today=None):
    """주간보고(비공개 저장소)·경영 실적(Secret) → [(day, ent, key, None, 암호문)]. 암호화 실패 시 건너뜀(평문 저장 금지)."""
    rows = []
    try:
        import strategy_crypto as sc
        sc.PUB.read_text()
    except Exception as e:  # noqa: BLE001
        print(f"[원장] 암호화 준비 안 됨({type(e).__name__}) - 내부 자료 건너뜀")
        return rows
    try:
        import owner_weekly as ow
        for wid, w in ow.load_weeks():
            day = _week_day(wid)
            if not day:
                continue
            for p in w.get("projects") or []:
                ent = ow.canon(p.get("name"))
                if not ent:
                    continue
                try:
                    pg = int(round(float(str(p.get("progress")).rstrip("%"))))
                except (TypeError, ValueError):
                    pg = None
                body = {"pg": pg, "st": p.get("status"), "ms": str(p.get("next_milestone") or "")[:120],
                        "nd": str(p.get("next_date") or "")[:10], "nm": str(p.get("name") or "")[:80]}
                rows.append((day, ent, "weekly", None, sc.encrypt(body)))
    except Exception as e:  # noqa: BLE001
        print(f"[원장] 주간보고 읽기 실패: {type(e).__name__}")
    try:  # 2027 CG 실행안 과제 목록(계획이 바뀐 이력도 남김)
        import exec_tracker as et
        rows += et.registry_rows(sc.encrypt)
    except Exception as e:  # noqa: BLE001
        print(f"[원장] 실행안 목록 실패: {type(e).__name__}")
    mp = HERE / "history/ledger_manual.enc.jsonl"  # 채팅으로 받은 수치(공개키 암호문만 커밋)
    if mp.exists():
        for ln in mp.read_text(encoding="utf-8").splitlines():
            try:
                r = json.loads(ln)
                rows.append((r["day"], r["ent"], r["key"], None, r["enc"]))
            except (ValueError, KeyError):
                continue
    raw = os.environ.get("MGMT_JSON", "").strip()
    if raw:
        try:
            m = json.loads(raw)
            day = (today or date.today()).isoformat()
            flat = {}

            def walk(o, pre):
                if isinstance(o, dict):
                    for k, v in o.items():
                        walk(v, f"{pre}.{k}" if pre else str(k))
                elif _num(o):
                    flat[pre] = o
            walk(m, "")
            for k, v in list(flat.items())[:200]:
                rows.append((day, "경영실적", k[:80], None, sc.encrypt({"v": v})))
        except Exception as e:  # noqa: BLE001
            print(f"[원장] 경영 실적 읽기 실패: {type(e).__name__}")
    return rows


def collect(today=None):
    return public_rows() + internal_rows(today)


# ---------------- 2) D1 에 쌓기 ----------------
def _d1():
    import instructor_pool as ip
    return ip._d1, ip._q


def load():
    d1, q = _d1()
    if d1("SELECT 1 AS ok") is None:
        print("[원장] Cloudflare 키 미설정 - 건너뜀")
        return 0
    d1("CREATE TABLE IF NOT EXISTS ledger(day TEXT, ent TEXT, key TEXT, val REAL, enc TEXT, upd TEXT, PRIMARY KEY(day, ent, key))")
    rows = collect()[:MAX_ROWS * 4]
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    # 이미 같은 값이 있는 행은 건너뛰어 쓰기 수를 줄인다(공개 행만 비교, 내부 행은 같은 날 한 번만).
    have = set()
    for r in d1("SELECT day, ent, key FROM ledger WHERE day >= date('now','-400 day')") or []:
        have.add((r["day"], r["ent"], r["key"]))
    new = [r for r in rows if r[4] or (r[0], r[1], r[2]) not in have][:MAX_ROWS]  # 내부 행은 값이 고쳐질 수 있어 항상 갱신
    for i in range(0, len(new), 40):
        vals = ",".join("(" + ",".join([q(day), q(ent), q(key), "NULL" if val is None else repr(float(val)),
                                         q(json.dumps(enc, ensure_ascii=False, separators=(",", ":"))) if enc else "NULL", q(now)]) + ")"
                        for day, ent, key, val, enc in new[i:i + 40])
        d1(f"INSERT INTO ledger(day, ent, key, val, enc, upd) VALUES {vals} "
           "ON CONFLICT(day, ent, key) DO UPDATE SET val=excluded.val, enc=excluded.enc, upd=excluded.upd")
    n = (d1("SELECT COUNT(*) AS n FROM ledger") or [{"n": "?"}])[0]["n"]
    print(f"[원장] 내부(암호문) {sum(1 for r in rows if r[4])}행 포함 · 오늘 수집 {len(rows)}행 · 새로 쌓음 {len(new)}행 · 원장 전체 {n}행")
    return 0


# ---------------- 3) 읽기(화면) ----------------
def read_all():
    """D1 원장 + 지금 수집분을 합쳐 {(ent,key): {day: (val, payload)}}. D1 이 없으면 지금 수집분만."""
    out = {}
    secret = os.environ.get("STRATEGY_KEY", "")

    def put(day, ent, key, val, enc):
        payload = None
        if enc:
            if not secret:
                return
            try:
                import strategy_crypto as sc
                payload = sc.decrypt(enc if isinstance(enc, dict) else json.loads(enc), secret)
            except Exception:  # noqa: BLE001
                return
        out.setdefault((ent, key), {})[day] = (val, payload)

    src = "D1"
    try:
        d1, _ = _d1()
        got = d1("SELECT day, ent, key, val, enc FROM ledger WHERE day >= date('now','-800 day')")
        if got is None:
            raise RuntimeError("no creds")
        for r in got:
            put(r["day"], r["ent"], r["key"], r["val"], r["enc"])
    except Exception as e:  # noqa: BLE001
        src = "지금 수집분"
        print(f"[원장] DB 읽기 건너뜀({type(e).__name__}) - 지금 수집분만")
    for day, ent, key, val, enc in collect():  # 지금 수집분이 최신이므로 덮어씀
        put(day, ent, key, val, enc)
    return out, src


def _spark(vals, w=110, h=26):
    pts = [(i, v) for i, v in enumerate(vals) if v is not None]
    if len(pts) < 2:
        return f"<span style='font-size:11.5px;color:var(--muted)'>쌓이는 중 · {len(pts)}점</span>"
    lo, hi = min(v for _, v in pts), max(v for _, v in pts)
    span = (hi - lo) or 1
    n = max(len(vals) - 1, 1)
    xy = " ".join(f"{i / n * (w - 4) + 2:.1f},{h - 3 - (v - lo) / span * (h - 6):.1f}" for i, v in pts)
    return (f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}" aria-hidden="true"><polyline points="{xy}" fill="none" '
            f'stroke="var(--accent,#2C4DD6)" stroke-width="1.8"/></svg>')


def _pill(color, text):
    return (f'<span style="display:inline-block;padding:1px 8px;border-radius:999px;font-size:11.5px;font-weight:700;'
            f'background:color-mix(in srgb, {color} 18%, transparent);color:{color};">{E(text)}</span>')


def _delta(cur, prev, unit=""):
    if cur is None or prev is None:
        return "<span style='color:var(--muted)'>비교 전</span>"
    d = cur - prev
    if abs(d) < 1e-9:
        return "<span style='color:var(--muted)'>변화 없음</span>"
    c = "#10b981" if d > 0 else "#dc2626"
    return f"<span style='color:{c};font-weight:700'>{'▲' if d > 0 else '▼'} {abs(d):,.0f}{unit}</span>"


def _age(day, today):
    try:
        return (today - date.fromisoformat(day)).days
    except (TypeError, ValueError):
        return None


def _series(data, ent, key):
    s = data.get((ent, key)) or {}
    return sorted(s.items())


def _card(title, sub, body, flag=""):
    return (f"<div class='lg-c'><div class='lg-h'><b>{E(title)}</b>{flag}</div>"
            f"<p class='lg-s'>{E(sub)}</p>{body}</div>")


def _weekly_card(data, ent, name, sub, today):
    ser = [(d, p) for d, (v, p) in _series(data, ent, "weekly") if p]
    if not ser:
        return _card(name, sub, "<p class='lg-n'>최근 주간보고에서 이 이름이 아직 잡히지 않았습니다(이름이 다르게 적혔다면 알려 주세요).</p>",
                     _pill("#94a3b8", "기록 없음"))
    last_day, last = ser[-1]
    prev = ser[-2][1] if len(ser) > 1 else None
    st = STATUS_LAB.get(last.get("st"), ("#94a3b8", str(last.get("st") or "상태 미기재")))
    age = _age(last_day, today)
    stale = age is not None and age > STALE_WEEKLY
    flag = _pill(*st) + (_pill("#b45309", f"{age}일 전 기록") if stale else "")
    pgs = [p.get("pg") for _, p in ser]
    body = (f"<div class='lg-big'>{last.get('pg') if last.get('pg') is not None else '—'}<small>%</small> "
            f"{_delta(last.get('pg'), prev.get('pg') if prev else None, '%p')}</div>"
            f"<div>{_spark(pgs)}</div>"
            f"<p class='lg-n'>다음: {E(last.get('ms') or '미기재')}"
            f"{' · ' + E(last.get('nd')) if last.get('nd') else ''}</p>"
            f"<p class='lg-n'>주간보고 {len(ser)}회 기록 · 최근 {E(last_day)}</p>")
    return _card(name, sub, body, flag)


def _tilders_card(data, name, sub, today):
    mem = _series(data, "tilders", "members")
    apps = _series(data, "tilders", "apps")
    men = _series(data, "tilders", "mentions")
    if not (mem or apps or men):
        return _card(name, sub, "<p class='lg-n'>수집된 값이 아직 없습니다.</p>", _pill("#94a3b8", "기록 없음"))

    def last_prev(s, gap=7):
        if not s:
            return None, None, None
        d, (v, _) = s[-1]
        base = next((x[1][0] for x in reversed(s[:-1]) if (_age(x[0], date.fromisoformat(d)) or 0) >= gap), None)
        return v, base, d
    mv, mb, md = last_prev(mem)
    av, ab, _ = last_prev(apps)
    w1 = sum((v or 0) for d, (v, _) in men if (_age(d, today) or 99) < 7)
    w0 = sum((v or 0) for d, (v, _) in men if 7 <= (_age(d, today) or -1) < 14)
    age = _age(md or (men[-1][0] if men else None), today)
    flag = _pill("#b45309", f"{age}일 전 값") if age is not None and age > STALE_WEEKLY else _pill("#10b981", "최신")
    body = (f"<div class='lg-big'>{int(mv) if mv is not None else '—'}<small> 가입 교사</small> {_delta(mv, mb)}</div>"
            f"<div>{_spark([v for _, (v, _) in mem])}</div>"
            f"<p class='lg-n'>앱 {int(av) if av is not None else '—'}개 {_delta(av, ab)} · 개발자 "
            f"{int(_series(data, 'tilders', 'devs')[-1][1][0]) if _series(data, 'tilders', 'devs') else '—'}명 · 큐레이터 "
            f"{int(_series(data, 'tilders', 'curators')[-1][1][0]) if _series(data, 'tilders', 'curators') else '—'}명</p>"
            f"<p class='lg-n'>커뮤니티 언급 최근 7일 {int(w1)}건 {_delta(w1, w0, '건') if men else ''}</p>")
    return _card(name, sub, body, flag)


def _link_card(data, today):
    name, sub = "비상 연계(연수→서비스)", "연수 이수자 중 서비스(샘퀴즈·샘보드) 사용 전환율"
    conv = [(d, p) for d, (v, p) in _series(data, "연계", "conversion") if p and p.get("n")]
    if conv:
        rates = [round(p["u"] / p["n"] * 100, 1) for _, p in conv]
        d, last = conv[-1]
        age = _age(d, today)
        flag = _pill("#b45309", f"{age}일 전 값 · 분기 갱신 필요") if age is not None and age > 100 else _pill("#10b981", "최신")
        body = (f"<div class='lg-big'>{rates[-1]:g}<small>% 전환</small> {_delta(rates[-1], rates[-2] if len(rates) > 1 else None, '%p')}</div>"
                f"<div>{_spark(rates)}</div>"
                f"<p class='lg-n'>이수자 {int(last['n']):,}명 중 {int(last['u']):,}명 사용 · 기준 {E(d)} · {len(conv)}회 기록</p>")
    else:
        flag = _pill("#94a3b8", "입력 전")
        body = "<p class='lg-n'>전환율이 아직 입력되지 않았습니다. 이수자 수와 서비스 사용자 수를 알려 주시면 쌓습니다.</p>"
    items = []
    for (ent, key), sr in data.items():
        if key != "weekly":
            continue
        ser = [(dd, p) for dd, (v, p) in sorted(sr.items()) if p]
        if ser and LINK_RE.search((ser[-1][1].get("nm") or "") + (ser[-1][1].get("ms") or "")):
            items.append((ser[-1][1].get("nm") or ent, ser[-1][1]))
    if items:
        li = "".join(f"<li>{E(n)} — {E(STATUS_LAB.get(p.get('st'), ('', str(p.get('st') or '-')))[1])}"
                     f"{' · ' + str(p.get('pg')) + '%' if p.get('pg') is not None else ''}</li>" for n, p in items[:6])
        body += f"<p class='lg-n'>전환을 늘리는 연계 과제 {len(items)}건</p><ul class='lg-ul'>{li}</ul>"
    return _card(name, sub, body, flag)


def _coverage(data, today):
    by = {}
    for (ent, key), s in data.items():
        b = by.setdefault(ent, {"rows": 0, "first": "9999", "last": "0000", "keys": set()})
        b["rows"] += len(s)
        b["keys"].add(key)
        b["first"] = min(b["first"], min(s))
        b["last"] = max(b["last"], max(s))
    rows = "".join(
        f"<tr><td>{E(ent)}</td><td class='num'>{len(b['keys'])}</td><td class='num'>{b['rows']:,}</td><td>{E(b['first'])}</td>"
        f"<td>{E(b['last'])}</td><td class='num'>{(_age(b['last'], today) if _age(b['last'], today) is not None else '—')}</td></tr>"
        for ent, b in sorted(by.items(), key=lambda kv: -kv[1]["rows"])[:40])
    return ("<table><thead><tr><th>대상</th><th class='num'>항목 수</th><th class='num'>쌓인 행</th><th>첫 기록</th><th>마지막 기록</th>"
            f"<th class='num'>며칠 전</th></tr></thead><tbody>{rows}</tbody></table>")


CSS = ("<style>.lg-g{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:12px;margin-bottom:16px}"
       ".lg-c{border:1px solid var(--border);border-radius:10px;padding:12px 14px;background:var(--surface,transparent)}"
       ".lg-h{display:flex;justify-content:space-between;gap:8px;align-items:center;font-size:14px}"
       ".lg-s{margin:2px 0 8px;font-size:12px;color:var(--muted)}.lg-big{font-size:26px;font-weight:800;line-height:1.2}"
       ".lg-big small{font-size:12.5px;font-weight:600;color:var(--muted)}.lg-n{margin:6px 0 0;font-size:12.5px;color:var(--muted)}"
       ".lg-ul{margin:6px 0 0;padding-left:18px;font-size:12.5px;line-height:1.6}</style>")


def _exec_html(data, today):
    try:
        import exec_tracker as et
        return et.build_html(data, today)
    except Exception as e:  # noqa: BLE001
        print(f"[원장] 실행안 화면 실패: {type(e).__name__}")
        return ""


def build(sec):
    today = (datetime.now(timezone.utc) + timedelta(hours=9)).date()
    data, src = read_all()
    cards = (_tilders_card(data, "틸더스", LINKS[0][2], today)
             + _weekly_card(data, "그라운드넥스트", "그라운드넥스트", LINKS[1][2], today)
             + _weekly_card(data, "샘포트", "샘포트", LINKS[2][2], today)
             + _weekly_card(data, "샘보드", "샘보드", LINKS[3][2], today)
             + _link_card(data, today))
    ndays = len({d for s in data.values() for d in s})
    body = (CSS + f"<div class='lg-g'>{cards}</div>"
            + _exec_html(data, today)
            + "<h4 style='margin:16px 0 8px'>📚 원장에 쌓인 것</h4>" + _coverage(data, today)
            + "<p class='lg-n' style='margin-top:10px'>다음 단계: 기록장의 결정에 '기대 지표·확인일'을 붙여 이 원장 값과 만기에 대조(결정→결과 추적), "
              "이름이 다른 주간보고 프로젝트는 별칭 표에 추가합니다.</p>")
    return sec("📅 시계열 원장 — 연계 미래 연결고리 모니터",
               f"매일 한 줄씩 쌓는 원장입니다(쌓인 날 {ndays}일 · 읽은 곳: {E(src)}). 주간보고·경영 실적은 암호문으로 저장되어 이 관리 탭에서만 풀립니다. "
               "틸더스·그라운드넥스트·샘포트·샘보드와 연계 과제를 한 줄로 이어 봅니다.", body)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "show"
    if cmd == "add":  # python data_ledger.py add 연계 conversion '{"n":1000,"u":120}' [YYYY-MM-DD]
        ent, key, body = sys.argv[2], sys.argv[3], json.loads(sys.argv[4])
        day = sys.argv[5] if len(sys.argv) > 5 else date.today().isoformat()
        import strategy_crypto as sc
        mp = HERE / "history/ledger_manual.enc.jsonl"
        with mp.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"day": day, "ent": ent, "key": key, "enc": sc.encrypt(body)}, ensure_ascii=False) + "\n")
        print(f"[원장] 수동 입력 1건 추가(암호문): {ent}/{key}/{day}")
        sys.exit(0)
    if cmd == "load":
        sys.exit(load())
    pr, ir = public_rows(), internal_rows()
    print(f"[원장] 공개 {len(pr)}행 · 내부(암호화) {len(ir)}행")
