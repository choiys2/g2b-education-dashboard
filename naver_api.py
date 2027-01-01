"""네이버 검색·데이터랩 호출 공통부(2026-12-13).

- 키: NAVER_CLIENT_ID / NAVER_CLIENT_SECRET(GitHub 시크릿). 값은 찍지 않는다.
- 새 방식(네이버 클라우드 API HUB, 카드 등록 계정)을 먼저 부르고, 안 되면 옛 방식(개발자센터 openapi)으로 한 번 더.
  · HUB: https://naverapihub.apigw.ntruss.com, 헤더 X-NCP-APIGW-API-KEY-ID / X-NCP-APIGW-API-KEY
    검색 경로 /search/v1/{news|blog|cafearticle|webkr} (응답 모양은 옛 방식과 같음: total·items).
  · 데이터랩 검색어 트렌드 HUB 경로 /search-trend/v1/search(확인됨, 변수 NAVER_HUB_DATALAB 로 바꿀 수 있음).
    쇼핑인사이트 /shopping/v1/{categories|category/keywords}(변수 NAVER_HUB_SHOPPING 로 바꿀 수 있음).
- 과금 보호(카드 등록 계정): 실행당 상한 NAVER_MAX_CALLS(기본 600, 하루 무료 25,000 의 일부). 넘으면 부르지 않고 오류.
호출부는 옛 주소(https://openapi.naver.com/v1/...)를 그대로 넘기면 된다.
- 2026-12-30: 네이버 클라우드 공지 — 2027-01-25 16시부터 HUB 검색은 한 번에 20건, 최신순(sort=date) 없음.
  HUB 가 오류 없이 20건·관련도순으로 주면 '실패 시 옛 방식' 장치가 안 돌아 최신 글이 조용히 빠진다. 그래서
  · 최신순이거나 20건 넘는 검색은 옛 방식(개발자센터, 이번 변경 대상 아님)을 먼저 부른다.
  · 옛 방식이 안 되면 HUB 에서 20건씩 나눠(start) 받아 합치고, 받은 뒤 날짜순으로 다시 정렬한다.
  · HUB 가 최신순을 무시한 것으로 보이면 Actions 경고를 남기고 사용량 기록에 '네이버:최신순무시'로 센다.
"""
import json
import os
import re
import urllib.parse
import urllib.request
from urllib.error import HTTPError

HUB = "https://naverapihub.apigw.ntruss.com"
UA = "vs-insight-dashboard/1.0"
_calls = [0]
_hub_dead = [False]  # HUB 가 인증 오류면 그 실행에선 옛 방식만


def has_key():
    return bool(os.environ.get("NAVER_CLIENT_ID") and os.environ.get("NAVER_CLIENT_SECRET"))


def _hub_url(url):
    p = urllib.parse.urlsplit(url)
    m = re.match(r"/v1/search/(\w+)\.json$", p.path)
    if m:
        return f"{HUB}/search/v1/{m.group(1)}" + (f"?{p.query}" if p.query else "")
    if p.path == "/v1/datalab/search":  # 2026-12-13 연결 시험으로 확인
        return HUB + (os.environ.get("NAVER_HUB_DATALAB") or "/search-trend/v1/search")
    if p.path.startswith("/v1/datalab/shopping/"):  # 쇼핑인사이트: /v1/datalab/shopping/X → /shopping/v1/X (HUB 문서 /shopping/v1/categories)
        return HUB + (os.environ.get("NAVER_HUB_SHOPPING") or "/shopping/v1/" + p.path[len("/v1/datalab/shopping/"):])
    return None


def _open(url, data, headers, timeout):
    h = {"User-Agent": UA, **headers}
    if data is not None:
        h["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=h)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8")


def _kind(url):
    return "네이버:데이터랩" if "/datalab/" in url and "/shopping/" not in url else "네이버:쇼핑" if "/shopping/" in url else "네이버:검색"


def _log(url, ok):
    try:
        __import__("usage_log").add(_kind(url), ok)  # 횟수만(주간 사용량 보고)
    except Exception:  # noqa: BLE001
        pass


HUB_MAX = 20  # 2027-01-25 부터 HUB 검색 한 번 최대 건수


def _qs(url):
    return dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(url).query))


def _needs_old_first(url, data):
    """최신순이거나 20건 넘게 부르는 검색이면 옛 방식을 먼저(HUB 제한 대상)."""
    if data is not None or not re.search(r"/v1/search/\w+\.json", url):
        return False
    q = _qs(url)
    return q.get("sort") == "date" or int(q.get("display") or 10) > HUB_MAX


def _pub(it):
    """정렬용 날짜 키(news: pubDate RFC822, blog·cafe: postdate YYYYMMDD). 없으면 빈 값."""
    from email.utils import parsedate_to_datetime
    if it.get("pubDate"):
        try:
            return parsedate_to_datetime(it["pubDate"]).strftime("%Y%m%d%H%M%S")
        except Exception:  # noqa: BLE001
            return ""
    return (it.get("postdate") or "") + "000000" if it.get("postdate") else ""


def _warn_sort(url, items):
    keys = [k for k in (_pub(i) for i in items) if k]
    if len(keys) >= 3 and keys != sorted(keys, reverse=True):
        print(f"::warning::네이버 HUB 가 최신순을 무시한 것으로 보임({urllib.parse.urlsplit(url).path}) — 받은 뒤 날짜순 정렬함")
        try:
            __import__("usage_log").add("네이버:최신순무시", False)
        except Exception:  # noqa: BLE001
            pass


def _hub_paged(url, cid, sec, timeout):
    """HUB 에서 20건씩 나눠 받아 합친 뒤 날짜순 정렬한 응답(문자열, 옛 방식과 같은 모양)."""
    q = _qs(url)
    want = max(1, min(int(q.get("display") or 10), 100))
    start0 = int(q.get("start") or 1)
    base = urllib.parse.urlsplit(_hub_url(url))
    items, total, last = [], 0, None
    cap = int(os.environ.get("NAVER_MAX_CALLS", "600") or 600)
    for st in range(start0, start0 + want, HUB_MAX):
        if _calls[0] >= cap:
            break
        q2 = {**q, "display": min(HUB_MAX, start0 + want - st), "start": st}
        q2.pop("sort", None)  # 2027-01-25 부터 HUB 에 없음(남겨 두면 오류 날 수 있음)
        u = urllib.parse.urlunsplit(base._replace(query=urllib.parse.urlencode(q2)))
        _calls[0] += 1
        try:
            d = json.loads(_open(u, None, {"X-NCP-APIGW-API-KEY-ID": cid, "X-NCP-APIGW-API-KEY": sec}, timeout))
            _log(url, True)
        except HTTPError:
            _log(url, False)
            if not items:
                raise
            break
        last = d
        total = d.get("total", total)
        got = d.get("items") or []
        items += got
        if len(got) < q2["display"] or st + HUB_MAX > 1000:  # 끝까지 받음(start 최대 1000)
            break
    if q.get("sort") == "date":
        _warn_sort(url, items)
        items.sort(key=_pub, reverse=True)
    out = dict(last or {})
    out.update({"total": total, "start": start0, "display": len(items), "items": items})
    return json.dumps(out, ensure_ascii=False)


def fetch(url, data=None, timeout=20):
    """url: 옛 방식 주소. data: dict(POST JSON) 또는 None. 응답 본문(문자열). 실패하면 마지막 오류를 그대로 올린다."""
    cid, sec = os.environ.get("NAVER_CLIENT_ID"), os.environ.get("NAVER_CLIENT_SECRET")
    if not (cid and sec):
        raise RuntimeError("NAVER 키 없음")
    cap = int(os.environ.get("NAVER_MAX_CALLS", "600") or 600)
    if _calls[0] >= cap:
        raise RuntimeError(f"NAVER 실행당 상한 {cap}회 도달")
    body = json.dumps(data).encode() if isinstance(data, (dict, list)) else data
    err = None
    if _needs_old_first(url, data):
        _calls[0] += 1
        try:
            r = _open(url, body, {"X-Naver-Client-Id": cid, "X-Naver-Client-Secret": sec}, timeout)
            _log(url, True)
            return r
        except Exception as e:  # noqa: BLE001  옛 방식 인증 오류·시간 초과 모두 HUB 로
            _log(url, False)
            if _hub_dead[0]:
                raise
            try:
                return _hub_paged(url, cid, sec, timeout)
            except HTTPError as e2:
                if e2.code in (401, 403):
                    _hub_dead[0] = True
                raise e if (e2.code in (401, 403) and isinstance(e, HTTPError)) else e2
    hub = None if _hub_dead[0] else _hub_url(url)
    if hub:
        _calls[0] += 1
        try:
            r = _open(hub, body, {"X-NCP-APIGW-API-KEY-ID": cid, "X-NCP-APIGW-API-KEY": sec}, timeout)
            _log(url, True)
            return r
        except HTTPError as e:
            _log(url, False)
            err = e
            if e.code in (401, 403):
                _hub_dead[0] = True
    _calls[0] += 1
    try:
        r = _open(url, body, {"X-Naver-Client-Id": cid, "X-Naver-Client-Secret": sec}, timeout)
        _log(url, True)
        return r
    except HTTPError as e:
        _log(url, False)
        # 옛 방식이 인증 오류(401/403)이고 HUB 가 다른 이유로 실패했으면 HUB 쪽 오류가 더 쓸모 있다
        raise err if (err is not None and e.code in (401, 403)) else e


def fetch_json(url, data=None, timeout=20):
    return json.loads(fetch(url, data, timeout))
