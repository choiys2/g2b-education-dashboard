"""강사풀 DB — 지역(17개 시도) × 초·중·고 '우리 강사' 지도 (사용자 지시 2026-12-14).

목적: 고경력·단체 대표형 강사는 '파트너'로 따로 관리하고, 학교 현장의 찐 교사를 '우리 핵심 강사'로 키운다.
      연구회(지역 교사 모임)를 묶음 단위로 함께 본다. 교사 블로거 발굴 결과와 대조해 빈 지역의 신규 후보를 띄운다.

저장(내부 자료 — 외부 AI 금지):
- static_data/instructor_pool_seed.json : 구조 칸(시도·학교급·등급·갈래·횟수)은 평문, 이름·소속은 행마다 공개키 암호문(enc). 연락처는 넣지 않는다.
- Cloudflare D1(vs-insight-notes) 표 inst_pool·inst_group : load() 가 시드를 넣는다(상태·메모 칸은 덮어쓰지 않음).
  이후 상태(대기·연락중·섭외확정·육성중…)와 블로그 출신 신규 강사는 이 표에서 관리한다(채팅으로 Claude 가 갱신).
- 화면: 관리 › 교사 생태계 › '🎓 우리 강사 지도'(빌드 때 D1 읽기 + STRATEGY_KEY 로 이름 복호화).

사용: python instructor_pool.py seed <지역채널 전략 페이지 html>   (Claude 가 로컬에서, 결과만 커밋)
      python instructor_pool.py load                              (워크플로, CF 키 필요)
"""
import hashlib
import html
import json
import os
import re
import sys
import urllib.request
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
SEED = HERE / "static_data" / "instructor_pool_seed.json"
EXTRA = HERE / "static_data" / "instructor_pool_extra.json"  # 채팅으로 더한 강사(수상·집필·블로그 출신 등)·기존 강사 표시(tag)
KST = timezone(timedelta(hours=9))
E = html.escape
SIDO = ["서울", "부산", "대구", "인천", "광주", "대전", "울산", "세종", "경기", "강원",
        "충북", "충남", "전북", "전남", "경북", "경남", "제주"]
GG = ("화성오산 고양 용인 구리남양주 김포 수원 평택 파주 성남 광주하남 동두천양주 시흥 부천 안산 의정부 안양과천 광명 이천 "
      "군포의왕 안성 포천 연천 양평 여주 가평 과천 하남 남양주 구리 오산 화성 동두천 양주 군포 의왕 안양").split()
LV = {"초등": "초", "중등": "중", "고등": "고"}
TRACKS = ["핵심(우리)", "활동", "육성 후보", "파트너", "1회"]
ORG_RX = re.compile(r"협회|사단|\(사\)|주식회사|\(주\)|연구소|재단|컴퍼니|에듀테크|아카데미")


def to_sido(r):
    r = str(r or "").strip()
    if not r:
        return ""
    if r.startswith("전남광주"):
        return "전남"
    for s in SIDO:
        if r.startswith(s) and not (s == "광주" and r.startswith("광주하남")):
            return s
    if any(r.startswith(g) for g in GG) or "교육지원청" in r and any(g in r for g in GG):
        return "경기"
    return ""


def _pid(name, aff):
    return hashlib.sha256(f"{name}|{aff}".encode()).hexdigest()[:16]


def _enc(obj):
    import strategy_crypto
    return json.dumps(strategy_crypto.encrypt(obj), separators=(",", ":"))


def _dec(s, key):
    try:
        import strategy_crypto
        return strategy_crypto.decrypt(json.loads(s), key)
    except Exception:  # noqa: BLE001
        return {}


# ---------------- 1) 시드 만들기(로컬) ----------------
def seed(src):
    s = Path(src).read_text(encoding="utf-8")
    blob = lambda i: json.loads(re.search(r'<script id="%s" type="application/json">(.*?)</script>' % i, s, re.S).group(1))  # noqa: E731
    D, R, A = blob("dataBlob"), blob("researchBlob"), blob("assocBlob")
    leaders = set()
    for g in R["groups"]:
        for p in re.split(r"[,·/]", str(g.get("person") or "")):
            p = re.sub(r"\(.*?\)|대표|회장|외|등", "", p).strip()
            if 2 <= len(p) <= 4:
                leaders.add(p)
    for o in A.get("national_orgs") or []:
        for p in re.findall(r"[가-힣]{2,4}", str(o.get("leader") or "")):
            leaders.add(p)
    for c in A.get("core_instructors") or []:
        if c.get("name"):
            leaders.add(str(c["name"]).strip())
    ins = D["instructors"]
    totals = sorted(int(i.get("total") or 0) for i in ins)
    p95 = totals[int(len(totals) * 0.95)] if totals else 0
    rows = []
    for i in ins:
        name, aff = str(i.get("name") or "").strip(), str(i.get("affiliation") or "").strip()
        if not name:
            continue
        sidos = sorted({x for x in (to_sido(r) for r in i.get("regions") or []) if x})
        lvs = "".join(LV[l] for l in ("초등", "중등", "고등") if l in (i.get("levels") or []))
        yt = i.get("year_totals") or {}
        tier = str(i.get("tier") or "")
        partner = bool(ORG_RX.search(aff)) or name in leaders
        if partner:
            track = "파트너"
        elif tier == "핵심강사":
            track = "핵심(우리)"
        elif tier == "활동강사":
            track = "활동"
        elif tier == "신규 후보" or i.get("promotion_candidate") or int(yt.get("2026") or 0) > 0:
            track = "육성 후보"
        else:
            track = "1회"
        rows.append({"pid": _pid(name, aff), "sido": ",".join(sidos), "lv": lvs, "subj": ",".join((i.get("subjects") or [])[:4]),
                     "tier": tier, "track": track, "hi": int(int(i.get("total") or 0) >= p95 and p95 > 0),
                     "school": int(bool(re.search(r"학교|초$|중$|고$|분교", aff))), "total": int(i.get("total") or 0),
                     "main": int(i.get("main") or 0), "y26": int(yt.get("2026") or 0), "y25": int(yt.get("2025") or 0),
                     "biz": len(i.get("businesses") or []), "src": "강사풀", "enc": _enc({"n": name, "a": aff})})
    groups = []
    for g in R["groups"]:
        nm = str(g.get("name") or "")
        groups.append({"gid": hashlib.sha256(nm.encode()).hexdigest()[:12], "sido": str(g.get("sido") or ""),
                       "tier": str(g.get("tier") or ""), "score": int(g.get("score") or 0), "verify": str(g.get("verify") or ""),
                       "theme": str(g.get("theme") or "")[:80],
                       "enc": _enc({"name": nm, "person": g.get("person"), "collab": g.get("collab"), "note": str(g.get("note") or "")[:300],
                                    "url": g.get("url")})})
    SEED.write_text(json.dumps({"as_of": datetime.now(KST).date().isoformat(), "p95": p95, "rows": rows, "groups": groups},
                               ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    c = Counter(r["track"] for r in rows)
    print(f"강사 {len(rows)}명 · 연구회 {len(groups)}곳 · 갈래 {dict(c)} · 고경력 기준 {p95}회 이상")


# ---------------- 2) D1 넣기(워크플로) ----------------
def _d1(sql, params=None):
    tok, acc = os.environ.get("CLOUDFLARE_API_TOKEN"), os.environ.get("CLOUDFLARE_ACCOUNT_ID")
    if not (tok and acc):
        return None
    hd = {"Authorization": f"Bearer {tok}", "Content-Type": "application/json", "User-Agent": "vs-insight-dashboard/1.0"}
    base = f"https://api.cloudflare.com/client/v4/accounts/{acc}/d1/database"
    if not hasattr(_d1, "did"):
        with urllib.request.urlopen(urllib.request.Request(base + "?name=vs-insight-notes", headers=hd), timeout=20) as f:
            _d1.did = next((d["uuid"] for d in json.loads(f.read()).get("result") or [] if d.get("name") == "vs-insight-notes"), None)
    if not _d1.did:
        return None
    body = {"sql": sql}
    if params:
        body["params"] = params
    r = urllib.request.Request(f"{base}/{_d1.did}/query", data=json.dumps(body).encode(), headers=hd, method="POST")
    with urllib.request.urlopen(r, timeout=60) as f:
        return (json.loads(f.read()).get("result") or [{}])[0].get("results") or []


def _q(v):
    return "NULL" if v is None else str(v) if isinstance(v, int) else "'" + str(v).replace("'", "''") + "'"


COLS = ["pid", "sido", "lv", "subj", "tier", "track", "hi", "school", "total", "main", "y26", "y25", "biz", "src", "enc"]
GCOLS = ["gid", "sido", "tier", "score", "verify", "theme", "enc"]


def load():
    d = json.loads(SEED.read_text(encoding="utf-8"))
    if _d1("CREATE TABLE IF NOT EXISTS inst_pool(pid TEXT PRIMARY KEY, sido TEXT, lv TEXT, subj TEXT, tier TEXT, track TEXT, hi INT, school INT,"
           " total INT, main INT, y26 INT, y25 INT, biz INT, src TEXT, enc TEXT, status TEXT DEFAULT '대기', memo TEXT, updated TEXT)") is None:
        print("[강사풀] 클라우드 키 미설정 또는 DB 없음 — 건너뜀")
        return 0
    _d1("CREATE TABLE IF NOT EXISTS inst_group(gid TEXT PRIMARY KEY, sido TEXT, tier TEXT, score INT, verify TEXT, theme TEXT, enc TEXT,"
        " status TEXT DEFAULT '대기', memo TEXT, updated TEXT)")
    now = datetime.now(KST).strftime("%Y-%m-%d")
    upd = ",".join(f"{c}=excluded.{c}" for c in COLS[1:]) + ",updated=excluded.updated"
    rows = d["rows"]
    for k in range(0, len(rows), 60):
        vals = ",".join("(" + ",".join(_q(r[c]) for c in COLS) + f",'{now}')" for r in rows[k:k + 60])
        _d1(f"INSERT INTO inst_pool({','.join(COLS)},updated) VALUES {vals} ON CONFLICT(pid) DO UPDATE SET {upd}")
    gupd = ",".join(f"{c}=excluded.{c}" for c in GCOLS[1:])
    vals = ",".join("(" + ",".join(_q(g[c]) for c in GCOLS) + f",'{now}')" for g in d["groups"])
    _d1(f"INSERT INTO inst_group({','.join(GCOLS)},updated) VALUES {vals} ON CONFLICT(gid) DO UPDATE SET {gupd}")
    try:
        _d1("ALTER TABLE inst_pool ADD COLUMN tag TEXT")
    except Exception:  # noqa: BLE001 — 이미 있으면 통과
        pass
    if EXTRA.exists():
        x = json.loads(EXTRA.read_text(encoding="utf-8"))
        xr = x.get("rows") or []
        if xr:
            vals = ",".join("(" + ",".join(_q(r.get(c)) for c in COLS) + f",'{now}')" for r in xr)
            _d1(f"INSERT INTO inst_pool({','.join(COLS)},updated) VALUES {vals} ON CONFLICT(pid) DO UPDATE SET {upd}")
        for t in (x.get("tags") or []) + [{"pid": r["pid"], "tag": r.get("tag", "")} for r in xr if r.get("tag")]:
            _d1("UPDATE inst_pool SET tag=? WHERE pid=?", [t["tag"], t["pid"]])
        print(f"[강사풀] 추가 강사 {len(xr)}명 · 표시 {len(x.get('tags') or [])}건")
    n = _d1("SELECT COUNT(*) n FROM inst_pool")[0]["n"]
    print(f"[강사풀] 강사 {n}명 · 연구회 {len(d['groups'])}곳 반영(상태·메모는 유지)")
    return 0


# ---------------- 3) 화면 ----------------
def _data():
    key = os.environ.get("STRATEGY_KEY", "")
    try:
        rows = _d1("SELECT pid,sido,lv,subj,tier,track,hi,school,total,main,y26,y25,src,status,tag,enc FROM inst_pool")
        groups = _d1("SELECT gid,sido,tier,score,verify,theme,status,enc FROM inst_group")
    except Exception as e:  # noqa: BLE001
        print(f"[강사풀] DB 읽기 실패: {getattr(e, 'code', type(e).__name__)}")
        rows = groups = None
    if rows is None and SEED.exists():  # DB 가 아직 없으면 시드로 화면만
        d = json.loads(SEED.read_text(encoding="utf-8"))
        rows, groups = [dict(r, status="대기") for r in d["rows"]], [dict(g, status="대기") for g in d["groups"]]
        if EXTRA.exists():
            x = json.loads(EXTRA.read_text(encoding="utf-8"))
            rows += [dict(r, status="대기") for r in x.get("rows") or []]
            tg = {t["pid"]: t["tag"] for t in x.get("tags") or []}
            for r in rows:
                r["tag"] = r.get("tag") or tg.get(r["pid"], "")
    if not rows:
        return None
    for r in rows:
        r.update(_dec(r.get("enc") or "", key) if key else {})
    for g in groups or []:
        g.update(_dec(g.get("enc") or "", key) if key else {})
    return rows, groups or []


def _bloggers():
    try:
        import teacher_influencer as ti
        st = ti._load()
        B = st.get("bloggers") or {}
        today = st.get("date") or datetime.now(KST).date().isoformat()
        return B, {k: ti.score(v, today) for k, v in B.items()}
    except Exception:  # noqa: BLE001
        return {}, {}


def build(sec):
    got = _data()
    if not got:
        return sec("🎓 우리 강사 지도", "17개 시도 × 초·중·고 강사풀", "<p style='color:var(--muted)'>데이터 준비 중</p>")
    rows, groups = got
    named = any(r.get("n") for r in rows)
    css = ("<style>.ip-t{width:100%;border-collapse:collapse;font-size:12.5px}.ip-t th,.ip-t td{padding:4px 6px;border-bottom:1px solid var(--line,#e2e8f0);"
           "text-align:center;vertical-align:top}.ip-t td:first-child,.ip-t th:first-child{text-align:left}.ip-0{background:#fdecec;color:#b91c1c;font-weight:700}"
           ".ip-1{background:#fff7e6}.ip-m{color:var(--muted);font-size:12px}.ip-c{display:inline-block;margin:1px 3px;padding:1px 7px;border-radius:10px;"
           "background:#eef7ff;font-size:12px}.ip-p{background:#f3ede0}.ip-n{background:#e9f8ee}.ip-k{display:flex;gap:10px;flex-wrap:wrap;margin:0 0 10px}"
           ".ip-k div{border:1px solid var(--line,#e2e8f0);border-radius:8px;padding:6px 12px;font-size:12px;color:var(--muted)}.ip-k b{display:block;font-size:18px;color:var(--ink,#0f172a)}</style>")
    tc = Counter(r["track"] for r in rows)
    kpi = ("<div class='ip-k'>" + "".join(f"<div>{E(t)}<b>{tc.get(t, 0):,}</b></div>" for t in TRACKS)
           + f"<div>연구회<b>{len(groups)}</b></div><div>상태 '섭외확정'<b>{sum(1 for r in rows if r.get('status') == '섭외확정')}</b></div></div>")
    # ① 지역 × 학교급 '우리 강사'(핵심+활동) 지도 — 0명 칸이 육성 우선
    M = defaultdict(lambda: defaultdict(lambda: Counter()))
    for r in rows:
        for s in (r.get("sido") or "").split(","):
            if s:
                for l in (r.get("lv") or "") or "?":
                    M[s][l][r["track"]] += 1
    tr = ""
    gap = []
    for s in SIDO:
        cells = ""
        for l in "초중고":
            c = M[s][l]
            ours = c["핵심(우리)"] + c["활동"]
            cls = "ip-0" if ours == 0 else "ip-1" if ours < 3 else ""
            if ours == 0:
                gap.append((s, l))
            cells += (f"<td class='{cls}'><b>{ours}</b><div class='ip-m'>육성 {c['육성 후보']} · 파트너 {c['파트너']}</div></td>")
        ng = sum(1 for g in groups if g.get("sido") == s)
        tr += f"<tr><td><b>{s}</b></td>{cells}<td>{ng or '-'}</td></tr>"
    mapx = sec("🎓 우리 강사 지도 — 시도 × 학교급",
               "숫자 = 우리 강사(핵심+활동). 빨강 0명·노랑 3명 미만 = 육성 우선 칸. 아래 작은 글씨는 같은 칸의 육성 후보·파트너 수. "
               "파트너 = 연구회·협회 대표, 단체 소속 등 자기 단체 홍보 목적이 함께 있는 강사(협업은 하되 '우리 강사'와 따로 관리).",
               css + kpi + "<div style='overflow:auto'><table class='ip-t'><tr><th>시도</th><th>초등</th><th>중등</th><th>고등</th><th>연구회</th></tr>"
               + tr + "</table></div>")
    # ② 빈 칸 채우기 — 육성 후보 + 찐 교사 블로거(강사풀에 없는 사람)
    B, S = _bloggers()
    names = {r.get("n") for r in rows if r.get("n")}
    matched = [k for k, b in B.items() if any(n and n in (b.get("name") or "") for n in names)] if names else []
    out = ""
    for s, l in gap[:24]:
        lvname = {"초": "초등", "중": "중등", "고": "고등"}[l]
        cand = sorted((r for r in rows if r["track"] == "육성 후보" and s in (r.get("sido") or "") and l in (r.get("lv") or "")),
                      key=lambda r: (not r.get("tag"), -r.get("y26", 0), -r.get("total", 0)))[:3]
        cs = "".join(f"<span class='ip-c ip-n'>{'🏆 ' if r.get('tag') else ''}{E(r.get('n') or '이름 잠김')} "
                     f"<span class='ip-m'>{E(r['tag']) if r.get('tag') else str(r.get('total', 0)) + '회'}</span></span>" for r in cand)
        bl = sorted((k for k in B if S[k]["region"] == s and S[k]["lv"] == lvname and S[k]["gen"] > 0 and B[k].get("com", 0) == 0 and k not in matched),
                    key=lambda k: (-S[k]["gen"], -S[k]["p60"]))[:3]
        bs = "".join(f"<span class='ip-c'><a href='{E(k)}' target='_blank' rel='noopener noreferrer'>{E(B[k].get('name') or '블로그')}</a></span>"
                     for k in bl if k.startswith("https://"))
        gs = "".join(f"<span class='ip-c ip-p'>{E(g.get('name') or g.get('theme') or '연구회')}</span>" for g in groups if g.get("sido") == s)[:600]
        out += f"<tr><td><b>{s} {lvname}</b></td><td>{cs or '<span class=ip-m>없음</span>'}</td><td>{bs or '<span class=ip-m>쌓이는 중</span>'}</td><td>{gs or '-'}</td></tr>"
    fill = sec("🌱 빈 칸 채우기 — 신규 강사 만들기",
               "우리 강사 0명인 칸마다 ① 강사풀 안의 육성 후보(올해 출강·1회 참여 중 활동 있는 분) ② 강사풀에 없는 찐 교사 블로거(학생 중심, 협찬 0) "
               "③ 그 지역 연구회(묶음 접촉 창구). 원칙: 개인 단독보다 연구회와 함께 제안, 출강 이력 확인 후 계약.",
               "<div style='overflow:auto'><table class='ip-t'><tr><th>빈 칸</th><th>강사풀 육성 후보</th><th>찐 교사 블로거(신규)</th><th>지역 연구회</th></tr>"
               + (out or "<tr><td colspan=4 class='ip-m'>빈 칸 없음</td></tr>") + "</table></div>"
               + f"<p class='ip-m'>블로그와 강사풀이 겹치는 분 {len(matched)}명(블로그 이름에 강사 이름이 들어간 경우만 — 대부분 별명이라 실제 겹침은 더 많을 수 있음)."
               + ("" if named else " 이름은 잠겨 있습니다(복호화 키 없는 빌드).") + "</p>")
    # ②-2 외부 검증 교사(수상·집필 등 — 채팅으로 추가)
    tg = sorted((r for r in rows if r.get("tag")), key=lambda r: (r.get("track") != "육성 후보", r.get("sido") or "힣"))
    tl = "".join(f"<tr><td>🏆 {E(r.get('n') or '이름 잠김')}</td><td>{E(r.get('a') or '')}</td><td>{E(r.get('sido') or '확인 필요')}</td>"
                 f"<td>{E(r.get('lv') or '')}</td><td>{E(r['track'])}</td><td>{E(r['tag'])}</td><td class='ip-m'>{E(r.get('note') or '')}</td>"
                 f"<td>{E(r.get('status') or '')}</td></tr>" for r in tg)
    award = (sec("🏆 외부 검증 교사 — 신규 강사 1순위", "수상·집필 등 바깥에서 검증된 현장 교사. 빈 칸(시도×학교급)에 있으면 먼저 접촉. "
                 "기존 우리 강사가 수상한 경우는 갈래를 그대로 두고 표시만 붙임.",
                 "<div style='overflow:auto'><table class='ip-t'><tr><th>교사</th><th>소속</th><th>시도</th><th>학교급</th><th>갈래</th><th>근거</th><th>특기</th><th>상태</th></tr>"
                 + tl + "</table></div>") if tl else "")
    # ②-3 경쟁 연수원 출강 기록(티처빌·아이스크림 공개 과정·실시간 연수 강사와 이름 대조)
    comp = ""
    try:
        import competitor_instructors as ci
        idx, cdate = ci.by_name()
    except Exception:  # noqa: BLE001
        idx, cdate = {}, ""
    if idx and named:
        hit = [(r, idx[r["n"]]) for r in rows if r.get("n") in idx]
        tcnt = Counter(r["track"] for r, _ in hit)
        hit.sort(key=lambda x: (TRACKS.index(x[0]["track"]) if x[0]["track"] in TRACKS else 9, -len(x[1])))
        cl = ""
        for r, acts in hit[:60]:
            sites = Counter(f"{a[0]} {a[1].split('·')[0]}" for a in acts)
            ex = "; ".join(dict.fromkeys(a[2][:30] for a in acts))[:90]
            cl += (f"<tr><td>{'🏆 ' if r.get('tag') else ''}{E(r['n'])}</td><td>{E(r['track'])}</td><td>{E(r.get('sido') or '')}</td>"
                   f"<td>{E(' · '.join(f'{k} {v}' for k, v in sites.items()))}</td><td class='ip-m'>{E(ex)}</td></tr>")
        comp = sec("🔎 경쟁 연수원 출강 기록",
                   f"티처빌·아이스크림 공개 과정 화면의 강사 이름·실시간 연수 진행자와 우리 강사풀 이름이 같은 경우(주 1회, 기준 {E(cdate)}). "
                   "동명이인일 수 있으니 소속·경력으로 확인. 우리 핵심 강사가 경쟁사에도 서면 '전속·우선 협력' 제안 대상, 경쟁사에서 검증된 육성 후보는 영입 1순위.",
                   "<p style='margin:0 0 6px'>" + " · ".join(f"{E(t)} <b>{tcnt.get(t, 0)}</b>명" for t in TRACKS) + "</p>"
                   + "<div style='overflow:auto'><table class='ip-t'><tr><th>강사</th><th>갈래</th><th>시도</th><th>경쟁사 활동</th><th>과정 예</th></tr>"
                   + (cl or "<tr><td colspan=5 class='ip-m'>겹치는 이름 없음</td></tr>") + "</table></div>")
    # ③ 파트너 · 고경력 목록(따로 관리)
    pr = sorted((r for r in rows if r["track"] == "파트너" or (r.get("hi") and r["track"] != "1회")), key=lambda r: -r.get("total", 0))[:30]
    pl = "".join(f"<tr><td>{E(r.get('n') or '이름 잠김')}</td><td>{E(r.get('sido') or '')}</td><td>{E(r.get('lv') or '')}</td><td>{E(r['track'])}"
                 f"{' · 고경력' if r.get('hi') else ''}</td><td>{r.get('total', 0)}</td><td>{E(r.get('status') or '')}</td></tr>" for r in pr)
    part = sec("🤝 파트너·고경력 강사(따로 관리)",
               "단체 대표·협회 소속·연구회 대표, 그리고 출강 횟수 상위 5% 고경력. 협업 파트너로 관리하되, 지역 '우리 강사' 육성의 멘토 역할을 맡기는 방향을 검토.",
               "<div style='overflow:auto'><table class='ip-t'><tr><th>강사</th><th>시도</th><th>학교급</th><th>구분</th><th>출강</th><th>상태</th></tr>" + pl + "</table></div>")
    # ④ 연구회
    gl = "".join(f"<tr><td>{E(g.get('sido') or '')}</td><td>{E(g.get('name') or '이름 잠김')}</td><td>{E(g.get('theme') or '')}</td>"
                 f"<td>{E(g.get('verify') or '')}</td><td>{g.get('score', 0)}</td><td>{E(g.get('status') or '')}</td></tr>"
                 for g in sorted(groups, key=lambda g: (SIDO.index(g['sido']) if g.get('sido') in SIDO else 99, -g.get('score', 0))))
    grp = sec("🏫 연구회(묶음 접촉 창구)", "검증 등급 A=공식 출처 확인·B=간접·C=약함. 연구회 대표에게 단일 제안 → 소속 교사를 '우리 강사'로 육성하는 경로.",
              "<div style='overflow:auto'><table class='ip-t'><tr><th>시도</th><th>연구회</th><th>주제</th><th>검증</th><th>점수</th><th>상태</th></tr>" + gl + "</table></div>")
    return mapx + award + comp + fill + part + grp


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "seed":
        seed(sys.argv[2])
    elif cmd == "load":
        sys.exit(load())
    else:
        print(__doc__)
