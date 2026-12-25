// 관리 탭 '🗣️ AI 단톡방(교육)' 호출 창구(Cloudflare Workers AI 바인딩 AI, 무료 일일 사용량 안에서만).
// - 대화 내용은 저장하지 않는다(요청마다 받아 답만 돌려줌). 키·비밀값 없음(바인딩 사용).
// - 본 주소는 Cloudflare Access(이메일 로그인) 뒤에 있고, 미리보기 주소는 _middleware.js 가 404 로 막는다.
//   여기서도 Access 흔적 헤더 + 사용자 지정 헤더(X-VS-Req)가 없으면 거절한다(이중 확인).
// - 무료 한도 보호: 하루 호출 상한(KV 카운터), 입력·출력 길이 상한, 개인정보 패턴 거절.
//   Workers AI 무료 사용량(하루 10,000 Neurons)은 자동 수집 작업과 공유되므로 상한을 작게 둔다.
const DAY_CAP = 60;           // 하루 호출 수(AI 한 번 답 = 1회)
const MAX_MSGS = 8, MAX_ONE = 1500, MAX_ALL = 6000, MAX_OUT = 350;
const MODELS = {              // 무료 요금제에서 쓸 수 있는 모델만(2026-12 문서 기준). 응답 못 하면 그 AI만 안내한다.
  gemma: {id: '@cf/google/gemma-4-26b-a4b-it', name: '젬마', extra: {chat_template_kwargs: {enable_thinking: false}}},
  qwen:  {id: '@cf/qwen/qwen3-30b-a3b-fp8', name: '큐웬', extra: {chat_template_kwargs: {enable_thinking: false}}},
  glm:   {id: '@cf/zai-org/glm-4.7-flash', name: 'GLM', extra: {}},
  oss:   {id: '@cf/openai/gpt-oss-20b', name: '오에스에스', extra: {}},
};
const BOARD = {   // '이사회 모드': 가상 인물 역할극(레드팀 1차 협의용). 실제 회사·개인의 발언이 아니다.
  boardA: '1위 경쟁사의 전략팀장. 시장 점유·가격·번들·영업 관점에서 이 안건의 약점을 찌른다.',
  boardB: '2위 경쟁사의 상품 PM. 콘텐츠 품질·수강 경험·신규 과정 관점에서 이 안건의 약점을 찌른다.',
  boardC: '시도교육청 장학사. 예산·교사 수요·운영 부담·민원 관점에서 이 안건을 검토한다.',
};
const MONEY = [/\d[\d,.]*\s*(억|조|만\s?원|천\s?원|백만\s?원|천만\s?원)/, /\d[\d,]*\s*원(?![가-힣])/];  // 이사회 모드에서 내부 금액을 막는 안전장치
const ROLES = {
  free: '자유 대화: 질문에 짧고 정확하게 답한다.',
  draft: '초벌 담당: 요청에 맞는 초안을 만든다. 번호나 짧은 문단으로 정리한다.',
  review: '검수 담당: 앞선 답변에서 사실 오류, 어색한 표현, 빠진 점만 짚는다. 고칠 문장을 제안한다.',
  summary: '요약 담당: 지금까지의 대화를 3줄로 요약하고 다음 행동 1개를 적는다.',
  boardM: '사회자: 위 세 의견을 "합의" 1줄, "반대" 1줄, "다음 행동" 1개, "내부 수치로 검증할 것" 1개로 정리한다.',
  ...Object.fromEntries(Object.keys(BOARD).map(k => [k, BOARD[k]])),
};
const PII = [/\d{6}\s*-?\s*[1-4]\d{6}/, /01[016789][-\s]?\d{3,4}[-\s]?\d{4}/, /[\w.+-]+@[\w-]+\.[\w.-]+/, /\d{4}[-\s]?\d{4}[-\s]?\d{4}[-\s]?\d{4}/];
const H = {'Content-Type': 'application/json; charset=utf-8', 'Cache-Control': 'no-store', 'X-Robots-Tag': 'noindex'};
const j = (o, status = 200) => new Response(JSON.stringify(o), {status, headers: H});

function guard(request) {
  const hdr = request.headers;
  if (!hdr.get('cf-access-jwt-assertion') && !hdr.get('cf-access-authenticated-user-email')) return 'login';
  if (hdr.get('x-vs-req') !== '1') return 'header';
  return '';
}

function pick(r) {  // 모델마다 응답 모양이 달라 여러 형태를 받는다
  if (!r) return '';
  if (typeof r === 'string') return r;
  let t = r.response;
  if (typeof t !== 'string' && r.choices && r.choices[0]) t = (r.choices[0].message || {}).content || r.choices[0].text;
  if (typeof t !== 'string' && r.result) t = r.result.response;
  if (typeof t !== 'string' && Array.isArray(r.output)) {
    t = r.output.map(o => (Array.isArray(o.content) ? o.content.map(c => c.text || '').join('') : (typeof o.content === 'string' ? o.content : ''))).join('');
  }
  return typeof t === 'string' ? t : '';
}

const dayKey = () => 'aichat:' + new Date().toISOString().slice(0, 10).replace(/-/g, '');

export async function onRequest({request, env}) {
  const bad = guard(request);
  if (bad) return j({ok: false, error: bad}, 403);
  if (!env.KV) return j({ok: false, error: 'not_ready'}, 503);
  const used = +(await env.KV.get(dayKey())) || 0;
  const models = Object.entries(MODELS).map(([k, m]) => ({k, name: m.name}));
  if (request.method === 'GET') return j({ok: true, ai: !!env.AI, left: Math.max(0, DAY_CAP - used), cap: DAY_CAP, models});
  if (request.method !== 'POST') return j({ok: false, error: 'method'}, 405);
  if (!env.AI) return j({ok: false, error: 'not_bound'}, 503);
  try {
    const len = +(request.headers.get('content-length') || 0);
    if (len > MAX_ALL + 3000) return j({ok: false, error: 'size'}, 413);
    const b = await request.json();
    const m = MODELS[String(b.who || '')];
    const role = ROLES[String(b.role || 'free')] ? String(b.role || 'free') : 'free';
    if (!m) return j({ok: false, error: 'model'}, 400);
    const msgs = (Array.isArray(b.msgs) ? b.msgs : []).slice(-MAX_MSGS).map(x => ({n: String(x.n || '').slice(0, 24), t: String(x.t || '').slice(0, MAX_ONE)})).filter(x => x.t);
    if (!msgs.length || msgs.reduce((a, x) => a + x.t.length, 0) > MAX_ALL) return j({ok: false, error: 'input'}, 400);
    if (msgs.some(x => PII.some(re => re.test(x.t)))) return j({ok: false, error: 'pii'}, 400);
    if (role.startsWith('board') && msgs.some(x => x.n === '나' && MONEY.some(re => re.test(x.t)))) return j({ok: false, error: 'money'}, 400);
    if (used >= DAY_CAP) return j({ok: false, error: 'daily_cap', left: 0}, 429);
    await env.KV.put(dayKey(), String(used + 1), {expirationTtl: 172800});
    const persona = BOARD[role];
    const sys = persona
      ? '당신은 가상 인물 역할극을 하는 AI다. 인물: ' + persona + ' 한국어 4문장 이내로 답한다. 실제 회사·개인의 발언이 아닌 가정이다. 안건에 없는 수치·사실을 지어내지 않고, 회사 내부 자료를 아는 척하지 않는다. 구성: ① 이 안건의 약점·리스크 ② 그 인물이라면 어떻게 공략·요구할지 한 줄.'
      : role === 'boardM' ? '당신은 가상 이사회의 사회자 역할을 하는 AI다. 한국어로 간결하게 정리한다. ' + ROLES.boardM
      : '당신은 "' + m.name + '"이라는 이름의 AI로, 비바샘원격교육연수원 팀 교육용 AI 단톡방에 참여 중이다. 한국어로 5문장 이내로 간결하게 답한다. '
      + '모르면 모른다고 말하고, 확인되지 않은 수치나 사실을 지어내지 않는다. 회사 내부 자료를 알고 있는 것처럼 말하지 않는다. 역할: ' + ROLES[role];
    const talk = msgs.map(x => x.n + ': ' + x.t).join('\n');
    const input = {messages: [{role: 'system', content: sys}, {role: 'user', content: '[대화 기록]\n' + talk + (role.startsWith('board') ? '\n\n위 안건과 앞선 발언에 대해 맡은 역할로서 답하세요.' : '\n\n위 대화에 이어 당신(이름: ' + m.name + ')의 답을 쓰세요.')}], max_tokens: MAX_OUT, temperature: 0.4, ...m.extra};
    const res = await env.AI.run(m.id, input);
    const text = pick(res).replace(/<think>[\s\S]*?<\/think>/g, '').trim().slice(0, 1500);
    if (!text) return j({ok: false, error: 'empty', left: Math.max(0, DAY_CAP - used - 1)}, 502);
    return j({ok: true, name: m.name, text, left: Math.max(0, DAY_CAP - used - 1)});
  } catch (e) {
    const msg = String(e && e.message || e);
    if (/3036|daily free allocation|neurons/i.test(msg)) return j({ok: false, error: 'free_limit'}, 429);
    if (/5035|3040|capacity|3042|5028|invalid|deprecated/i.test(msg)) return j({ok: false, error: 'model_off'}, 502);
    return j({ok: false, error: 'server'}, 500);
  }
}
