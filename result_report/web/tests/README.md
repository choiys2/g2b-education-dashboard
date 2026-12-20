# 결과보고 웹앱 회귀 시험

빌드한 `결과보고_자동화.html`(양식 내장본)을 헤드리스 크롬으로 열어 실제로 조작해 본다. 가상 원본만 쓰며 개인정보는 없다.

```bash
cd result_report/web/tests && npm install
CHROME=/path/to/chrome node checks.js ../../dist/결과보고_자동화.html   # 실패 시 종료 코드 1
```

시험 항목: ZIP 파일명 특수문자 · 만족도 예시값이 서류에 안 섞임 · 이전 건 입력값 잔존 경고/초기화 ·
같은 내용 파일 중복 업로드 제외 · 이수 0명/공문 초과 칸 안내 · 안내 문구 접근성(role=status, 입력칸 라벨).

인터넷이 막힌 PC용 단일 파일은 `make_offline.py` 로 만든다(JSZip·SheetJS 내장).
