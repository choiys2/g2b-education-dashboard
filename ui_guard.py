#!/usr/bin/env python3
"""화면 회귀 점검(푸시마다) - 빈 자료로 만든 화면을 보기 7종으로 열어 오류·용량·문서 선언을 본다. 읽기만 한다.

  python ui_guard.py _guard/index.html

- 보기 7종(오피스·텃밭·모바일·책·카드·기본·세로)마다: 스크립트 오류 개수, 문서 선언·lang, 가로 넘침.
- 파일 용량(gzip) 상한: 3.3MB 넘으면 실패(지금 약 2.9MB). 값은 UI_GUARD_GZ_MAX 로 조정.
- 외부 서버에는 접속하지 않는다(바깥 요청은 모두 막음). 로그에는 보기 이름과 개수만 남긴다.
"""
import gzip
import json
import os
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

MODES = [("group", 1280), ("farm", 1280), ("phone", 390), ("shelf", 1280), ("card", 1280), ("basic", 1280), ("side", 1280)]
GZ_MAX = int(os.environ.get("UI_GUARD_GZ_MAX", str(3_300_000)))


def main(path):
    p = Path(path).resolve()
    raw = p.read_bytes()
    gz = len(gzip.compress(raw, 6))
    fails = []
    print(f"용량: {len(raw)/1e6:.1f}MB (gzip {gz/1e6:.2f}MB, 상한 {GZ_MAX/1e6:.2f}MB)")
    if gz > GZ_MAX:
        fails.append("gzip 용량 상한 초과")
    head = raw[:200].decode("utf-8", "ignore").lower()
    if not head.lstrip().startswith("<!doctype html"):
        fails.append("DOCTYPE 없음")
    if 'lang="ko"' not in head:
        fails.append("html lang 없음")
    with sync_playwright() as pw:
        br = pw.chromium.launch(executable_path=os.environ.get("UI_GUARD_CHROME") or None, args=["--use-gl=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
        for mode, w in MODES:
            pg = br.new_page(viewport={"width": w, "height": 800})
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)[:120]))
            pg.route("**/*", lambda r: r.continue_() if r.request.url.startswith(("file:", "data:", "blob:")) else r.abort())
            pg.add_init_script(f"try{{localStorage.setItem('viewMode.v1','{mode}')}}catch(e){{}}")
            pg.goto(p.as_uri(), wait_until="load")
            pg.wait_for_timeout(2500)
            over = pg.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
            print(f"  {mode:6s} 오류 {len(errs)}건, 가로 넘침 {max(0, over)}px")
            for e in errs[:3]:
                print("     -", e)
            if errs:
                fails.append(f"{mode} 스크립트 오류 {len(errs)}건")
            if over > 4:
                fails.append(f"{mode} 가로 넘침 {over}px")
            pg.close()
        br.close()
    if fails:
        print("실패:", "; ".join(fails))
        return 1
    print("통과")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "_guard/index.html"))
