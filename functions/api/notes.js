// 관리 탭 '📝 기록장' 저장소(Cloudflare D1, 바인딩 이름 DB).
// - 본문은 브라우저에서 관리 비밀번호로 암호화한 암호문(iv·ct)만 받는다. 서버·DB 는 내용을 읽지 못한다.
// - 본 주소는 Cloudflare Access(이메일 로그인) 뒤에 있고, 미리보기 주소는 _middleware.js 가 404 로 막는다.
//   여기서도 Access 흔적 헤더가 없으면 거절한다(이중 확인). 이메일은 저장하지 않는다.
// - 무료 한도 보호: 하루 쓰기 300건, 한 번에 읽기 300건, 본문 16KB 상한.
const KINDS = new Set(['decision', 'plan', 'sales', 'check'])  // check = 전체흐름 점검 항목의 완료·이어짐;
const DAY_WRITE_CAP = 300, LIST_CAP = 300, CT_MAX = 16000;
const H = {'Content-Type': 'application/json; charset=utf-8', 'Cache-Control': 'no-store', 'X-Robots-Tag': 'noindex'};
const j = (o, status = 200) => new Response(JSON.stringify(o), {status, headers: H});
const B64 = /^[A-Za-z0-9+/=]+$/;

function guard(request) {
  const hdr = request.headers;
  if (!hdr.get('cf-access-jwt-assertion') && !hdr.get('cf-access-authenticated-user-email')) return 'login';
  if (hdr.get('x-vs-req') !== '1') return 'header';  // 다른 사이트에서 보낸 폼·요청 차단(사용자 지정 헤더는 교차 출처에서 못 붙임)
  return '';
}

export async function onRequest({request, env}) {
  const bad = guard(request);
  if (bad) return j({ok: false, error: bad}, 403);
  const db = env.DB;
  if (!db) return j({ok: false, error: 'not_bound'}, 503);
  const url = new URL(request.url);
  try {
    if (request.method === 'GET') {
      const kind = url.searchParams.get('kind') || '';
      if (url.searchParams.get('ping')) return j({ok: true});
      if (!KINDS.has(kind)) return j({ok: false, error: 'kind'}, 400);
      const r = await db.prepare('SELECT id, upd, iv, ct FROM notes WHERE kind = ?1 AND del = 0 ORDER BY upd DESC LIMIT ?2').bind(kind, LIST_CAP).all();
      return j({ok: true, items: r.results || []});
    }
    if (request.method === 'POST' || request.method === 'DELETE') {
      const len = +(request.headers.get('content-length') || 0);
      if (len > CT_MAX + 2000) return j({ok: false, error: 'size'}, 413);
      const since = Date.now() - 86400000;
      const c = await db.prepare('SELECT COUNT(*) AS n FROM notes WHERE upd > ?1').bind(since).first();
      if (c && c.n >= DAY_WRITE_CAP) return j({ok: false, error: 'daily_cap'}, 429);
      const now = Date.now();
      if (request.method === 'DELETE') {
        const id = url.searchParams.get('id') || '';
        if (!/^[a-f0-9-]{36}$/.test(id)) return j({ok: false, error: 'id'}, 400);
        await db.prepare('UPDATE notes SET del = 1, upd = ?2, ct = \'\', iv = \'\' WHERE id = ?1').bind(id, now).run();
        return j({ok: true});
      }
      const b = await request.json();
      const kind = String(b.kind || ''), iv = String(b.iv || ''), ct = String(b.ct || '');
      if (!KINDS.has(kind) || !B64.test(iv) || iv.length > 32 || !B64.test(ct) || ct.length > CT_MAX) return j({ok: false, error: 'input'}, 400);
      const id = b.id ? String(b.id) : crypto.randomUUID();
      if (!/^[a-f0-9-]{36}$/.test(id)) return j({ok: false, error: 'id'}, 400);
      await db.prepare('INSERT INTO notes (id, kind, ts, upd, del, iv, ct) VALUES (?1, ?2, ?3, ?3, 0, ?4, ?5) '
        + 'ON CONFLICT(id) DO UPDATE SET upd = ?3, iv = ?4, ct = ?5 WHERE kind = ?2 AND del = 0').bind(id, kind, now, iv, ct).run();
      return j({ok: true, id, upd: now});
    }
    return j({ok: false, error: 'method'}, 405);
  } catch (e) {
    const m = String(e && e.message || e);
    if (/daily row|free tier/i.test(m)) return j({ok: false, error: 'free_limit'}, 429);
    if (/no such table/i.test(m)) return j({ok: false, error: 'not_ready'}, 503);
    return j({ok: false, error: 'server'}, 500);
  }
}
