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
SM_MAX = int(os.environ.get("UI_GUARD_SM_MAX", "20"))
TINY_MAX = int(os.environ.get("UI_GUARD_TINY_MAX", "10"))
NODE_MAX = 65000   # 화면 요소 수 상한(긴 표를 다시 통째로 그리면 걸린다)
GZ_MAX = int(os.environ.get("UI_GUARD_GZ_MAX", str(3_300_000)))


def gate_check(root, pw="ci-test-pw"):
    """잠금 화면 왕복 점검: 틀린 비밀번호 거부 → 맞는 비밀번호로 열림 → 오피스에서 보조 파일(.bin) 해독·3D 표시 → 모바일은 보조 파일 안 받음."""
    import functools
    import http.server
    import threading
    h = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(root))
    h.log_message = lambda *a, **k: None
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), h)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{srv.server_address[1]}/index.html"
    fails = []
    with sync_playwright() as pw_:
        br = pw_.chromium.launch(executable_path=os.environ.get("UI_GUARD_CHROME") or None,
                                 args=["--use-gl=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
        for mode, w, want_asset in (("group", 1280, True), ("phone", 390, False)):
            ctx = br.new_context(viewport={"width": w, "height": 800})
            pg = ctx.new_page()
            errs, assets = [], []
            pg.on("pageerror", lambda e: errs.append(str(e)[:100]))
            pg.on("response", lambda r: assets.append(r.status) if "/assets/" in r.url else None)
            pg.add_init_script(f"try{{if(!localStorage.getItem('viewMode.v1'))localStorage.setItem('viewMode.v1','{mode}')}}catch(e){{}}")
            pg.goto(url, wait_until="load")
            pg.fill("#pw", "wrong-pw"); pg.click("#go"); pg.wait_for_timeout(1500)
            if "맞지 않" not in (pg.text_content("#err") or ""):
                fails.append(f"{mode}: 틀린 비밀번호가 거부되지 않음")
            pg.fill("#pw", pw); pg.click("#go"); pg.wait_for_timeout(5000)
            if want_asset:  # 첫 화면은 '0. 전체흐름' — 앱 홈을 눌러 오피스를 그려야 보조 파일을 받는다
                pg.evaluate("document.querySelector('[data-home]')?.click()"); pg.wait_for_timeout(5000)
            opened = pg.evaluate("!document.getElementById('gate') && document.title.length > 0")
            canv = pg.evaluate("document.querySelectorAll('canvas').length")
            print(f"  잠금 {mode:6s} 열림 {opened}, 보조 파일 응답 {assets}, 캔버스 {canv}, 오류 {len(errs)}건")
            if not opened:
                fails.append(f"{mode}: 맞는 비밀번호로 안 열림")
            if want_asset and (assets != [200] or canv < 1):
                fails.append(f"{mode}: 오피스 보조 파일/3D 실패")
            if not want_asset and assets:
                fails.append(f"{mode}: 불필요하게 보조 파일을 받음")
            if errs:
                fails.append(f"{mode}: 오류 {len(errs)}건")
            ctx.close()
        br.close()
    srv.shutdown()
    return fails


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
            if mode == "basic":  # UX 바닥선: 작은 터치 대상·12px 미만 글자·건너뛰기·제목 계층
                m = pg.evaluate("""() => { const vis = e => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0; };
                  const sm = [...document.querySelectorAll('button,[role=button],input:not([type=hidden]),select')].filter(vis).filter(e => { const r = e.getBoundingClientRect(); return r.height < 32 || r.width < 32; }).length;
                  let tiny = 0; document.querySelectorAll('body *').forEach(e => { if (!vis(e) || e.namespaceURI !== 'http://www.w3.org/1999/xhtml') return; if (![...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())) return; if (parseFloat(getComputedStyle(e).fontSize) < 12) tiny++; });
                  return {sm, tiny, skip: !!document.querySelector('.ux-skip'), h2: document.querySelectorAll('h2').length}; }""")
                print(f"         UX: 작은 터치 대상 {m['sm']}(상한 {SM_MAX}), 12px 미만 글자 {m['tiny']}(상한 {TINY_MAX}), 건너뛰기 {m['skip']}, h2 {m['h2']}")
                if m["sm"] > SM_MAX: fails.append(f"작은 터치 대상 {m['sm']} > {SM_MAX}")
                if m["tiny"] > TINY_MAX: fails.append(f"12px 미만 글자 {m['tiny']} > {TINY_MAX}")
                if not m["skip"] or m["h2"] < 1: fails.append("건너뛰기 링크·h2 없음")
                n = pg.evaluate("document.getElementsByTagName('*').length")
                pg.evaluate("document.querySelector('.tabbtn[data-tab=\"market\"]').click()"); pg.wait_for_timeout(400)
                pg.evaluate("document.querySelector('.tabbtn[data-tab=\"g2b\"]').click()"); pg.wait_for_timeout(400)
                pg.evaluate("history.back()"); pg.wait_for_timeout(600)
                back = pg.evaluate("(document.querySelector('.tabpanel.active') || {}).id")
                print(f"         화면 요소 {n}개(상한 {NODE_MAX}), 뒤로가기 → {back}")
                if n > NODE_MAX: fails.append(f"화면 요소 {n} > {NODE_MAX}")
                if back != "panel-market": fails.append("뒤로가기가 직전 화면으로 가지 않음")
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
    if len(sys.argv) > 2 and sys.argv[1] == "--gate":
        f = gate_check(sys.argv[2])
        print("실패: " + "; ".join(f) if f else "잠금 왕복 통과")
        sys.exit(1 if f else 0)
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "_guard/index.html"))
