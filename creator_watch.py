#!/usr/bin/env python3
"""교사 크리에이터 생태계 움직임 주간 수집 (사용자 지시 2026-12-12) -> history/creator_watch.enc.json (공개키 암호화).

- 대상 목록: static_data/creator_watch.enc.json (STRATEGY_KEY 로만 복호화 — 개인 실명·검색어는 평문으로 두지 않음).
- 사이트: 공개 첫 화면 1회 요청(제목·설명·소제목·링크 수·인스타그램 계정 링크), 지난 주와 비교해 바뀐 소제목만 기록.
- 뉴스: 네이버 검색 API(키 있을 때) → 없으면 구글 뉴스 RSS, 최근 90일 제목·날짜·출처만.
- 인스타그램: Meta 공식 API(META_IG_TOKEN·META_IG_USER_ID 있을 때만) 공개 비즈니스·크리에이터 계정의 팔로워·게시물 수.
  캡션 본문은 저장하지 않는다. 키가 없으면 계정 주소만 남긴다(화면에서 직접 확인).
- 로그에는 대상 이름을 남기지 않고 건수만. 외부 비용 0(무료 API·공개 페이지).
"""
import hashlib
import html as H
import json
import os
import re
import sys
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).parent
LIST = HERE / "static_data" / "creator_watch.enc.json"
OUT = HERE / "history" / "creator_watch.enc.json"
UA = {"User-Agent": "Mozilla/5.0 (compatible; edu-dashboard/1.0)"}
TAG = re.compile(r"<[^>]+>")
IG = re.compile(r"https?://(?:www\.)?instagram\.com/([A-Za-z0-9._]{2,30})/?", re.I)
KST = timezone(timedelta(hours=9))


def _key():
    return os.environ.get("STRATEGY_KEY", "")


def _dec(path):
    try:
        import strategy_crypto
        return strategy_crypto.decrypt(json.loads(path.read_text(encoding="utf-8")), _key())
    except Exception:  # noqa: BLE001
        return None


def get(url, headers=None, limit=600_000):
    req = urllib.request.Request(url, headers={**UA, **(headers or {})})
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.read(limit)


def site(url):
    try:
        raw = get(url).decode("utf-8", "replace")
    except Exception as e:  # noqa: BLE001
        return {"url": url, "ok": False, "err": type(e).__name__}
    body = re.sub(r"(?is)<(script|style|noscript)[^>]*>.*?</\1>", " ", raw)
    pick = lambda pat: H.unescape(TAG.sub("", (re.search(pat, raw, re.I | re.S) or [None, ""])[1] or "")).strip()
    title = pick(r"<title[^>]*>(.*?)</title>")
    desc = (re.search(r'<meta[^>]+(?:name|property)=["\'](?:description|og:description)["\'][^>]+content=["\']([^"\']*)', raw, re.I) or [None, ""])[1]
    heads = []
    for m in re.finditer(r"(?is)<h[1-3][^>]*>(.*?)</h[1-3]>", body):
        t = re.sub(r"\s+", " ", H.unescape(TAG.sub(" ", m.group(1)))).strip()
        if 2 <= len(t) <= 80 and t not in heads:
            heads.append(t)
    text = re.sub(r"\s+", " ", H.unescape(TAG.sub(" ", body))).strip()
    return {"url": url, "ok": True, "title": title[:120], "desc": H.unescape(desc)[:200], "heads": heads[:25],
            "links": len(re.findall(r"<a\s", raw, re.I)), "ig": sorted({h.lower() for h in IG.findall(raw) if h.lower() not in ("p", "reel", "explore")})[:5],
            "hash": hashlib.sha256(text[:20000].encode()).hexdigest()[:16], "chars": len(text)}


def news(q):
    cid, sec = os.environ.get("NAVER_CLIENT_ID"), os.environ.get("NAVER_CLIENT_SECRET")
    since = (date.today() - timedelta(days=90)).isoformat()
    from email.utils import parsedate_to_datetime
    out = []
    if cid and sec:
        try:
            u = "https://openapi.naver.com/v1/search/news.json?" + urllib.parse.urlencode({"query": f'"{q}"', "display": 20, "sort": "date"})
            for it in json.loads(get(u, {"X-Naver-Client-Id": cid, "X-Naver-Client-Secret": sec})).get("items", []):
                d = parsedate_to_datetime(it["pubDate"]).date().isoformat()
                if d >= since:
                    out.append({"t": H.unescape(TAG.sub("", it.get("title", ""))), "d": d, "u": it.get("originallink") or it.get("link")})
            return out
        except Exception:  # noqa: BLE001
            pass
    try:
        import xml.etree.ElementTree as ET
        u = "https://news.google.com/rss/search?" + urllib.parse.urlencode({"q": f'"{q}" when:90d', "hl": "ko", "gl": "KR", "ceid": "KR:ko"})
        for it in ET.fromstring(get(u)).iter("item"):
            d = parsedate_to_datetime(it.findtext("pubDate")).date().isoformat()
            t, src = it.findtext("title") or "", it.findtext("source") or ""
            if src and t.endswith(" - " + src):
                t = t[: -len(src) - 3]
            out.append({"t": t, "d": d, "u": it.findtext("link"), "src": src})
    except Exception:  # noqa: BLE001
        pass
    return out[:15]


def ig_metrics(handle):
    tok, uid = os.environ.get("META_IG_TOKEN", ""), os.environ.get("META_IG_USER_ID", "")
    if not (tok and uid):
        return None
    f = f"business_discovery.username({handle}){{followers_count,media_count,media.limit(10){{timestamp,like_count,comments_count}}}}"
    try:
        d = json.loads(get(f"https://graph.facebook.com/v21.0/{uid}?" + urllib.parse.urlencode({"fields": f, "access_token": tok})))
        b = d.get("business_discovery") or {}
        media = (b.get("media") or {}).get("data") or []
        wk = (datetime.now(timezone.utc) - timedelta(days=7)).isoformat()
        return {"followers": b.get("followers_count"), "posts": b.get("media_count"),
                "posts_7d": sum(1 for m in media if (m.get("timestamp") or "") >= wk[:19]),
                "eng10": sum((m.get("like_count") or 0) + (m.get("comments_count") or 0) for m in media)}
    except Exception:  # noqa: BLE001
        return {"err": "조회 불가(개인 계정이거나 권한 없음)"}


def main():
    print("STRATEGY_KEY:", "설정됨" if _key() else "미설정", "· NAVER:", "설정됨" if os.environ.get("NAVER_CLIENT_ID") else "미설정",
          "· META_IG:", "설정됨" if os.environ.get("META_IG_TOKEN") else "미설정")
    L = _dec(LIST) if _key() else None
    if not L:
        print("대상 목록을 열 수 없어 건너뜀")
        return
    prev = (_dec(OUT) or {}) if OUT.exists() else {}
    pt = prev.get("targets") or {}
    today = datetime.now(KST).date().isoformat()
    res, n_site, n_chg, n_news = {}, 0, 0, 0
    for t in L.get("targets") or []:
        old = {s["url"]: s for s in (pt.get(t["id"]) or {}).get("sites") or []}
        sites = []
        for u in t.get("sites") or []:
            s = site(u)
            n_site += 1
            o = old.get(u) or {}
            if s.get("ok"):
                new_heads = [x for x in s["heads"] if x not in (o.get("heads") or [])] if o.get("ok") else []
                s["changed_at"] = today if (o.get("hash") and o.get("hash") != s["hash"]) else o.get("changed_at") or ("" if o else today)
                s["new_heads"] = new_heads[:8] if o.get("ok") else []
                s["first_seen"] = o.get("first_seen") or today
                if o.get("hash") and o.get("hash") != s["hash"]:
                    n_chg += 1
            sites.append(s)
        nw = []
        seen = set()
        for q in t.get("news") or []:
            for it in news(q):
                k = it["t"][:40]
                if k not in seen:
                    seen.add(k)
                    nw.append(it)
        nw.sort(key=lambda x: x["d"], reverse=True)
        n_news += len(nw)
        handles = sorted(set((t.get("ig") or []) + [h for s in sites for h in s.get("ig") or []]))[:6]
        ig = {h: ig_metrics(h) for h in handles}
        hist = ((pt.get(t["id"]) or {}).get("hist") or [])[-11:]
        hist.append({"d": today, "chg": sum(1 for s in sites if s.get("changed_at") == today), "news": sum(1 for x in nw if x["d"] >= (date.today() - timedelta(days=7)).isoformat()),
                     "ig": {h: (m or {}).get("posts") for h, m in ig.items()}})
        res[t["id"]] = {"label": t.get("label"), "kind": t.get("kind"), "sites": sites, "news": nw[:12], "ig": ig, "hist": hist}
    import strategy_crypto
    OUT.write_text(json.dumps(strategy_crypto.encrypt({"as_of": today, "targets": res}), ensure_ascii=False), encoding="utf-8")
    print(f"크리에이터 생태계: 대상 {len(res)}곳 · 사이트 {n_site}개(변화 {n_chg}) · 뉴스 {n_news}건")


if __name__ == "__main__":
    sys.exit(main())
