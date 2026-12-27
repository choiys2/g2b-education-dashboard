// 팀 방문 기록(Cloudflare D1, 바인딩 DB·환경값 VISIT_KEY). 관리 화면 '👣 팀 방문' 전용.
// - 로그인 관문(Cloudflare Access)이 알려 준 이메일을 **암호화해** 저장한다(AES-GCM). 평문 이메일은 DB 에 남지 않는다.
// - 남기는 것: 날짜(한국), 그날 첫·마지막 접속 시각, 횟수. 어떤 화면을 봤는지는 남기지 않는다.
// - 읽기는 관리 비밀번호로 연 화면만 가진 열쇠(x-vs-visit)가 있어야 한다. 180일 지난 기록은 지운다.
const H = {'Content-Type': 'application/json; charset=utf-8', 'Cache-Control': 'no-store', 'X-Robots-Tag': 'noindex'};
const j = (o, status = 200) => new Response(JSON.stringify(o), {status, headers: H});
const enc = new TextEncoder();
const b64 = a => btoa(String.fromCharCode(...new Uint8Array(a)));
const unb64 = s => Uint8Array.from(atob(s), c => c.charCodeAt(0));
const hex = a => [...new Uint8Array(a)].map(x => x.toString(16).padStart(2, '0')).join('');
const kst = ms => new Date(ms + 9 * 3600000).toISOString().slice(0, 10);

async function mac(raw, text) {
  const k = await crypto.subtle.importKey('raw', raw, {name: 'HMAC', hash: 'SHA-256'}, false, ['sign']);
  return hex(await crypto.subtle.sign('HMAC', k, enc.encode(text)));
}

export async function onRequest({request, env}) {
  const hdr = request.headers;
  if (!hdr.get('cf-access-jwt-assertion') && !hdr.get('cf-access-authenticated-user-email')) return j({ok: false, error: 'login'}, 403);
  if (hdr.get('x-vs-req') !== '1') return j({ok: false, error: 'header'}, 403);
  if (!env.DB || !env.VISIT_KEY) return j({ok: false, error: 'not_bound'}, 503);
  try {
    const raw = unb64(env.VISIT_KEY), now = Date.now();
    if (request.method === 'POST') {
      const email = (hdr.get('cf-access-authenticated-user-email') || '').trim().toLowerCase().slice(0, 120);
      if (!email) return j({ok: false, error: 'who'}, 400);
      const day = kst(now), id = await mac(raw, email + '|' + day);
      const iv = crypto.getRandomValues(new Uint8Array(12));
      const key = await crypto.subtle.importKey('raw', raw, {name: 'AES-GCM'}, false, ['encrypt']);
      const ct = await crypto.subtle.encrypt({name: 'AES-GCM', iv}, key, enc.encode(email));
      // 같은 날 5분 안의 새로 고침은 쓰지 않는다(무료 한도 보호)
      await env.DB.prepare('INSERT INTO visits (id, day, first, last, n, iv, ct) VALUES (?1, ?2, ?3, ?3, 1, ?4, ?5) '
        + 'ON CONFLICT(id) DO UPDATE SET last = ?3, n = n + 1 WHERE last < ?6').bind(id, day, now, b64(iv), b64(ct), now - 300000).run();
      if (Math.random() < 0.02) await env.DB.prepare('DELETE FROM visits WHERE day < ?1').bind(kst(now - 180 * 86400000)).run();
      return j({ok: true});
    }
    if (request.method === 'GET') {
      if (hdr.get('x-vs-visit') !== await mac(raw, 'read')) return j({ok: false, error: 'key'}, 403);
      const r = await env.DB.prepare('SELECT day, first, last, n, iv, ct FROM visits WHERE day >= ?1 ORDER BY last DESC LIMIT 2000').bind(kst(now - 60 * 86400000)).all();
      return j({ok: true, items: r.results || []});
    }
    return j({ok: false, error: 'method'}, 405);
  } catch (e) {
    const m = String(e && e.message || e);
    if (/no such table/i.test(m)) return j({ok: false, error: 'not_ready'}, 503);
    return j({ok: false, error: /limit/i.test(m) ? 'free_limit' : 'server'}, 500);
  }
}
