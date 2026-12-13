"""네이버 검색·데이터랩 호출 공통부(2026-12-13).

- 키: NAVER_CLIENT_ID / NAVER_CLIENT_SECRET(GitHub 시크릿). 값은 찍지 않는다.
- 새 방식(네이버 클라우드 API HUB, 카드 등록 계정)을 먼저 부르고, 안 되면 옛 방식(개발자센터 openapi)으로 한 번 더.
  · HUB: https://naverapihub.apigw.ntruss.com, 헤더 X-NCP-APIGW-API-KEY-ID / X-NCP-APIGW-API-KEY
    검색 경로 /search/v1/{news|blog|cafearticle|webkr} (응답 모양은 옛 방식과 같음: total·items).
  · 데이터랩 검색어 트렌드 HUB 경로 /search-trend/v1/search(확인됨, 변수 NAVER_HUB_DATALAB 로 바꿀 수 있음).
    쇼핑인사이트 /shopping/v1/{categories|category/keywords}(변수 NAVER_HUB_SHOPPING 로 바꿀 수 있음).
- 과금 보호(카드 등록 계정): 실행당 상한 NAVER_MAX_CALLS(기본 600, 하루 무료 25,000 의 일부). 넘으면 부르지 않고 오류.
호출부는 옛 주소(https://openapi.naver.com/v1/...)를 그대로 넘기면 된다.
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
