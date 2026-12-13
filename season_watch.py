#!/usr/bin/env python3
"""2027 시즌 감시 (U1, 2026-12-11 사용자 승인) — 12~2월에만 켜진다.

교육청 2027 주요업무계획·예산 확정·연수 시행계획이 몰려 나오는 시기라, 이미 매일 쌓이는
history/edu_office_signals.jsonl(교육청 보도 신호)을 시도 17곳 × '계획 공개 신호'로 다시 묶는다.
  - track(): 시도별 최근 60일 계획 신호 수·업무계획 기사(가장 최근)·상태
  - fresh_todo(): 최근 2일 안에 새로 잡힌 업무계획·시행계획 기사 → 판세 '오늘 볼 것'
  - build(sec): 관리 › 교육청 인사이트 맨 위 '📅 2027 시즌 감시' 표
추가 수집·외부 호출 없음(비용 0). 3월이 되면 화면에서 자동으로 빠진다.
(2026-12-13 추가) read_plans(): 키에 Browser Rendering 권한이 있으면 '가장 최근 계획 기사' 원문(공개 기사)을 읽어
  우리 연수 주제어(AI·디지털·교권·기초학력 등) 등장 횟수만 뽑는다. 기사당 1번만 읽고(live/season_read.json 캐시),
  실행당 새 기사 최대 SEASON_READ_MAX(기본 5)건, 결과는 KV 에 보관해 배포 사이에 이어짐 — 무료 하루 10분 안. 본문은 저장하지 않는다.
"""
import html
import json
import os
import re
from urllib.request import Request, urlopen
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).parent
SIDO = ["서울", "부산", "대구", "인천", "전남광주", "대전", "울산", "세종", "경기", "강원", "충북", "충남", "전북", "전남", "경북", "경남", "제주"]
WP = re.compile(r"주요\s?업무\s?계획|업무계획|교육\s?계획|기본계획|시행계획|운영계획|정책\s?방향|중점\s?과제")
E = lambda s: html.escape(str(s if s is not None else ""))


def in_season(today=None):
    return (today or date.today()).month in (12, 1, 2)


def _rows():
    out = []
    p = HERE / "history" / "edu_office_signals.jsonl"
    if p.exists():
        for ln in p.read_text(encoding="utf-8").splitlines():
            try:
                r = json.loads(ln)
            except ValueError:
                continue
            if re.match(r"\d{4}-\d\d-\d\d", str(r.get("d", ""))):
                out.append(r)
    return out


def track(today=None):
    today = today or date.today()
    since = (today - timedelta(days=60)).isoformat()
    rows = [r for r in _rows() if r["d"] >= since]
    out = []
    for s in SIDO:
        mine = [r for r in rows if r.get("s") == s]
        plan = [r for r in mine if r.get("plan")]
        wp = sorted((r for r in mine if WP.search(r.get("t", "")) and ("2027" in r.get("t", "") or "내년" in r.get("t", "") or r.get("plan"))),
                    key=lambda r: r["d"], reverse=True)
        st = "공개 신호" if wp else ("준비 신호" if plan else "조용")
        out.append(dict(s=s, n=len(mine), plan=len(plan), wp=wp[0] if wp else None, st=st))
    return out


def fresh_todo(today=None):
    """시즌 중 최근 2일 업무계획·시행계획 기사(판세 '오늘 볼 것'용, 최대 2건)."""
    today = today or date.today()
    if not in_season(today):
        return []
    since = (today - timedelta(days=2)).isoformat()
    hits = [r for r in _rows() if r["d"] >= since and WP.search(r.get("t", "")) and r.get("plan")]
    return sorted(hits, key=lambda r: r["d"], reverse=True)[:2]


TOPICS = {"AI·디지털": r"AI|인공지능|디지털|에듀테크|AIDT|데이터", "교권·생활지도": r"교권|교육활동\s?보호|생활지도|민원", "기초학력": r"기초학력|문해력|수리력|학습\s?지원",
          "미래교육·IB": r"IB|미래교육|고교학점제|자율|혁신", "교원 연수·역량": r"연수|역량|전문성|교원\s?학습", "마음건강·안전": r"마음|정서|상담|안전|심리",
          "특수·다문화": r"특수교육|다문화|이주배경|통합교육", "늘봄·돌봄": r"늘봄|돌봄|방과후", "독서·인문": r"독서|인문|토론", "진로·직업": r"진로|직업|취업"}
CACHE = HERE / "live" / "season_read.json"


def _kv(tok, acc, method="GET", body=None):
    """원문 읽기 결과 보관(KV 'cache:season_read') — 배포 사이에 이어져 같은 기사를 다시 읽지 않게. 실패하면 None."""
    try:
        base = f"https://api.cloudflare.com/client/v4/accounts/{acc}/storage/kv/namespaces"
        H = {"Authorization": f"Bearer {tok}"}
        with urlopen(Request(base + "?per_page=100", headers=H), timeout=20) as r:
            kid = next((x["id"] for x in json.loads(r.read()).get("result") or [] if x.get("title") == os.environ.get("KV_NAMESPACE", "vs-insight-kv")), None)
        if not kid:
            return "KV없음"
        url = f"{base}/{kid}/values/cache:season_read"
        if method == "GET":
            with urlopen(Request(url, headers=H), timeout=20) as r:
                return json.loads(r.read().decode("utf-8"))
        with urlopen(Request(url, data=body.encode(), method="PUT", headers=dict(H, **{"Content-Type": "text/plain"})), timeout=20) as r:
            return r.status
    except Exception as e:  # noqa: BLE001 — 값·주소는 남기지 않고 코드만
        return getattr(e, "code", None) or type(e).__name__


def read_plans(T):
    """계획 기사 원문 → 주제어 횟수(공개 기사만). 권한·키가 없거나 실패하면 캐시만 쓴다."""
    try:
        C = json.loads(CACHE.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        C = {}
    tok, acc = os.environ.get("CLOUDFLARE_API_TOKEN"), os.environ.get("CLOUDFLARE_ACCOUNT_ID")
    if tok and acc:
        K = _kv(tok, acc)
        if isinstance(K, dict):
            C = {**K, **C}
    cap, n = int(os.environ.get("SEASON_READ_MAX", "5") or 5), 0
    for x in T:
        u = str((x.get("wp") or {}).get("u") or "")
        if not u.startswith("https://") or u in C or not (tok and acc) or n >= cap:
            continue
        n += 1
        try:
            req = Request(f"https://api.cloudflare.com/client/v4/accounts/{acc}/browser-rendering/markdown",
                          data=json.dumps({"url": u}).encode(), headers={"Authorization": f"Bearer {tok}", "Content-Type": "application/json"})
            with urlopen(req, timeout=60) as r:
                md = str((json.loads(r.read().decode("utf-8", "replace")) or {}).get("result") or "")
        except Exception as e:  # noqa: BLE001
            code = getattr(e, "code", 0)
            if code in (401, 403):  # 권한 없음 — 이번 실행은 그만(원인 코드만 출력, 키 값 없음)
                try:
                    er = (json.loads(e.read().decode("utf-8", "replace")).get("errors") or [{}])[0]
                    why = f"{er.get('code', '')} {str(er.get('message', ''))[:60]}"
                except Exception:  # noqa: BLE001
                    why = ""
                print(f"[시즌 감시] 원문 읽기 권한 없음(HTTP {code} {why})")
                break
            continue
        if len(md) < 200:
            continue
        kw = {k: len(re.findall(p, md)) for k, p in TOPICS.items()}
        C[u] = {"at": date.today().isoformat(), "kw": {k: v for k, v in sorted(kw.items(), key=lambda t: -t[1]) if v}, "len": len(md)}
    if n:
        try:
            CACHE.parent.mkdir(exist_ok=True)
            CACHE.write_text(json.dumps(C, ensure_ascii=False), encoding="utf-8")
        except Exception:  # noqa: BLE001
            pass
        st = _kv(tok, acc, "PUT", json.dumps(C, ensure_ascii=False)) if tok and acc else None
        print(f"[시즌 감시] 계획 기사 원문 읽기 {n}건 시도 · 누적 {len(C)}건 · 보관 {'O' if st == 200 else 'X(' + str(st) + ')'}")
    return C


def build(sec):
    today = date.today()
    if not in_season(today):
        return ""
    T = track(today)
    RD = read_plans(T)
    kwcell = lambda x: " · ".join(f"{E(k)} {v}" for k, v in list((RD.get(str((x.get('wp') or {}).get('u') or '')) or {}).get('kw', {}).items())[:3]) or "-"
    col = {"공개 신호": "#15803d", "준비 신호": "#b45309", "조용": "var(--muted)"}
    rows = "".join(
        f"<tr><td><b>{E(x['s'])}</b></td><td><span style='color:{col[x['st']]};font-weight:700'>{E(x['st'])}</span></td>"
        f"<td style='text-align:right'>{x['plan']}</td><td style='text-align:right'>{x['n']}</td>"
        f"<td>{(E(x['wp']['d'][5:]) + ' ' + (('<a href=' + chr(34) + E(x['wp']['u']) + chr(34) + ' target=_blank rel=' + chr(34) + 'noopener noreferrer' + chr(34) + '>') if str(x['wp'].get('u', '')).startswith('https://') else '') + E(x['wp']['t'][:60]) + ('</a>' if str(x['wp'].get('u', '')).startswith('https://') else '')) if x['wp'] else '-'}</td><td style='font-size:12px'>{kwcell(x)}</td></tr>"
        for x in sorted(T, key=lambda x: ({"공개 신호": 0, "준비 신호": 1, "조용": 2}[x["st"]], -x["plan"])))
    pub = sum(1 for x in T if x["st"] == "공개 신호")
    quiet = [x["s"] for x in T if x["st"] == "조용"]
    body = (f"<p style='margin:0 0 8px;font-size:13px'>계획 공개 신호 <b>{pub}/17</b>곳 · 조용한 곳 {len(quiet)}곳"
            + (f" ({E(', '.join(quiet[:8]))}{' 외' if len(quiet) > 8 else ''})" if quiet else "") + "</p>"
            "<div class='tbl-wrap'><table style='width:100%;border-collapse:collapse;font-size:13px'><thead><tr>"
            + "".join(f"<th style='text-align:left;padding:6px 8px;border-bottom:1px solid var(--border);font-size:12px;color:var(--muted)'>{c}</th>"
                      for c in ("시도", "상태", "계획 신호", "전체 보도", "가장 최근 계획 기사", "원문 핵심 주제"))
            + "</tr></thead><tbody>" + rows.replace("<td", "<td style='padding:6px 8px;border-bottom:1px solid var(--border);vertical-align:top'") + "</tbody></table></div>")
    return sec("📅 2027 시즌 감시 (12~2월)",
               "교육청 2027 주요업무계획·연수 시행계획이 공개되는 시기입니다. 최근 60일 교육청 보도에서 계획 신호를 시도별로 묶었습니다. "
               "'원문 핵심 주제'는 기사 원문에 자주 나온 연수 주제(횟수)입니다. '공개 신호'가 뜬 시도는 이 주제를 우리 2027 과정과 맞춰 보고, '조용'한 시도는 1~2월 공개를 기다립니다. 3월에 자동으로 빠집니다.", body)


if __name__ == "__main__":
    for x in track():
        print(x["s"], x["st"], x["plan"], x["n"], (x["wp"] or {}).get("t", "")[:50])
    print(fresh_todo())
