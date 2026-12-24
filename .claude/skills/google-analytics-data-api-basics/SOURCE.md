# 출처·범위
- 출처: github.com/google/skills `skills/analytics/google-analytics-data-api-basics` (Apache-2.0, 2026-12-24 검토·설치). 라이선스 전문은 저장소 루트 LICENSE.
- 범위: 문서(SKILL.md·언어별 설치 참고)만. 스크립트·훅·외부 연결 없음. 사용량 태그 지침 없음(확인함).
- 이 저장소 적용 규칙(원문과 다른 점):
  - 인증은 대화형 `gcloud auth application-default login` 대신 **서비스 계정 키를 GitHub Secrets 에만** 두고 Actions 에서 쓴다(채팅·코드·로그에 키 금지).
  - GA4 속성 ID·방문 숫자는 내부 자료 — 관리 화면(🔒) 또는 암호화 저장, 외부 AI 로 보내지 않는다.
  - 표준 할당량(무료) 안에서만, 실행당 호출 상한을 코드에 둔다. 유료(GA4 360·BigQuery 내보내기 과금) 전환은 실행 전 비용 승인.
  - 수동 호출. 새 화면은 노출 위치(CP/관리) 확인 뒤.
