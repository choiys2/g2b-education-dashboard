#!/usr/bin/env python3
"""
대시보드 전체 화면 점검(webapp-testing 스킬 절차) - 읽기만 한다.

  python qa_check.py live/neis_dashboard_full.html [--out 결과.json] [--shots 폴더]

- 일반 탭을 모두 열고, ADMIN_PASSWORD(환경 변수)가 있으면 관리 탭을 열어 모든 관리 칸을 차례로 연다.
- 칸마다: 스크립트 오류, 빈 칸, 화면에 새어 나온 'undefined/NaN/[object Object]', 새 창 링크의 noopener 누락,
  https 아닌 바깥 링크, 대체 문구 없는 이미지, 이름 없는 버튼 수를 센다.
- 로그에는 칸 이름(코드명)과 개수만 남긴다(내용·비밀번호·주소는 남기지 않음). 캡처는 내부 자료이므로 커밋 금지.
- 외부 서버에 접속하지 않는다(로컬 파일만, 바깥 요청은 막음).
"""
import argparse
import json
import os
import re
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

LEAK = re.compile(r"\bundefined\b|\bNaN\b|\[object Object\]|\bnull\b(?=\s*(?:건|원|명|%|곳))")

PROBE = r"""(root) => {
  const R = root || document;
  const vis = el => !!(el.offsetWidth || el.offsetHeight || el.getClientRects().length);
  const txt = (R.innerText || '').trim();
  const a = [...R.querySelectorAll('a[href]')];
  const ext = a.filter(x => /^[a-z]+:/i.test(x.getAttribute('href') || '') && !/^(mailto|tel|javascript|data|blob):/i.test(x.getAttribute('href')));
  return {
    chars: txt.length,
    prep: (txt.match(/데이터 준비 중/g) || []).length,
    leaks: (txt.match(/\bundefined\b|\bNaN\b|\[object Object\]/g) || []).length,
    leak_sample: ((txt.match(/.{0,20}(?:\bundefined\b|\bNaN\b|\[object Object\]).{0,20}/) || [''])[0]).replace(/\s+/g, ' '),
    blank_noopener: a.filter(x => x.target === '_blank' && !/noopener/.test(x.rel || '')).length,
    non_https: ext.filter(x => !/^https:/i.test(x.getAttribute('href'))).length,
    img_no_alt: [...R.querySelectorAll('img')].filter(i => vis(i) && !i.hasAttribute('alt')).length,
    btn_no_name: [...R.querySelectorAll('button')].filter(b => vis(b) && !(b.textContent || '').trim() && !b.getAttribute('aria-label') && !b.getAttribute('title')).length,
    tables: R.querySelectorAll('table').length,
    charts: R.querySelectorAll('svg, canvas').length,
  };
}"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("html")
    ap.add_argument("--out", default="")
    ap.add_argument("--shots", default="")
    ap.add_argument("--wait", type=int, default=700)
    args = ap.parse_args()
    url = Path(args.html).resolve().as_uri()
    pw = os.environ.get("ADMIN_PASSWORD", "").strip()
    shots = Path(args.shots) if args.shots else None
    if shots:
        shots.mkdir(parents=True, exist_ok=True)

    errs, net = [], []  # 현재 구간의 스크립트 오류
    res = {"tabs": {}, "panes": {}, "load_errors": [], "admin": "미점검(비밀번호 없음)"}

    with sync_playwright() as p:
        exe = os.environ.get("QA_CHROMIUM") or ("/opt/pw-browsers/chromium" if Path("/opt/pw-browsers/chromium").exists() else None)
        try:
            br = p.chromium.launch()
        except Exception:  # noqa: BLE001  설치된 Playwright 와 브라우저 판이 다르면 미리 깔린 브라우저로
            br = p.chromium.launch(executable_path=exe)
        pg = br.new_page(viewport={"width": 1440, "height": 900})
        # 로컬 파일 밖으로 나가는 요청은 막는다(점검은 화면 코드만, 외부 전송 없음)
        pg.route(re.compile(r"^https?://"), lambda r: (net.append(1), r.abort()))
        pg.on("pageerror", lambda e: errs.append(str(e).split("\n")[0][:160]))
        pg.on("console", lambda m: m.type == "error" and not re.search(r"net::|Failed to load resource|fetch", m.text) and errs.append(m.text.split("\n")[0][:160]))
        pg.goto(url, wait_until="load", timeout=120000)
        pg.wait_for_timeout(2500)
        res["load_errors"] = list(dict.fromkeys(errs)); errs.clear()

        tabs = pg.eval_on_selector_all(".tabbtn[data-tab]", "b => b.filter(x => !x.hidden).map(x => x.dataset.tab)")
        for t in tabs:
            if t == "admin":
                continue
            pg.evaluate("t => document.querySelector(`.tabbtn[data-tab=\"${t}\"]`).click()", t)  # 첫 화면(홈)이 메뉴를 가려도 탭 단추를 직접 누른다
            pg.wait_for_timeout(args.wait)
            r = pg.evaluate(PROBE, pg.query_selector(f"#panel-{t}"))
            r["errors"] = list(dict.fromkeys(errs)); errs.clear()
            res["tabs"][t] = r
            if shots:
                pg.screenshot(path=str(shots / f"tab_{t}.png"))

        if pw:
            pg.evaluate("() => document.querySelector('.tabbtn[data-tab=\"admin\"]').click()")
            pg.evaluate("v => { document.getElementById('adminPw').value = v; document.getElementById('adminForm').requestSubmit(); }", pw)
            try:
                pg.wait_for_selector("#adminBody .adm-pane", timeout=60000, state="attached")
                res["admin"] = "열림"
            except Exception:  # noqa: BLE001
                res["admin"] = "열리지 않음"
            res["admin_open_errors"] = list(dict.fromkeys(errs)); errs.clear()
            if res["admin"] == "열림":
                panes = pg.eval_on_selector_all("#adminBody .adm-pane[data-pane]", "p => p.map(x => x.dataset.pane)")
                for k in dict.fromkeys(panes):
                    pg.evaluate("k => window.admPane(k)", k)
                    pg.wait_for_timeout(args.wait)
                    r = pg.evaluate(PROBE, pg.query_selector(f'#adminBody .adm-pane[data-pane="{k}"]'))
                    r["errors"] = list(dict.fromkeys(errs)); errs.clear()
                    res["panes"][k] = r
                    if shots:  # 그 칸 위치로 내려가서 찍는다
                        pg.evaluate("k => document.querySelector(`#adminBody .adm-pane[data-pane=\"${k}\"]`).scrollIntoView()", k)
                        pg.screenshot(path=str(shots / f"adm_{k}.png"))
        br.close()

    # 요약
    def bad(r):
        out = []
        if r["errors"]:
            out.append(f"오류 {len(r['errors'])}")
        if r["chars"] < 60:
            out.append("빈 칸")
        if r["leaks"]:
            out.append(f"값 누락 표기 {r['leaks']}")
        if r["blank_noopener"]:
            out.append(f"noopener 누락 {r['blank_noopener']}")
        if r["non_https"]:
            out.append(f"비https 링크 {r['non_https']}")
        if r["btn_no_name"]:
            out.append(f"이름 없는 버튼 {r['btn_no_name']}")
        if r["img_no_alt"]:
            out.append(f"alt 없는 이미지 {r['img_no_alt']}")
        return out

    issues = {("탭:" + k): bad(v) for k, v in res["tabs"].items()}
    issues.update({("관리:" + k): bad(v) for k, v in res["panes"].items()})
    issues = {k: v for k, v in issues.items() if v}
    res["summary"] = {"tabs": len(res["tabs"]), "panes": len(res["panes"]), "admin": res["admin"],
                      "load_errors": len(res["load_errors"]), "issue_count": len(issues), "blocked_external": len(net)}
    res["issues"] = issues
    print(f"화면 점검: 일반 탭 {len(res['tabs'])}개 · 관리 칸 {len(res['panes'])}개({res['admin']}) · 첫 화면 오류 {len(res['load_errors'])}건 · 문제 칸 {len(issues)}곳")
    for k, v in issues.items():
        print(f"  - {k}: {', '.join(v)}")
    if args.out:
        Path(args.out).write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
