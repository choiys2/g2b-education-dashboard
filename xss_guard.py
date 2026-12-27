#!/usr/bin/env python3
"""모의 공격 시험: 자료에 악성 코드를 심은 '복사본'으로 화면을 만들어, 실행되거나 링크로 걸리는지 확인한다.

원본 파일은 건드리지 않는다(임시 폴더에 복사). 바깥 접속은 모두 막는다. 비밀값을 쓰지 않는다(시험용 임시 비밀번호).
실패 조건: 심은 코드 실행 · javascript: 링크 · 관리 화면을 못 엶 · 심은 글이 화면에 하나도 안 닿음(시험이 헛돈 것).
PRIVATE_DATA_DIR 가 있으면 그 자료도 복사본에 심어 본다(로컬 점검용). CI 는 공개 자료만 본다.
"""
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

PW = "attack-test-only"
ROOT = Path(__file__).resolve().parent
FREE = set("title name t org course headline sub lede desc text summary label addr n kicker q a note memo msg m reason "
           "action body keyword kw theme winner channel author press source prog subject role why what how 제목 공고명 "
           "발주기관 기관명 과정명 업체명 내용".split())
HANGUL = re.compile("[가-힣]")
JSURL = "javascript:(window.__xss=window.__xss||[]).push('JSURL %s %s')"
planted = 0


def pay(tag):
    return f'\'"><img src=x onerror="(window.__xss=window.__xss||[]).push(\'{tag}\')">'


def poison(o, f, k=None):
    global planted
    if isinstance(o, dict):
        return {kk: poison(v, f, kk) for kk, v in o.items()}
    if isinstance(o, list):
        return [poison(v, f, k) for v in o]
    if isinstance(o, str):
        key = str(k).lower()
        if o.startswith("http") and re.search("url|link|href|src", key):
            planted += 1
            return JSURL % (f, key.replace("'", ""))
        if HANGUL.search(o) and (key in FREE or len(o) > 14):
            planted += 1
            return o + pay(f"{f} [{re.sub(r'[^0-9A-Za-z가-힣]', '', key)}]")
    return o


def poison_tree(base, prefix=""):
    for p in base.rglob("*.json*"):
        rel = p.relative_to(base)
        if p.suffix not in (".json", ".jsonl") or "office3d" in rel.parts or ".enc." in p.name:
            continue
        tag = prefix + str(rel).replace("'", "")
        try:
            s = p.read_text(encoding="utf-8")
            if p.suffix == ".jsonl":
                out = "".join(json.dumps(poison(json.loads(x), tag), ensure_ascii=False) + "\n" for x in s.splitlines() if x.strip())
            else:
                out = json.dumps(poison(json.loads(s), tag), ensure_ascii=False)
            p.write_text(out, encoding="utf-8")
        except (ValueError, OSError):
            continue


def fake_live(work):
    """실시간 입찰 자료(가상) — 수집 글이 가장 먼저 닿는 곳."""
    today = datetime.date.today()

    def row(i, src):
        def t(k):
            return f"교원 AI 연수 {k}{i}" + pay(f"live/{src} [{k}]")
        return {"공고명": t("공고명"), "발주기관": t("발주기관"), "지역": "서울", "예산": 120000000 + i,
                "마감일": str(today + datetime.timedelta(days=2 + i)), "공고일": str(today), "개찰일": str(today),
                "url": JSURL % ("live", "url"), "_출처": src, "_key": f"K{src}{i}", "_bid_key": f"K{src}{i}",
                "낙찰업체": t("낙찰업체"), "낙찰금액": 1000000, "업체명": t("업체명"), "계약방법": t("계약방법"),
                "발주예정월": "202701", "등록일": str(today), "자격": {"요약": t("자격")}, "분류": t("분류"), "키워드": [t("키워드")]}

    live = work / "live"
    live.mkdir(exist_ok=True)
    empty = {k: [] for k in ("region", "detail", "biz", "competitor", "monthly", "agency", "type", "kw")}
    for name, obj in (("neis_full_export.json", {"school_counts": []}),
                      ("full_live.json", {"analytics": {k: [row(i, k) for i in range(3)] for k in ("입찰공고", "낙찰정보", "사전규격", "발주계획")}}),
                      ("g2b_full_export.json", empty), ("own_pipeline_export.json", {"records": []})):
        (live / name).write_text(json.dumps(obj, ensure_ascii=False), encoding="utf-8")


def build(tmp):
    work, priv = tmp / "repo", tmp / "private"
    files = subprocess.run(["git", "-C", str(ROOT), "ls-files", "-z", "-co", "--exclude-standard"],
                           capture_output=True, check=True).stdout.decode().split("\0")
    for f in files:
        src = ROOT / f
        if not f or f.startswith((".claude/", "live/", "pd/", "_")) or not src.is_file():
            continue
        (work / f).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, work / f)
    src_priv = os.environ.get("PRIVATE_DATA_DIR", "")
    if src_priv and Path(src_priv).is_dir():
        shutil.copytree(src_priv, priv, ignore=shutil.ignore_patterns(".git"))
    else:
        priv.mkdir()
    poison_tree(work)
    poison_tree(priv, "P/")
    fake_live(work)
    (work / "out").mkdir(exist_ok=True)
    env = dict(os.environ, ADMIN_PASSWORD=PW, PRIVATE_DATA_DIR=str(priv))
    r = subprocess.run([sys.executable, "combine_dashboard.py", "dashboard_template.html", "out/index.html"],
                       cwd=work, env=env, capture_output=True, text=True, timeout=600)
    if r.returncode or not (work / "out/index.html").exists():
        sys.exit("모의 공격 시험: 화면 만들기 실패\n" + r.stderr[-1500:])
    return work / "out/index.html"


def browse(page_path):
    from playwright.sync_api import sync_playwright
    hits, links, errors, seen, admin = set(), set(), set(), 0, False

    def grab(pg, where):
        nonlocal seen
        r = pg.evaluate("""()=>{const x=window.__xss||[];window.__xss=[];
          const h=[...document.querySelectorAll('a[href^="javascript:(window.__xss"]')].map(a=>a.getAttribute('href').split("push('")[1].split("'")[0]);
          return {x,h,seen:(document.body.textContent.match(/<img src=x onerror=/g)||[]).length}}""")
        hits.update((where, k) for k in r["x"])
        links.update((where, k) for k in r["h"])
        seen = max(seen, r["seen"])

    with sync_playwright() as p:
        exe = os.environ.get("UI_GUARD_CHROME")
        br = p.chromium.launch(**({"executable_path": exe} if exe else {}))
        pg = br.new_page(viewport={"width": 1280, "height": 900})
        pg.set_default_timeout(60000)
        pg.route("**/*", lambda r: r.continue_() if r.request.url.startswith(("file:", "data:", "blob:")) else r.abort())
        pg.on("pageerror", lambda e: errors.add(str(e)[:90]))
        pg.goto(page_path.as_uri(), timeout=200000)
        pg.wait_for_timeout(4000)
        grab(pg, "첫화면")
        for t in pg.eval_on_selector_all(".tabbtn[data-tab]", "b=>b.map(x=>x.dataset.tab)"):
            if t == "admin":
                continue
            pg.evaluate("t=>document.querySelector(`.tabbtn[data-tab=\"${t}\"]`).click()", t)
            pg.wait_for_timeout(600)
            grab(pg, "탭:" + t)
        pg.evaluate("()=>document.querySelector('.tabbtn[data-tab=\"admin\"]').click()")
        pg.evaluate("v=>{document.getElementById('adminPw').value=v;document.getElementById('adminForm').requestSubmit()}", PW)
        try:
            pg.wait_for_selector("#adminBody .adm-pane", timeout=90000, state="attached")
            admin = True
            for k in pg.eval_on_selector_all("#adminBody .adm-pane[data-pane]", "p=>[...new Set(p.map(x=>x.dataset.pane))]"):
                pg.evaluate("k=>window.admPane(k)", k)
                pg.wait_for_timeout(250)
                grab(pg, "관리:" + k)
        except Exception as e:  # noqa: BLE001
            print("관리 화면 열기 실패:", str(e)[:100])
        for v in dict.fromkeys(pg.eval_on_selector_all(".vseg button[data-v], #viewNav [data-g]", "b=>b.map(x=>x.dataset.v||x.dataset.g)")):
            pg.evaluate("v=>document.querySelector(`.vseg button[data-v=\"${v}\"], #viewNav [data-g=\"${v}\"]`)?.click()", v)
            pg.wait_for_timeout(2500)
            grab(pg, "보기:" + v)
        br.close()
    return hits, links, errors, seen, admin


def main():
    with tempfile.TemporaryDirectory() as d:
        hits, links, errors, seen, admin = browse(build(Path(d)))
    print(f"모의 공격 시험: 심은 곳 {planted} · 화면에 글로 보인 곳 {seen} · 실행 {len(hits)} · 실행 코드 링크 {len(links)} · 관리 {'열림' if admin else '못 엶'}")
    for where, k in sorted(hits)[:20]:
        print(f"::error::심은 코드가 실행됨: {where} ← {k}")
    for where, k in sorted(links)[:20]:
        print(f"::error::실행 코드 링크가 남음: {where} ← {k}")
    for e in sorted(errors)[:5]:
        print(f"::warning::스크립트 오류: {e}")
    return 1 if hits or links or not admin or not seen else 0


if __name__ == "__main__":
    sys.exit(main())
