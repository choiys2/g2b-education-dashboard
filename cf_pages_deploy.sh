#!/usr/bin/env bash
# Cloudflare Pages 배포(로그인 관문 Cloudflare Access 뒤에 둘 사본).
# 시크릿 CLOUDFLARE_API_TOKEN · CLOUDFLARE_ACCOUNT_ID 가 없으면 아무것도 하지 않는다(기존 GitHub Pages 배포는 그대로).
# 프로젝트 이름은 저장소 변수 CF_PAGES_PROJECT(없으면 기본값). 토큰 값은 출력하지 않는다.
set -u -o pipefail
DIR="${1:-_site}"
if [ -z "${CLOUDFLARE_API_TOKEN:-}" ] || [ -z "${CLOUDFLARE_ACCOUNT_ID:-}" ]; then
  echo "Cloudflare 시크릿 없음 - Cloudflare Pages 배포 건너뜀"
  exit 0
fi
PROJECT="${CF_PAGES_PROJECT:-vs-insight}"
# 권한 자가 진단(값은 출력 안 함): 키 유효성 · Pages 읽기 가능 여부를 HTTP 코드로만 남긴다
API="https://api.cloudflare.com/client/v4"
V=$(curl -s -o /dev/null -w "%{http_code}" -H "Authorization: Bearer $CLOUDFLARE_API_TOKEN" "$API/user/tokens/verify" || echo 000)
PR=$(curl -s -o /dev/null -w "%{http_code}" -H "Authorization: Bearer $CLOUDFLARE_API_TOKEN" "$API/accounts/$CLOUDFLARE_ACCOUNT_ID/pages/projects" || echo 000)
AI=$(curl -s -o /dev/null -w "%{http_code}" -H "Authorization: Bearer $CLOUDFLARE_API_TOKEN" "$API/accounts/$CLOUDFLARE_ACCOUNT_ID/ai/models/search?per_page=1" || echo 000)
echo "키 점검: 키 유효 $V · Pages 조회 $PR · Workers AI $AI (200=가능, 403=권한 없음)"
# 기능별 읽기 권한 지도(GET 만, 응답 본문은 버리고 HTTP 코드만 출력 — 무엇을 쓸 수 있는지 확인용)
CAP=""
for pair in "KV:storage/kv/namespaces?per_page=1" "R2:r2/buckets" "Workers:workers/scripts" \
  "DurableObj:workers/durable_objects/namespaces" "Queues:queues" "Vectorize:vectorize/v2/indexes" \
  "Hyperdrive:hyperdrive/configs" "Workflows:workflows" "AIGateway:ai-gateway/gateways" \
  "Turnstile:challenges/widgets" "Access:access/apps" "Images:images/v1/stats" \
  "WebAnalytics:rum/site_info/list" "Notifications:alerting/v3/policies" "SecretsStore:secrets_store/stores" \
  "Pipelines:pipelines" "BrowserRun:browser-rendering/json"; do
  n=${pair%%:*}; p=${pair#*:}
  c=$(curl -s -o /dev/null -m 15 -w "%{http_code}" -H "Authorization: Bearer $CLOUDFLARE_API_TOKEN" "$API/accounts/$CLOUDFLARE_ACCOUNT_ID/$p" || echo 000)
  CAP="$CAP $n=$c"
done
echo "기능 권한 지도:$CAP (200=가능 · 401/403=권한 없음 · 404/405=경로만 다름)"
# 프로젝트가 없으면 만든다(이미 있으면 오류 무시)
npx --yes wrangler@3 pages project create "$PROJECT" --production-branch=main >/dev/null 2>&1 || true
# Cloudflare 주소의 첫 화면을 메인 대시보드(/full/)로: 첫 화면(/)만 /full/ 로 넘기고,
# 원래 첫 화면이던 나라장터 요약은 /summary/ 에서 연다
if [ -f "$DIR/index.html" ]; then mkdir -p "$DIR/summary" && cp "$DIR/index.html" "$DIR/summary/index.html"; fi
printf '/ /full/ 302\n' > "$DIR/_redirects"
# 관리 탭 '📝 기록장' 저장소(D1, 무료 한도 안: 하루 읽기 500만·쓰기 10만 행, 넘으면 과금 없이 그날만 멈춤).
# 키에 D1 편집 권한이 있을 때만: DB 를 찾거나 만들고 → 표를 만들고(있으면 그대로) → Pages 에 DB 바인딩을 붙인다.
# 권한이 없으면 건너뛰고(기록장은 '저장소 준비 중' 표시), 나머지 배포는 그대로 진행한다. 키·ID 값은 출력하지 않는다.
D1NAME="${D1_NOTES_DB:-vs-insight-notes}"
D1C=$(curl -s -o /tmp/d1_list.json -w "%{http_code}" -H "Authorization: Bearer $CLOUDFLARE_API_TOKEN" "$API/accounts/$CLOUDFLARE_ACCOUNT_ID/d1/database?name=$D1NAME" || echo 000)
if [ "$D1C" = "200" ]; then
  export D1ID; D1ID=$(python3 -c "import json,sys;d=json.load(open('/tmp/d1_list.json'));r=[x['uuid'] for x in d.get('result') or [] if x.get('name')==sys.argv[1]];print(r[0] if r else '')" "$D1NAME" 2>/dev/null)
  if [ -z "$D1ID" ]; then
    curl -s -o /tmp/d1_new.json -H "Authorization: Bearer $CLOUDFLARE_API_TOKEN" -H "Content-Type: application/json" \
      -X POST "$API/accounts/$CLOUDFLARE_ACCOUNT_ID/d1/database" --data "{\"name\":\"$D1NAME\"}" >/dev/null 2>&1 || true
    D1ID=$(python3 -c "import json;print((json.load(open('/tmp/d1_new.json')).get('result') or {}).get('uuid',''))" 2>/dev/null)
  fi
  if [ -n "$D1ID" ]; then
    SQL='CREATE TABLE IF NOT EXISTS notes (id TEXT PRIMARY KEY, kind TEXT NOT NULL, ts INTEGER NOT NULL, upd INTEGER NOT NULL, del INTEGER NOT NULL DEFAULT 0, iv TEXT NOT NULL, ct TEXT NOT NULL); CREATE INDEX IF NOT EXISTS notes_kind ON notes (kind, del, upd); CREATE TABLE IF NOT EXISTS visits (id TEXT PRIMARY KEY, day TEXT NOT NULL, first INTEGER NOT NULL, last INTEGER NOT NULL, n INTEGER NOT NULL, iv TEXT NOT NULL, ct TEXT NOT NULL); CREATE INDEX IF NOT EXISTS visits_day ON visits (day); CREATE INDEX IF NOT EXISTS notes_upd ON notes (upd);'
    QC=$(python3 -c "import json,sys;print(json.dumps({'sql':sys.argv[1]}))" "$SQL" | curl -s -o /dev/null -w "%{http_code}" -H "Authorization: Bearer $CLOUDFLARE_API_TOKEN" -H "Content-Type: application/json" \
      -X POST "$API/accounts/$CLOUDFLARE_ACCOUNT_ID/d1/database/$D1ID/query" --data @- || echo 000)
    BC=$(python3 -c "import json,sys;print(json.dumps({'deployment_configs':{'production':{'d1_databases':{'DB':{'id':sys.argv[1]}}}}}))" "$D1ID" | curl -s -o /dev/null -w "%{http_code}" -H "Authorization: Bearer $CLOUDFLARE_API_TOKEN" -H "Content-Type: application/json" \
      -X PATCH "$API/accounts/$CLOUDFLARE_ACCOUNT_ID/pages/projects/$PROJECT" --data @- || echo 000)
    echo "기록장 저장소(D1): 준비 · 표 $QC · 연결 $BC (200=정상)"
    # 팀 방문 기록의 암호화 열쇠(관리 비밀번호에서 만든 값)를 Pages 비밀 환경값으로. 값은 출력하지 않는다.
    if [ -n "${ADMIN_PASSWORD:-}" ]; then
      VC=$(python3 -c "import json,visit_log,os;print(json.dumps({'deployment_configs':{'production':{'env_vars':{'VISIT_KEY':{'type':'secret_text','value':visit_log.key_b64(os.environ['ADMIN_PASSWORD'])}}}}}))" \
        | curl -s -o /dev/null -w "%{http_code}" -H "Authorization: Bearer $CLOUDFLARE_API_TOKEN" -H "Content-Type: application/json" \
        -X PATCH "$API/accounts/$CLOUDFLARE_ACCOUNT_ID/pages/projects/$PROJECT" --data @- || echo 000)
      echo "팀 방문 기록: 열쇠 설정 $VC (200=정상)"
    fi
  else
    echo "::warning::기록장 저장소(D1) 만들기 실패 - 키에 'D1 편집' 권한이 있는지 확인"
  fi
else
  echo "기록장 저장소(D1): 건너뜀 (조회 $D1C - 401·403 이면 Cloudflare 키에 'D1 편집' 권한 추가 필요)"
  # 원인 진단: Cloudflare 오류 코드·문구만(키·ID 값 없음). 10000=인증(권한 없음·다른 토큰), 7003/7000=주소·계정 문제
  python3 -c "import json;d=json.load(open('/tmp/d1_list.json'));print('  Cloudflare 응답:', '; '.join(f\"{e.get('code')} {str(e.get('message',''))[:80]}\" for e in d.get('errors') or []) or '오류 없음')" 2>/dev/null || true
fi
unset ADMIN_PASSWORD  # 이 뒤의 도구(npx 등)에는 관리 비밀번호를 넘기지 않는다
# 부가 기능(KV·방문 집계·백업 Worker·AI Gateway·Vectorize·알림) — 권한 있는 것만, 실패해도 배포는 계속
D1ID="${D1ID:-}" bash cf_platform.sh "$DIR" "$PROJECT" || echo "::warning::클라우드 부가 기능 준비 중 오류(배포는 계속)"
npx --yes wrangler@3 pages deploy "$DIR" --project-name="$PROJECT" --branch=main --commit-dirty=true > /tmp/cf_deploy_full.txt 2>&1
RC=$?
grep -v -i "token" /tmp/cf_deploy_full.txt | tail -5 > /tmp/cf_deploy.txt
# 미리보기 주소는 공개 로그에 남기지 않는다(해시 부분 가림)
sed -E 's#https://[a-z0-9]+\.([a-z0-9-]+)\.pages\.dev#https://********.\1.pages.dev#g' /tmp/cf_deploy.txt
# 2026-11-30: 배포가 실패해도 성공으로 보이던 문제 - 완료 문구가 없으면 오류 요약(키·계정 ID 가림)을 남기고 단계를 실패로 끝낸다
if [ "$RC" -ne 0 ] || ! grep -q -E "Deployment complete|Success! Uploaded|✨" /tmp/cf_deploy_full.txt; then
  echo "::error::Cloudflare Pages 배포 실패(종료 코드 $RC) - 아래 오류 요약 확인"
  grep -i -E "error|✘|authentication|permission|not found|forbidden|10000|8000" /tmp/cf_deploy_full.txt \
    | grep -v -i "token" | sed -E 's#[0-9a-f]{32}#<가림>#g; s#https://[a-z0-9]+\.([a-z0-9-]+)\.pages\.dev#https://********.\1.pages.dev#g' | head -15
  exit 1
fi
echo "Cloudflare Pages: https://$PROJECT.pages.dev"
# 보안 실측: 로그인 없이 열면 Cloudflare Access 로그인으로 넘어가야 한다(본 주소·배포별 미리보기 주소 모두)
probe() {
  local u="$1" kind="${2:-main}" code loc
  code=$(curl -s -o /dev/null -w "%{http_code}" --max-time 15 "$u" || echo 000)
  loc=$(curl -s -o /dev/null -w "%{redirect_url}" --max-time 15 "$u" || true)
  if [[ "$loc" == *cloudflareaccess.com* ]] || [ "$code" = "401" ] || [ "$code" = "403" ] || { [ "$kind" = "preview" ] && [ "$code" = "404" ]; }; then
    echo "Access 보호: 정상 ($code · $kind)"
  else
    echo "::warning::Access 보호 미적용으로 보임($code) - 로그인 없이 열리는 주소가 있습니다(페이지 암호는 유지). Cloudflare Zero Trust > Access 앱에 *.$PROJECT.pages.dev 를 추가하세요"
    echo "Access 보호: 미적용 ($code)"
  fi
}
probe "https://$PROJECT.pages.dev/full/"
PREV=$(grep -o -E "https://[a-z0-9]+\.$PROJECT\.pages\.dev" /tmp/cf_deploy.txt | head -1)
if [ -n "$PREV" ]; then probe "$PREV/full/" preview; probe "$PREV/full/report.pdf" preview; fi
# 지난 배포 미리보기 주소(미들웨어 이전 배포)는 Access 와일드카드(*.$PROJECT.pages.dev)로만 닫힌다 - 하나 골라 실측(주소는 출력 안 함)
OLD=$(npx --yes wrangler@3 pages deployment list --project-name="$PROJECT" 2>/dev/null | grep -o -E "https://[a-z0-9]+\.$PROJECT\.pages\.dev" | grep -v -F "${PREV:-none}" | tail -1)
if [ -n "$OLD" ]; then
  c=$(curl -s -o /dev/null -w "%{http_code}" --max-time 15 "$OLD/full/report.pdf" || echo 000)
  l=$(curl -s -o /dev/null -w "%{redirect_url}" --max-time 15 "$OLD/full/report.pdf" || true)
  if [[ "$l" == *cloudflareaccess.com* ]] || [ "$c" = "401" ] || [ "$c" = "403" ] || [ "$c" = "404" ]; then echo "Access 보호: 정상 ($c · 지난 배포)"
  else echo "::warning::지난 배포 미리보기 주소가 로그인 없이 열립니다($c) - Access 앱에 *.$PROJECT.pages.dev 추가 필요"; echo "Access 보호: 미적용 ($c · 지난 배포)"; fi
fi
