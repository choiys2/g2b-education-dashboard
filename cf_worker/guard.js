// vs-insight-guard: 매일 새벽 기록장·V2030 저장소를 KV 에 백업하는 예약 실행 Worker(Cloudflare Workers 무료 등급).
// - 공개 주소 없음(workers.dev 끔, fetch 는 404). 사람이 열 수 있는 화면이 없다.
// - 기록장은 브라우저에서 암호화된 암호문 그대로 복사한다(서버는 내용을 못 읽음).
// - KV 쓰기는 하루 3~4건(무료 하루 1천 건). 14일 지난 백업은 지운다.
const KEEP_DAYS = 14;
const V2030_TABLES = ['layer', 'signal', 'asset', 'bet', 'idea', 'link', 'milestone', 'kpi', 'journal'];

async function dump(db, tables) {
  const out = {};
  for (const t of tables) {
    try { out[t] = (await db.prepare(`SELECT * FROM ${t}`).all()).results || []; } catch (e) { out[t] = null; }
  }
  return out;
}

async function run(env) {
  const day = new Date(Date.now() + 9 * 3600e3).toISOString().slice(0, 10).replace(/-/g, '');
  const st = {at: new Date().toISOString(), day, notes: null, v2030: null, removed: 0, err: ''};
  try {
    if (env.DB) {
      const d = await dump(env.DB, ['notes']);
      st.notes = (d.notes || []).length;
      await env.KV.put(`bk:notes:${day}`, JSON.stringify(d));
    }
    if (env.V2030) {
      const d = await dump(env.V2030, V2030_TABLES);
      st.v2030 = Object.fromEntries(Object.entries(d).map(([k, v]) => [k, v ? v.length : -1]));
      await env.KV.put(`bk:v2030:${day}`, JSON.stringify(d));
    }
    const cut = new Date(Date.now() - KEEP_DAYS * 864e5 + 9 * 3600e3).toISOString().slice(0, 10).replace(/-/g, '');
    const ls = await env.KV.list({prefix: 'bk:'});
    for (const k of ls.keys) {
      const d = k.name.split(':').pop();
      if (d < cut) { await env.KV.delete(k.name); st.removed++; }
    }
  } catch (e) {
    st.err = String(e && e.message || e).slice(0, 120);
  }
  await env.KV.put('status:guard', JSON.stringify(st));
}

export default {
  async scheduled(_event, env, ctx) { ctx.waitUntil(run(env)); },
  async fetch() { return new Response('Not found', {status: 404}); },
};
