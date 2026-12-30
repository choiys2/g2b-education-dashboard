# 결과보고 웹앱 회귀 시험

빌드한 `결과보고_자동화.html`(양식 내장본)을 헤드리스 크롬으로 열어 실제로 조작해 본다. 가상 원본만 쓰며 개인정보는 없다.

```bash
cd result_report/web/tests && npm install
CHROME=/path/to/chrome node checks.js ../../dist/결과보고_자동화.html   # 실패 시 종료 코드 1
```

`node e2e.js <html>` 은 가상 원본 2기수를 올려 ZIP을 받은 뒤 청구서·명단·공문·결과보고서를 독립 계산과 대조한다(LibreOffice 설치 시 청구서 수식 재계산까지).

`node robust.js <html>`(지저분한 원본: 날짜·학점 표기, 제목·합계 줄, 생년월일, 지원 외 학점, 여러 기수 종료일), `node features.js <html>`(현황판·교육청 설정·명단 형식/옵션·9,000건·글자 대비·휴대폰)도 같은 방식으로 돌린다.

`node security.js <html>`(스크립트·수식 주입, 시간대 날짜), `node letterparse.js <html>`(공문 붙여넣기 형식 변형)도 있다.

`node shelf.js <html>`(서가: 자동 저장, 수강자 정보 미저장, 제출 완료 이동, 이어 쓰기, 삭제)도 있다.

`node shelf2.js <html>`(서가 심화: 팀 공유·깨진 저장값·악성 문자열·화면)도 있다.

시험 항목: ZIP 파일명 특수문자 · 만족도 예시값이 서류에 안 섞임 · 이전 건 입력값 잔존 경고/초기화 ·
같은 내용 파일 중복 업로드 제외 · 이수 0명/공문 초과 칸 안내 · 안내 문구 접근성(role=status, 입력칸 라벨).

인터넷이 막힌 PC용 단일 파일은 `make_offline.py` 로 만든다(JSZip·SheetJS 내장).
