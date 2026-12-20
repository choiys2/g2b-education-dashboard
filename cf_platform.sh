#!/usr/bin/env bash
# Cloudflare 부가 기능 준비(2026-12-13 사용자 승인 '열린 기능 모두 + 추천 3종'). cf_pages_deploy.sh 가 Pages 배포 직전에 부른다.
# 원칙: 키에 그 기능 권한이 있을 때만 만들고·연결한다. 없으면 '건너뜀'만 남기고 배포는 그대로 진행.
#       키·계정 ID·DB ID·이메일 값은 출력하지 않는다(HTTP 코드와 '준비/건너뜀'만). 모두 무료 한도 안.
# 인자: $1 = 배포 폴더(_site), $2 = Pages 프로젝트 이름. 환경: D1ID(기록장 DB, 있으면), CF_ALERT_EMAIL(선택).
set -u -o pipefail
DIR="$1"; PROJECT="$2"
API="https://api.cloudflare.com/client/v4"; A="$API/accounts/$CLOUDFLARE_ACCOUNT_ID"
AUTH=(-H "Authorization: Bearer $CLOUDFLARE_API_TOKEN")
get() { curl -s -m 30 "${AUTH[@]}" -o "$2" -w "%{http_code}" "$A/$1" || echo 000; }
send() { curl -s -m 30 "${AUTH[@]}" -H "Content-Type: application/json" -X "$1" -o "$4" -w "%{http_code}" "$A/$2" --data "$3" || echo 000; }
pick() { python3 - "$@" <<'PY' 2>/dev/null
import json, sys
f, field, key, val = sys.argv[1:5]
try:
    d = json.load(open(f)).get("result") or []
    d = d if isinstance(d, list) else [d]
    print(next((str(x.get(field, "")) for x in d if str(x.get(key, "")) == val), ""))
except Exception:
    print("")
PY
}
T=$(mktemp -d); SUM=()

# 1) KV(간단 저장소): 관리 화면 설정의 기기 간 공유 + 백업 보관. Pages 에 바인딩 KV 로 연결(기록장 DB 바인딩은 함께 다시 적어 유지).
KVNAME="${KV_NAMESPACE:-vs-insight-kv}"; KVID=""
KC=$(get "storage/kv/namespaces?per_page=100" "$T/kv.json"); KN=""
if [ "$KC" = 200 ]; then
  KVID=$(pick "$T/kv.json" id title "$KVNAME")
  if [ -z "$KVID" ]; then KN=$(send POST storage/kv/namespaces "{\"title\":\"$KVNAME\"}" "$T/kvn.json"); KVID=$(pick "$T/kvn.json" id title "$KVNAME"); fi
fi
if [ -n "$KVID" ]; then
  BODY=$(python3 -c "import json,os,sys;p={'kv_namespaces':{'KV':{'namespace_id':sys.argv[1]}};d=os.environ.get('D1ID','');p.update({'d1_databases':{'DB':{'id':d}}} if d else {});print(json.dumps({'deployment_configs':{'production':p}}))" "$KVID")
  SUM+=("KV=연결 $(send PATCH "pages/projects/$PROJECT" "$BODY" "$T/pp.json")")
  # 관리 탭 'AI 단톡방(교육)': Workers AI 바인딩(AI, 무료 일일 사용량). 위 연결이 먼저 끝난 뒤 별도로 한 번 더(실패해도 KV·기록장 연결은 그대로).
  BODY_AI=$(python3 -c "import json,os,sys;p={'kv_namespaces':{'KV':{'namespace_id':sys.argv[1]}},'ai_bindings':{'AI':{'project_id':'workers-ai'}}};d=os.environ.get('D1ID','');p.update({'d1_databases':{'DB':{'id':d}}} if d else {});print(json.dumps({'deployment_configs':{'production':p}}))" "$KVID")
  SUM+=("AI바인딩=$(send PATCH "pages/projects/$PROJECT" "$BODY_AI" "$T/pai.json") (200=연결 · 그 밖이면 Pages 설정 > 바인딩 > Workers AI 에 이름 AI 로 직접 추가)")
else SUM+=("KV=건너뜀(조회 $KC·만들기 ${KN:--})"); fi

# 2) Web Analytics(쿠키 없는 방문 집계): 사이트를 찾거나 만들고, 배포본 HTML 에 집계 스크립트를 넣는다(관리 › 운영 표의 원자료).
HOST="$PROJECT.pages.dev"; WTOK=""
RC=$(get "rum/site_info/list?per_page=100" "$T/rum.json"); RN=""
if [ "$RC" = 200 ]; then
  WTOK=$(python3 -c "import json,sys;d=json.load(open(sys.argv[1])).get('result') or [];print(next((x.get('site_token','') for x in d if sys.argv[2].split('.')[0] in (str(x.get('host',''))+' '+str((x.get('ruleset') or {}).get('zone_name','')))),''))" "$T/rum.json" "$HOST" 2>/dev/null)
  if [ -z "$WTOK" ]; then RN=$(send POST rum/site_info "{\"host\":\"$HOST\",\"auto_install\":false}" "$T/rumn.json")
    WTOK=$(python3 -c "import json,sys;print((json.load(open(sys.argv[1])).get('result') or {}).get('site_token',''))" "$T/rumn.json" 2>/dev/null); fi
fi
AUTO=$(python3 -c "import json,sys;d=json.load(open(sys.argv[1])).get('result') or [];print(next(('1' for x in d if sys.argv[2].split('.')[0] in str(x.get('host',''))+str((x.get('ruleset') or {}).get('zone_name','')) and x.get('auto_install')),''))" "$T/rum.json" "$HOST" 2>/dev/null)
if [ -n "$AUTO" ] || { [ -n "$WTOK" ] && [ -z "$RN" ]; }; then SUM+=("방문집계=사용(Pages 에서 켠 사이트 — 집계 코드는 Pages 가 넣음)")
elif [ -n "$WTOK" ] && [[ "$WTOK" =~ ^[A-Za-z0-9]+$ ]]; then
  N=0; while IFS= read -r -d '' f; do
    grep -q "cloudflareinsights" "$f" || { python3 - "$f" "$WTOK" <<'PY'
import sys
p, t = sys.argv[1], sys.argv[2]
s = open(p, encoding="utf-8").read()
tag = f"<script defer src=\"https://static.cloudflareinsights.com/beacon.min.js\" data-cf-beacon='{{\"token\":\"{t}\",\"spa\":false}}'></script>"
i = s.lower().rfind("</body>")
open(p, "w", encoding="utf-8").write(s[:i] + tag + s[i:] if i >= 0 else s + tag)
PY
      N=$((N+1)); }
  done < <(find "$DIR" -name "*.html" -print0); SUM+=("방문집계=${N}쪽")
else SUM+=("방문집계=건너뜀(조회 $RC·등록된 사이트 $(python3 -c "import json;d=json.load(open('$T/rum.json')).get('result') or [];print(len(d),'개·pages.dev',sum(1 for x in d if 'pages.dev' in str(x.get('host',''))+str((x.get('ruleset') or {}).get('zone_name',''))))" 2>/dev/null)·만들기 ${RN:--})"); fi

# 3) 백업 예약 실행 Worker(매일 03:23 KST): 기록장(암호문)·V2030 을 KV 에 14일치 보관. 공개 주소 없음.
WC=$(get "workers/scripts" "$T/ws.json")
if [ -n "$KVID" ] && [ "$WC" = 200 ]; then
  get "d1/database?per_page=100" "$T/d1.json" >/dev/null
  V2ID=$(pick "$T/d1.json" uuid name "${V2030_DB:-vs-v2030}"); NID="${D1ID:-}"
  W="$T/w"; mkdir -p "$W"; cp cf_worker/guard.js "$W/guard.js"
  { echo 'name = "vs-insight-guard"'; echo 'main = "guard.js"'; echo 'compatibility_date = "2026-11-01"'; echo 'workers_dev = false'
    echo '[triggers]'; echo 'crons = ["23 18 * * *"]'
    echo '[[kv_namespaces]]'; echo 'binding = "KV"'; echo "id = \"$KVID\""
    [ -n "$NID" ] && { echo '[[d1_databases]]'; echo 'binding = "DB"'; echo "database_name = \"${D1_NOTES_DB:-vs-insight-notes}\""; echo "database_id = \"$NID\""; }
    [ -n "$V2ID" ] && { echo '[[d1_databases]]'; echo 'binding = "V2030"'; echo "database_name = \"${V2030_DB:-vs-v2030}\""; echo "database_id = \"$V2ID\""; }
  } > "$W/wrangler.toml"
  if (cd "$W" && timeout 150 npx --yes wrangler@3 deploy > "$T/wd.txt" 2>&1); then SUM+=("백업Worker=배포(기록장 $([ -n "$NID" ] && echo O || echo X)·V2030 $([ -n "$V2ID" ] && echo O || echo X))")
  else SUM+=("백업Worker=실패"); grep -i -E "error|✘" "$T/wd.txt" | grep -v -i token | sed -E 's#[0-9a-f]{32}#<가림>#g' | head -3; fi
else SUM+=("백업Worker=건너뜀(KV $([ -n "$KVID" ] && echo O || echo X)·Workers $WC)"); fi

# 4) AI Gateway(무료 AI 호출 캐시·횟수 제한·기록): 'vs-insight' 를 만들어 두면 gemini_client.cf_ai 가 자동으로 경유한다.
AIG="${CF_AIG_ID:-vs-insight}"
case "$(get "ai-gateway/gateways/$AIG" "$T/aig.json")" in
  200) SUM+=("AIGateway=사용");;
  404) SUM+=("AIGateway=생성 $(send POST ai-gateway/gateways "{\"id\":\"$AIG\",\"cache_ttl\":86400,\"cache_invalidate_on_update\":true,\"collect_logs\":true,\"rate_limiting_interval\":60,\"rate_limiting_limit\":30,\"rate_limiting_technique\":\"fixed\"}" "$T/aign.json")");;
  *) SUM+=("AIGateway=건너뜀(권한)");;
esac

# 5) Vectorize(뜻으로 찾기): 단초 신호 ↔ 공개 뉴스 연결 추천용 색인(bge-m3, 1024차원). 채우기는 cf_vector.py.
VX="${CF_VECTOR_INDEX:-vs-signals}"
case "$(get "vectorize/v2/indexes/$VX" "$T/vx.json")" in
  200) SUM+=("Vectorize=사용");;
  404|410) SUM+=("Vectorize=생성 $(send POST vectorize/v2/indexes "{\"name\":\"$VX\",\"config\":{\"dimensions\":1024,\"metric\":\"cosine\"},\"description\":\"public news + signal titles\"}" "$T/vxn.json")");;
  *) SUM+=("Vectorize=건너뜀(권한)");;
esac

# 6) 알림: 배포 실패를 메일로(CF_ALERT_EMAIL 시크릿이 있을 때만, 같은 이름 정책이 있으면 그대로).
if [ -n "${CF_ALERT_EMAIL:-}" ] && [ "$(get "alerting/v3/policies" "$T/al.json")" = 200 ]; then
  PN="VS 대시보드 배포 실패"
  if [ -z "$(pick "$T/al.json" id name "$PN")" ]; then
    PID=$(python3 -c "import json,sys;print((json.load(open(sys.argv[1])).get('result') or {}).get('id',''))" "$T/pp.json" 2>/dev/null)
    if [ -z "$PID" ] && [ "$(get "pages/projects/$PROJECT" "$T/pg.json")" = 200 ]; then
      PID=$(python3 -c "import json,sys;print((json.load(open(sys.argv[1])).get('result') or {}).get('id',''))" "$T/pg.json" 2>/dev/null)
    fi
    BODY=$(PN="$PN" PID="$PID" python3 -c "import json,os;f={'event':['EVENT_DEPLOYMENT_FAILED'],'environment':['ENVIRONMENT_PRODUCTION']};p=os.environ['PID'];f.update({'project_id':[p]} if p else {});print(json.dumps({'name':os.environ['PN'],'alert_type':'pages_event_alert','enabled':True,'mechanisms':{'email':[{'id':os.environ['CF_ALERT_EMAIL']}]},'filters':f}))")
    AC=$(send POST alerting/v3/policies "$BODY" "$T/aln.json")
    if [ "$AC" != 200 ]; then  # 메일 주소는 지우고 Cloudflare 오류 코드·문구만 남김
      python3 -c "import json,os,sys;d=json.load(open(sys.argv[1]));e=os.environ.get('CF_ALERT_EMAIL','');print('알림 오류:',' / '.join((str(x.get('code'))+' '+str(x.get('message',''))).replace(e,'(메일)') for x in (d.get('errors') or []))[:300])" "$T/aln.json" 2>/dev/null || true
    fi
    SUM+=("알림=생성 $AC(프로젝트ID $([ -n "$PID" ] && echo O || echo X))")
  else SUM+=("알림=있음"); fi
else SUM+=("알림=건너뜀(CF_ALERT_EMAIL 없음)"); fi

echo "클라우드 기능 준비: ${SUM[*]}"
rm -rf "$T"
