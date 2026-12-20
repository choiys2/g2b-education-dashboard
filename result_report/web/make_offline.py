"""완성본 HTML(양식 내장)을 인터넷 없이 열리는 한 파일로 만든다.

공유받은 계정(다른 조직)은 Claude 화면에서 파일 저장이 막히므로, 이 파일을 PC 크롬·엣지로 직접 열어 쓴다.
JSZip·SheetJS 를 CDN 대신 파일 안에 내장해, 회사 보안망에서 CDN 이 막혀도 동작한다.

  python make_offline.py 결과보고_자동화.html 오프라인.html \
      --jszip node_modules/jszip/dist/jszip.min.js --xlsx node_modules/xlsx/dist/xlsx.full.min.js
"""
import argparse
import re

ap = argparse.ArgumentParser()
ap.add_argument("src")
ap.add_argument("out")
ap.add_argument("--jszip", required=True)
ap.add_argument("--xlsx", required=True)
a = ap.parse_args()

html = open(a.src, encoding="utf-8").read()


def inline(path):
    js = open(path, encoding="utf-8").read()
    return "<script>" + js.replace("</script", "<\\/script") + "</script>"


for key, path in (("jszip", a.jszip), ("xlsx", a.xlsx)):
    pat = re.compile(r'<script src="https://cdnjs\.cloudflare\.com/ajax/libs/%s/[^"]+"></script>' % key)
    html, n = pat.subn(lambda m: inline(path), html, count=1)
    if n != 1:
        raise SystemExit(f"{key} 스크립트 태그를 찾지 못했습니다")
open(a.out, "w", encoding="utf-8").write(html)
print(f"{a.out}  {len(html) / 1e6:.1f}MB (외부 스크립트 {len(re.findall(r'<script src=', html))}개)")
