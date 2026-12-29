// 실제 Claude 로 스튜디오를 처음부터 끝까지 돌려 보는 점검(사람이 직접 돌릴 때만, 자동 실행 금지).
// node live_run.cjs <빌드 html> <작업 폴더> : 작업 폴더에 rfp.txt(또는 rfp.json 의 text), lib.json 을 둔다. 결과·기록은 모두 작업 폴더에만 남는다(커밋 금지).
// 상한: LIVE_MAX_CALLS(기본 140), LIVE_MAX_USD(기본 45, 사용량 환산값)
const { chromium } = require('playwright'), fs = require('fs'), { spawn } = require('child_process'), path = require('path');
const [HTML, DIR] = process.argv.slice(2), F = f => path.join(DIR, f), has = f => fs.existsSync(F(f)), J = f => JSON.parse(fs.readFileSync(F(f), 'utf8'));
const MAXC = +(process.env.LIVE_MAX_CALLS || 140), MAXU = +(process.env.LIVE_MAX_USD || 45), MODEL = process.env.LIVE_MODEL || 'opus';
const rfp = has('rfp.txt') ? fs.readFileSync(F('rfp.txt'), 'utf8') : J('rfp.json').text; fs.mkdirSync(F('calls'), { recursive: true }); fs.mkdirSync(F('cwd'), { recursive: true }); fs.mkdirSync(F('out'), { recursive: true });
const say = m => { const l = new Date().toISOString().slice(11, 19) + ' ' + m; console.log(l); fs.appendFileSync(F('run.log'), l + '\n') };
const use = has('usage.json') ? J('usage.json') : { n: 0, usd: 0, out: 0, rows: [] }, live = new Map();
(async () => {
  const b = await chromium.launch(), pg = await b.newPage({ viewport: { width: 1366, height: 900 } }), errs = [];
  pg.on('pageerror', e => { errs.push(e.message); say('페이지 오류: ' + e.message) });
  await pg.exposeFunction('__persist', s => { fs.writeFileSync(F('state.tmp'), s); fs.renameSync(F('state.tmp'), F('state.json')) });
  await pg.exposeFunction('__file', (n, d) => { fs.writeFileSync(F('out/' + n.replace(/[\/\\]/g, '_')), d); say('받은 파일: ' + n) });
  await pg.exposeFunction('__stop', id => { const p = live.get(id); if (p) p.kill() });
  await pg.exposeFunction('__claude', (id, q, tier) => new Promise(ok => {
    if (use.n >= MAXC || use.usd >= MAXU) { say('상한 도달'); return ok({ code: 'sampling_disabled' }) }
    const n = ++use.n, t0 = Date.now(), label = q.slice(0, 46).replace(/\n/g, ' '); fs.writeFileSync(F(`calls/${n}.q.txt`), q);
    const p = spawn('claude', ['-p', '--model', MODEL, '--safe-mode', '--strict-mcp-config', '--setting-sources', '', '--no-session-persistence', '--tools', '', '--system-prompt', '요청한 JSON 하나만 답한다. 설명·코드 울타리를 붙이지 않는다.', '--output-format', 'stream-json', '--include-partial-messages', '--verbose'], { cwd: F('cwd') });
    live.set(id, p); let buf = '', text = '', res = null, last = 0;
    p.stdout.on('data', d => { buf += d; const ls = buf.split('\n'); buf = ls.pop(); for (const l of ls) { let j; try { j = JSON.parse(l) } catch { continue }
      if (j.type === 'stream_event') { text += j.event?.delta?.text || ''; if (Date.now() - last > 1500) { last = Date.now(); pg.evaluate(([i, x]) => window.__txt?.[i]?.(x), [id, text]).catch(() => { }) } } if (j.type === 'result') res = j } });
    p.on('error', () => { }); p.on('close', c => { live.delete(id); const a = res?.result || '', s = Math.round((Date.now() - t0) / 1000); use.usd += res?.total_cost_usd || 0; use.out += res?.usage?.output_tokens || 0;
      fs.writeFileSync(F(`calls/${n}.a.txt`), a || text); let v = null, code = ''; try { const i = a.search(/[{[]/); v = JSON.parse(a.slice(i, Math.max(a.lastIndexOf('}'), a.lastIndexOf(']')) + 1)) } catch { code = 'invalid_json' } if (!res || res.is_error) code = /limit|overload|429|529/i.test(a) ? 'rate_limited' : (res ? 'upstream_error' : 'cancelled');
      use.rows.push({ n, label, tier, s, out: res?.usage?.output_tokens, usd: res?.total_cost_usd, code, stop: res?.stop_reason }); fs.writeFileSync(F('usage.json'), JSON.stringify(use)); say(`#${n} ${tier} ${s}초 ${res?.usage?.output_tokens || 0}토큰 ${code || 'ok'} | ${label}`); ok(code ? { code } : { v }) });
    p.stdin.end(q) }));
  const st0 = has('state.json') ? J('state.json') : { ...J('lib.json'), 'projects/live': { id: 'live', title: '실제 점검', updated: '2027-01-02', ...(has('proj.json') ? J('proj.json') : {}) } };
  await pg.addInitScript(st => {
    const subs = [], cp = x => JSON.parse(JSON.stringify(x)); window.__st = st; window.__txt = {}; let sv = null, seq = 0;
    const kids = c => Object.keys(st).filter(k => k.startsWith(c + '/') && k.split('/').length === c.split('/').length + 1), mk = p => ({ exists: p in st, data: () => cp(st[p]), id: p.split('/').pop() });
    const fire = () => { setTimeout(() => subs.forEach(s => s()), 5); clearTimeout(sv); sv = setTimeout(() => window.__persist(JSON.stringify(st)), 300) }, sub = f => { subs.push(f); setTimeout(f, 5); return () => { const i = subs.indexOf(f); if (i >= 0) subs.splice(i, 1) } };
    const db = { collection: c => ({ onSnapshot: cb => sub(() => cb({ docs: kids(c).map(mk) })), get: async () => ({ docs: kids(c).map(mk) }) }), doc: p => ({ onSnapshot: cb => sub(() => cb(mk(p))), get: async () => mk(p), set: async d => { st[p] = cp(d); fire() }, update: async d => { st[p] = { ...(st[p] || {}), ...cp(d) }; fire() }, delete: async () => { delete st[p]; fire() } }) };
    const sample = { json: async (q, o = {}) => { const id = 'c' + ++seq; window.__txt[id] = t => o.onText?.({ text: t }); o.signal?.addEventListener('abort', () => window.__stop(id)); const r = await window.__claude(id, q, o.modelTier || ''); delete window.__txt[id]; if (r.code) throw { code: r.code }; return r.v } };
    window.claude = { use: async n => n === 'db' ? db : n === 'sample' ? sample : n === 'downloads' ? { save: async x => window.__file(x.filename, x.data) } : null };
  }, st0);
  await pg.goto('file://' + HTML + '#p-live'); await pg.waitForTimeout(1500);
  const shot = n => pg.screenshot({ path: F(`out/${n}.png`), fullPage: true });
  const idle = async tag => { let prev = ''; for (; ;) { await pg.waitForTimeout(4000); const r = await pg.evaluate(() => ({ on: AUTO.on, busy: !!S.busy, line: AUTO.steps.map(x => x.name + ':' + (x.st || '-') + (x.msg ? '(' + x.msg + ')' : '')).join(' '), note: AUTO.note, err: S.err, low: AUTO.low })); if (r.line !== prev) { prev = r.line; say(tag + ' ' + r.line) } if (!r.on && !r.busy) { say(`${tag} 끝 | ${r.note} | 오류 ${r.err || '없음'} | 낮은 등급 ${r.low || 0}`); return r } } };
  // LIVE_EVAL: 화면 안에서 돌릴 코드 한 덩어리(고친 단계만 짧게 확인할 때)
  if (process.env.LIVE_EVAL) { say('단계 확인: ' + JSON.stringify(await pg.evaluate(c => (0, eval)(`(async()=>{${c}})()`), process.env.LIVE_EVAL))); await pg.waitForTimeout(1500); fs.writeFileSync(F('state.json'), JSON.stringify(await pg.evaluate(() => window.__st))); say(`호출 ${use.n}회 · 환산 $${use.usd.toFixed(2)} · 페이지 오류 ${errs.length}`); return b.close() }
  if (!st0['projects/live/data/rfp']) { await pg.setInputFiles('#file', [{ name: '제안요청서.txt', mimeType: 'text/plain', buffer: Buffer.from(rfp) }]); await pg.waitForTimeout(1000) }
  if (!st0['projects/live/data/plan']?.plan?.figs) { await pg.click('#smStart'); await idle('준비'); await shot('1_확인') }
  if (await pg.$('#smGo')) { await pg.click('#smGo'); await pg.waitForTimeout(500) } else if (await pg.$('#smGoOn')) { await pg.click('#smGoOn'); await pg.waitForTimeout(500) }
  await idle('집필'); await pg.waitForTimeout(1000); await shot('2_받기');
  for (const m of ['body', 'summary']) { const s = `[data-smdl="${m}"]`; if (await pg.$(s)) { await pg.click(s).catch(() => { }); await pg.waitForTimeout(1500); const g = await pg.$('[data-dl]'); if (g) await g.click().catch(() => { }); await pg.waitForTimeout(1500) } }
  await pg.waitForTimeout(1000); fs.writeFileSync(F('state.json'), JSON.stringify(await pg.evaluate(() => window.__st))); say(`호출 ${use.n}회 · 출력 ${use.out.toLocaleString()}토큰 · 환산 $${use.usd.toFixed(2)} · 페이지 오류 ${errs.length}`); await b.close();
})();
