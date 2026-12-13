// 관리 화면 개인 설정의 기기 간 공유(Cloudflare KV, 바인딩 이름 KV).
// - 저장하는 것: 관리 칸 열람 기록(칸 이름·시각) 같은 화면 설정뿐. 업무 본문·이메일은 저장하지 않는다.
// - 본 주소는 Cloudflare Access(이메일 로그인) 뒤. 여기서도 Access 흔적 헤더·사용자 지정 헤더가 없으면 거절.
// - 무료 한도 보호(KV 쓰기 하루 1천): 키 화이트리스트, 값 16KB 상한, 같은 키 쓰기는 브라우저에서 1분에 1번 이하로 묶어 보낸다.
const KEYS = new Set(['admUse', 'ui']);
const MAX = 16000;
const H = {'Content-Type': 'application/json; charset=utf-8', 'Cache-Control': 'no-store', 'X-Robots-Tag': 'noindex'};
const j = (o, status = 200) => new Response(JSON.stringify(o), {status, headers: H});

export async function onRequest({request, env}) {
  const hdr = request.headers;
  if (!hdr.get('cf-access-jwt-assertion') && !hdr.get('cf-access-authenticated-user-email')) return j({ok: false, error: 'login'}, 403);
  if (hdr.get('x-vs-req') !== '1') return j({ok: false, error: 'header'}, 403);
  const kv = env.KV;
  if (!kv) return j({ok: false, error: 'not_bound'}, 503);
  const k = new URL(request.url).searchParams.get('k') || '';
  if (!KEYS.has(k)) return j({ok: false, error: 'key'}, 400);
  try {
    if (request.method === 'GET') {
      const v = await kv.get('pref:' + k);
      return j({ok: true, v: v ? JSON.parse(v) : null});
    }
    if (request.method === 'PUT') {
      const t = await request.text();
      if (t.length > MAX) return j({ok: false, error: 'size'}, 413);
      JSON.parse(t);  // JSON 이 아니면 거절
      await kv.put('pref:' + k, t);
      return j({ok: true});
    }
    return j({ok: false, error: 'method'}, 405);
  } catch (e) {
    return j({ok: false, error: /limit/i.test(String(e && e.message)) ? 'free_limit' : 'server'}, 500);
  }
}
