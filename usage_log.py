"""외부 AI·네이버 호출 횟수 기록(2026-12-13 사용자 지시: 주 1회 사용량 보고).

- 실행 중에는 메모리에만 센다(add). 프로세스가 끝날 때 한 번, Cloudflare D1(vs-insight-notes · usage_log 표)에 묶어서 쓴다.
- 횟수·성공 여부만 남긴다(프롬프트·응답·키 없음). CLOUDFLARE_API_TOKEN·ACCOUNT_ID 가 없으면 아무것도 안 한다.
- 표: usage_log(day, src=워크플로 이름, prov=제공자, ok, fail, ms, at). 무료 D1 쓰기 하루 10만 행 — 실행당 몇 행.
"""
import atexit
import json
import os
import time
import urllib.request
from datetime import datetime, timedelta, timezone

KST = timezone(timedelta(hours=9))
_C = {}  # prov -> [ok, fail, ms]
_on = [False]


def add(prov, ok=True, ms=0):
    c = _C.setdefault(str(prov)[:40], [0, 0, 0])
    c[0 if ok else 1] += 1
    c[2] += int(ms or 0)
    if not _on[0]:
        _on[0] = True
        atexit.register(flush)


def _req(url, tok, data=None, method="GET"):
    r = urllib.request.Request(url, data=json.dumps(data).encode() if data is not None else None, method=method,
                               headers={"Authorization": f"Bearer {tok}", "Content-Type": "application/json", "User-Agent": "vs-insight-dashboard/1.0"})
    with urllib.request.urlopen(r, timeout=20) as f:
        return json.loads(f.read())


def flush():
    tok, acc = os.environ.get("CLOUDFLARE_API_TOKEN"), os.environ.get("CLOUDFLARE_ACCOUNT_ID")
    if not (_C and tok and acc) or os.environ.get("USAGE_LOG_OFF") == "1":
        return
    try:
        base = f"https://api.cloudflare.com/client/v4/accounts/{acc}/d1/database"
        dbs = _req(base + "?name=vs-insight-notes", tok).get("result") or []
        did = next((d["uuid"] for d in dbs if d.get("name") == "vs-insight-notes"), None)
        if not did:
            return
        now = datetime.now(KST)
        src = (os.environ.get("GITHUB_WORKFLOW") or "local")[:60]
        rows = list(_C.items())[:30]
        sql = "INSERT INTO usage_log(day,src,prov,ok,fail,ms,at) VALUES " + ",".join(["(?,?,?,?,?,?,?)"] * len(rows))
        params = []
        for p, (ok, fail, ms) in rows:
            params += [now.date().isoformat(), src, p, str(ok), str(fail), str(ms), now.strftime("%H:%M")]
        _req(f"{base}/{did}/query", tok, {"sql": sql, "params": params}, "POST")
        _C.clear()
    except Exception as e:  # noqa: BLE001 — 기록 실패가 본 작업을 막지 않게(코드만)
        print(f"[사용량 기록] 건너뜀: {getattr(e, 'code', type(e).__name__)}")


class Timer:
    def __init__(self):
        self.t = time.time()

    def ms(self):
        return int((time.time() - self.t) * 1000)
