#!/usr/bin/env python3
"""
☁️ 클라우드 운영(관리 › 운영 › 시스템·키 상태 묶음, 2026-12-13 사용자 승인).
Cloudflare 무료 기능을 '쓸 수 있나 → 잘 돌고 있나 → 얼마나 쓰나' 한 칸에 모은다. 관리 비밀번호 암호문 안에만 들어간다.
  ① 기능 권한 지도(GET 응답 코드만)  ② 방문 집계(쿠키 없음, 일별·기기별)  ③ 로그인 관문 기록(횟수·계정 수만, 이메일 미표시)
  ④ 백업 Worker 상태(기록장 암호문·V2030, 14일 보관)  ⑤ AI Gateway(무료 AI 경유 기록)  ⑥ 단초 신호 ↔ 공개 뉴스 연결 추천(Vectorize)
키·ID·이메일은 화면과 로그에 쓰지 않는다. 호출은 실행당 상한(CF_OPS_MAX_CALLS, 기본 40). 실패하면 그 칸만 '데이터 준비 중'.
"""
import hashlib
import html
import json
import os
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

HERE = Path(__file__).resolve().parent
E = html.escape
API = "https://api.cloudflare.com/client/v4"
KST = timezone(timedelta(hours=9))
_calls = [0]
CAP = int(os.environ.get("CF_OPS_MAX_CALLS", "40") or 40)

FEATURES = [  # (이름, 경로, 쓰임)
    ("Pages", "pages/projects", "대시보드 본체"),
    ("D1", "d1/database?per_page=5", "기록장·V2030 저장소"),
    ("KV", "storage/kv/namespaces?per_page=1", "기기 간 설정 공유·백업 보관"),
    ("Workers", "workers/scripts", "매일 백업 예약 실행"),
    ("Workers AI", "ai/models/search?per_page=1", "무료 AI 2순위"),
    ("Web Analytics", "rum/site_info/list", "쿠키 없는 방문 집계"),
    ("Access", "access/apps", "이메일 로그인 관문"),
    ("Notifications", "alerting/v3/policies", "배포 실패 메일"),
    ("AI Gateway", "ai-gateway/gateways", "무료 AI 캐시·횟수 제한"),
    ("Vectorize", "vectorize/v2/indexes", "뜻으로 찾기(신호↔뉴스)"),
    ("Browser Rendering", "browser-rendering/json", "공개 화면 읽기(하루 10분)"),
    ("Durable Objects", "workers/durable_objects/namespaces", "보류: 지금 규모엔 불필요"),
    ("Queues", "queues", "보류: 지금 규모엔 불필요"),
    ("Workflows", "workflows", "보류: 알림 수단(메일) 준비 후"),
    ("Turnstile", "challenges/widgets", "보류: 공개 설문 만들 때"),
    ("R2", "r2/buckets", "보류: 결제수단 등록 필요"),
]


def _env():
    return os.environ.get("CLOUDFLARE_API_TOKEN"), os.environ.get("CLOUDFLARE_ACCOUNT_ID")


def call(path, body=None, method=None, raw=False, ctype="application/json", base=None):
    """(HTTP 코드, JSON) — 오류 문구에 키가 섞이지 않게 코드만 돌려준다."""
    tok, acc = _env()
    if not tok or not acc or _calls[0] >= CAP:
        return 0, None
    _calls[0] += 1
    url = (base or f"{API}/accounts/{acc}/") + path
    data = None if body is None else (body if raw else json.dumps(body).encode())
    req = Request(url, data=data, method=method or ("POST" if data else "GET"),
                  headers={"Authorization": f"Bearer {tok}", "Content-Type": ctype})
    try:
        with urlopen(req, timeout=30) as r:
            t = r.read().decode("utf-8", "replace")
            return r.status, (json.loads(t) if t.strip().startswith(("{", "[")) else t)
    except HTTPError as e:
        try:
            return e.code, json.loads(e.read().decode("utf-8", "replace"))
        except Exception:  # noqa: BLE001
            return e.code, None
    except Exception:  # noqa: BLE001
        return -1, None


def features():
    return [(n, call(p)[0], use) for n, p, use in FEATURES]


def _gql(query, var):
    c, d = call("", {"query": query, "variables": var}, base=f"{API}/graphql")
    if c != 200 or not isinstance(d, dict) or d.get("errors"):
        return None
    return d.get("data")


def visits(host):
    c, d = call("rum/site_info/list?per_page=100")
    key = host.split(".")[0]
    tag = next((x.get("site_tag") for x in ((d or {}).get("result") or [])
                if key in str(x.get("host", "")) + " " + str((x.get("ruleset") or {}).get("zone_name", ""))), None) if c == 200 else None
    if not tag:
        return None
    now = datetime.now(timezone.utc)
    q = """query($a:string!,$s:string!,$f:Time!,$t:Time!){viewer{accounts(filter:{accountTag:$a}){
      d: rumPageloadEventsAdaptiveGroups(limit:14, filter:{siteTag:$s, datetime_geq:$f, datetime_leq:$t}, orderBy:[date_ASC]){count sum{visits} dimensions{date}}
      v: rumPageloadEventsAdaptiveGroups(limit:5, filter:{siteTag:$s, datetime_geq:$f, datetime_leq:$t}, orderBy:[count_DESC]){count dimensions{deviceType}}}}}"""
    data = _gql(q, {"a": _env()[1], "s": tag, "f": (now - timedelta(days=7)).isoformat(), "t": now.isoformat()})
    if not data:
        return {"ok": False}
    a = ((data.get("viewer") or {}).get("accounts") or [{}])[0]
    days = [(x["dimensions"]["date"], x["count"], (x.get("sum") or {}).get("visits", 0)) for x in a.get("d") or []]
    dev = [((x.get("dimensions") or {}).get("deviceType") or "기타", x["count"]) for x in a.get("v") or []]
    return {"ok": True, "days": days, "dev": dev}


def logins():
    c, d = call("access/apps")
    if c != 200:
        return None
    apps = (d or {}).get("result") or []
    since = (datetime.now(timezone.utc) - timedelta(days=7)).strftime("%Y-%m-%dT%H:%M:%SZ")
    c2, d2 = call(f"access/logs/access_requests?limit=1000&direction=desc&since={since}")
    out = {"apps": len(apps), "session": sorted({a.get("session_duration") for a in apps if a.get("session_duration")})}
    if c2 == 200:
        R = (d2 or {}).get("result") or []
        ok = [r for r in R if r.get("allowed")]
        out.update(n=len(R), allowed=len(ok), denied=len(R) - len(ok),
                   users=len({hashlib.sha256(str(r.get("user_email", "")).encode()).hexdigest() for r in ok}),
                   country=Counter(r.get("country") or "?" for r in ok).most_common(3),
                   last=max((r.get("created_at", "") for r in ok), default=""))
    else:
        out["logs"] = c2
    return out


def backup():
    c, d = call("storage/kv/namespaces?per_page=100")
    kid = next((x["id"] for x in ((d or {}).get("result") or []) if x.get("title") == os.environ.get("KV_NAMESPACE", "vs-insight-kv")), None) if c == 200 else None
    if not kid:
        return None
    c, v = call(f"storage/kv/namespaces/{kid}/values/status:guard")
    return v if c == 200 and isinstance(v, dict) else {"pending": True}


def gateway():
    gid = os.environ.get("CF_AIG_ID", "vs-insight")
    c, d = call(f"ai-gateway/gateways/{gid}")
    if c != 200:
        return {"code": c}
    c2, d2 = call(f"ai-gateway/gateways/{gid}/logs?per_page=50&order_by=created_at&order_by_direction=desc")
    L = (d2 or {}).get("result") or [] if c2 == 200 else []
    return {"code": 200, "n": ((d2 or {}).get("result_info") or {}).get("total_count", len(L)),
            "cached": sum(1 for x in L if x.get("cached")), "err": sum(1 for x in L if not x.get("success", True)), "seen": len(L)}


def _embed(texts):
    c, d = call("ai/run/@cf/baai/bge-m3", {"text": texts})
    return ((d or {}).get("result") or {}).get("data") if c == 200 else None


def vector_links():
    """단초 신호(어떤 사업 축에도 아직 안 이어진 것) ↔ 최근 공개 뉴스 요약줄 연결 추천. 공개 뉴스 요약과 신호의 '필요' 한 줄만 보낸다."""
    vx = os.environ.get("CF_VECTOR_INDEX", "vs-signals")
    if call(f"vectorize/v2/indexes/{vx}")[0] != 200:
        return None
    c, d = call("d1/database?per_page=100")
    vid = next((x["uuid"] for x in ((d or {}).get("result") or []) if x.get("name") == os.environ.get("V2030_DB", "vs-v2030")), None)
    if not vid:
        return None
    c, d = call(f"d1/database/{vid}/query", {"sql": "SELECT id, need FROM v_orphan_signal LIMIT 8"})
    sig = ((((d or {}).get("result") or [{}])[0]).get("results") or []) if c == 200 else []
    news = []
    try:
        for ln in (HERE / "history/news_ai.jsonl").read_text(encoding="utf-8").splitlines()[-30:]:
            o = json.loads(ln)
            sm = o.get("summary")
            sm = json.loads(sm.replace("'", '"')) if isinstance(sm, str) and sm.startswith("[") else (sm or [])
            news += [(o.get("date", ""), str(s)[:160]) for s in sm if s]
    except Exception:  # noqa: BLE001
        pass
    if not sig or not news:
        return {"sig": len(sig), "news": len(news), "links": []}
    news = news[-90:]
    vecs = []
    for i in range(0, len(news), 30):
        v = _embed([t for _, t in news[i:i + 30]])
        if not v:
            return {"sig": len(sig), "news": len(news), "links": [], "err": "embed"}
        vecs += v
    nd = "\n".join(json.dumps({"id": hashlib.sha1(t.encode()).hexdigest()[:24], "values": v, "metadata": {"d": dt, "t": t}}, ensure_ascii=False)
                   for (dt, t), v in zip(news, vecs)).encode()
    call(f"vectorize/v2/indexes/{vx}/upsert", nd, raw=True, ctype="application/x-ndjson")
    sv = _embed([str(s.get("need") or "")[:200] for s in sig]) or []
    links = []
    for s, v in zip(sig, sv):
        c, d = call(f"vectorize/v2/indexes/{vx}/query", {"vector": v, "topK": 3, "returnMetadata": "all"})
        M = (((d or {}).get("result") or {}).get("matches") or []) if c == 200 else []
        links.append((s.get("id"), s.get("need"), [(m.get("score", 0), (m.get("metadata") or {}).get("d", ""), (m.get("metadata") or {}).get("t", "")) for m in M]))
    return {"sig": len(sig), "news": len(news), "links": links}


def _code(c):
    if c == 200:
        return "<b style='color:#0e7a6e'>사용 가능</b>"
    if c in (401, 403):
        return "<b style='color:#c2410c'>권한 없음</b>"
    if c in (404, 405):
        return "<b style='color:var(--muted)'>확인 불가</b>"
    return "<span style='color:var(--muted)'>데이터 준비 중</span>"


def build(sec=None):
    sec = sec or (lambda t, d, b: f"<section class='panel'><p class='panel-title'>{t}</p><p class='panel-desc'>{d}</p>{b}</section>")
    if not all(_env()):
        return sec("☁️ 클라우드 운영", "무료 클라우드 기능의 연결·사용 현황입니다.", "<p style='font-size:13px'>데이터 준비 중</p>")
    td = "padding:5px 8px;border-bottom:1px solid var(--border);text-align:left;vertical-align:top"
    tbl = lambda head, rows: ("<div class='tbl-wrap'><table style='width:100%;border-collapse:collapse;font-size:12.6px'><thead><tr>"
                              + "".join(f"<th style='{td}'>{h}</th>" for h in head) + "</tr></thead><tbody>"
                              + "".join("<tr>" + "".join(f"<td style='{td}'>{c}</td>" for c in r) + "</tr>" for r in rows) + "</tbody></table></div>")
    h4 = lambda t: f"<p style='font-weight:700;margin:14px 0 6px;font-size:13.5px'>{t}</p>"
    F = features()
    on = sum(1 for _, c, _ in F if c == 200)
    out = [f"<p style='font-size:13px;margin:0 0 6px'>기능 {len(F)}개 중 <b>{on}개 사용 가능</b> · 기준 {datetime.now(KST):%Y-%m-%d %H:%M} · 모두 무료 한도 안에서만 씁니다.</p>",
           "<details><summary style='cursor:pointer;font-size:13px'>① 기능 권한 지도 펼치기</summary>",
           tbl(("기능", "상태", "우리 쓰임새"), [(E(n), _code(c), E(u)) for n, c, u in F]), "</details>"]

    V = visits(os.environ.get("CF_PAGES_PROJECT", "vs-insight") + ".pages.dev")
    out.append(h4("② 최근 7일 방문(쿠키 없는 집계)"))
    if V and V.get("ok") and V["days"]:
        mx = max(c for _, c, _ in V["days"]) or 1
        out.append("<div style='display:flex;gap:4px;align-items:flex-end;height:70px;margin:4px 0'>" + "".join(
            f"<div title='{E(d)} 화면 {c} · 방문 {v}' style='flex:1;text-align:center;font-size:10px;color:var(--muted)'>"
            f"<div style='height:{max(3, int(52 * c / mx))}px;background:#2563eb;border-radius:3px 3px 0 0'></div>{E(d[5:])}</div>" for d, c, v in V["days"]) + "</div>")
        out.append(f"<p style='font-size:12.5px;margin:2px 0'>화면 열림 {sum(c for _, c, _ in V['days'])}회 · 방문 {sum(v for *_, v in V['days'])}회 · 기기 "
                   + " · ".join(f"{E(str(k))} {n}" for k, n in V["dev"]) + "</p>")
    else:
        out.append("<p style='font-size:12.5px;color:var(--muted)'>데이터 준비 중 — 집계는 배포 다음 날부터 쌓입니다"
                   + (" (집계 조회 권한 'Account Analytics 읽기'가 필요할 수 있음)" if V and not V.get("ok") else "") + ".</p>")

    L = logins()
    out.append(h4("③ 로그인 관문(최근 7일)"))
    if L and "n" in L:
        out.append(f"<p style='font-size:12.5px;margin:2px 0'>보호 앱 {L['apps']}개 · 로그인 허용 <b>{L['allowed']}회</b> · 서로 다른 계정 <b>{L['users']}명</b> · "
                   f"거부 <b style='color:{'#b91c1c' if L['denied'] else 'inherit'}'>{L['denied']}회</b> · 접속 국가 "
                   + ", ".join(f"{E(str(k))} {n}" for k, n in L["country"]) + (f" · 마지막 {E(L['last'][:16].replace('T', ' '))} UTC" if L.get("last") else "")
                   + "</p><p style='font-size:11.5px;color:var(--muted);margin:0'>이메일은 표시·저장하지 않고 계정 수만 셉니다. 모르는 국가·거부가 늘면 Access 정책을 점검하세요.</p>")
    elif L:
        out.append(f"<p style='font-size:12.5px'>보호 앱 {L['apps']}개 · 로그인 기록은 'Access 감사 로그 읽기' 권한이 있으면 표시됩니다.</p>")
    else:
        out.append("<p style='font-size:12.5px;color:var(--muted)'>데이터 준비 중</p>")

    B = backup()
    out.append(h4("④ 매일 백업(03:23, 14일 보관)"))
    if B and B.get("at"):
        v = B.get("v2030") or {}
        out.append(f"<p style='font-size:12.5px;margin:2px 0'>마지막 {E(str(B.get('day', '')))} · 기록장 {E(str(B.get('notes', '-')))}건(암호문 그대로) · V2030 "
                   + (", ".join(f"{E(k)} {n}" for k, n in v.items() if n and n > 0) or "-") + f" · 지난 백업 정리 {B.get('removed', 0)}건"
                   + (f" · <b style='color:#b91c1c'>오류 {E(B['err'])}</b>" if B.get("err") else "") + "</p>")
    else:
        out.append("<p style='font-size:12.5px;color:var(--muted)'>데이터 준비 중 — 첫 백업은 다음 새벽 03:23 이후 표시됩니다.</p>")

    G = gateway()
    out.append(h4("⑤ AI Gateway(무료 AI 경유)"))
    if G.get("code") == 200:
        out.append(f"<p style='font-size:12.5px;margin:2px 0'>누적 기록 {G.get('n', 0)}건 · 최근 {G.get('seen', 0)}건 중 캐시 재사용 {G.get('cached', 0)} · 실패 {G.get('err', 0)} · 같은 질문은 하루 동안 캐시, 1분 30회 상한</p>")
    else:
        out.append("<p style='font-size:12.5px;color:var(--muted)'>권한 추가 대기 — 토큰에 'AI Gateway 편집'을 더하면 다음 배포부터 자동으로 경유합니다(없으면 지금처럼 직접 호출).</p>")

    X = vector_links()
    out.append(h4("⑥ 단초 신호 ↔ 최근 뉴스 연결 추천"))
    if X and X.get("links"):
        rows = []
        for sid, need, M in X["links"]:
            best = [m for m in M if m[0] >= 0.55]
            rows.append((E(str(sid)), E(str(need or ""))[:90], "<br>".join(f"<b>{s:.2f}</b> {E(d[5:])} {E(t[:80])}" for s, d, t in best) or "<span style='color:var(--muted)'>가까운 뉴스 없음</span>"))
        out.append(tbl(("신호", "필요", "가까운 뉴스(유사도 0.55 이상)"), rows))
        out.append("<p style='font-size:11.5px;color:var(--muted);margin:4px 0 0'>뜻이 가까운 뉴스가 쌓이는 단초는 사업 축 연결 후보입니다. 연결은 채팅으로 말씀해 주시면 V2030 에 반영합니다.</p>")
    elif X is not None:
        out.append(f"<p style='font-size:12.5px;color:var(--muted)'>데이터 준비 중 (단초 {X.get('sig', 0)}건 · 뉴스 {X.get('news', 0)}줄)</p>")
    else:
        out.append("<p style='font-size:12.5px;color:var(--muted)'>권한 추가 대기 — 토큰에 'Vectorize 편집'을 더하면 다음 배포부터 표시됩니다.</p>")
    print(f"[클라우드 운영] 기능 {on}/{len(F)} · 방문 {'O' if V and V.get('ok') else 'X'} · 로그인 {'O' if L and 'n' in L else 'X'} · "
          f"백업 {'O' if B and B.get('at') else 'X'} · 게이트웨이 {G.get('code')} · 연결추천 {len((X or {}).get('links') or [])} · 호출 {_calls[0]}/{CAP}")
    return sec("☁️ 클라우드 운영", "무료 클라우드 기능이 잘 돌고 있는지(백업·로그인·방문·AI)를 한 칸에서 봅니다. 분기 첫 주 키 점검 때 함께 보세요.", "".join(out))


if __name__ == "__main__":
    print(build()[:2000])
