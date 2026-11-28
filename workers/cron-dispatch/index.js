// 매일 06:00 KST 정시에 대시보드 전체 수집·배포를 깨운다(효율-1, 2026-11-28).
// GitHub 자체 예약은 수 시간씩 늦게 돌아서, 정시 예약이 확실한 Cloudflare 예약 실행으로 repository_dispatch 를 보낸다.
// 토큰은 Worker 비밀값(GH_DISPATCH_TOKEN)에만 있다. 바깥에서 부를 수 있는 주소는 없다(fetch 는 404).
export default {
  async scheduled(event, env, ctx) {
    if (!env.GH_DISPATCH_TOKEN) { console.log("GH_DISPATCH_TOKEN 미설정"); return; }
    const r = await fetch(`https://api.github.com/repos/${env.REPO}/dispatches`, {
      method: "POST",
      headers: {
        "Authorization": `Bearer ${env.GH_DISPATCH_TOKEN}`,
        "Accept": "application/vnd.github+json",
        "User-Agent": "dashboard-cron",
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ event_type: "scheduled-full" }),
    });
    console.log("dispatch", r.status);  // 204 = 성공
    if (r.status !== 204) throw new Error("dispatch 실패 " + r.status);
  },
  async fetch() { return new Response("Not found", { status: 404 }); },
};
