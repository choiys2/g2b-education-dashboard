// 배경음: 외부 파일 없이 브라우저(WebAudio)가 즉석에서 만드는 짧은 반복곡 6종. 무료·무전송.
const IV = { M: [0, 4, 7], m: [0, 3, 7], '7': [0, 4, 7, 10], M7: [0, 4, 7, 11], m7: [0, 3, 7, 10] };
const PENT = [0, 2, 4, 7, 9];
const BLUES = [0, 3, 5, 6, 7, 10];   // 블루스 스케일(재즈 솔로 느낌)
export const TRACKS = [   // 오피스 배경음은 모두 재즈(사용자 지시 2026-12-19)
  { id: 'swing', name: '🎷 스윙 재즈', bpm: 124, root: 60, prog: [[2, 'm7'], [7, '7'], [0, 'M7'], [9, '7']], lead: 'triangle', drums: 'ride', bass: 4, comp: 1, mel: .5, swing: .3, scale: BLUES },
  { id: 'morning', name: '🌅 모닝 재즈 트리오', bpm: 112, root: 62, prog: [[0, 'M7'], [9, 'm7'], [2, 'm7'], [7, '7']], lead: 'sine', drums: 'ride', bass: 4, comp: 1, mel: .4, swing: .26, scale: PENT },
  { id: 'bossa', name: '☕ 보사노바 재즈 카페', bpm: 132, root: 57, prog: [[0, 'M7'], [2, 'm7'], [7, '7'], [0, 'M7']], lead: 'sine', drums: 'bossa', bass: 2, comp: 1, arp: 3, mel: .35, swing: .1 },
  { id: 'cool', name: '🌙 쿨 재즈 발라드', bpm: 66, root: 58, prog: [[0, 'M7'], [9, 'm7'], [2, 'm7'], [7, '7']], lead: 'sine', drums: 'brush', bass: 2, comp: 1, mel: .3, pad: 1, swing: .2, scale: BLUES },
  { id: 'lounge', name: '🍸 재즈 라운지', bpm: 90, root: 57, prog: [[0, 'm7'], [5, 'M7'], [3, 'M7'], [7, '7']], lead: 'triangle', drums: 'brush', bass: 4, comp: 1, mel: .35, swing: .22, pad: 1, scale: BLUES },
  { id: 'rain', name: '🌧️ 비 오는 날 재즈', bpm: 72, root: 57, prog: [[0, 'm7'], [5, '7'], [3, 'M7'], [7, 'm7']], lead: 'sine', drums: 'brush', bass: 2, comp: 1, arp: 1, mel: .25, pad: 1, rain: 1, swing: .2, scale: BLUES },
];
const hz = n => 440 * Math.pow(2, (n - 69) / 12);

let ctx = null, master = null, timer = null, cur = null, step = 0, nextT = 0, vol = .5, noiseBuf = null, rainNode = null;
try { const sv = parseFloat(localStorage.getItem('o3.vol')); if (sv >= 0 && sv <= 1) vol = sv; } catch (e) { /* 저장 불가 */ }
const rng = (s) => { let x = s; return () => (x = (x * 16807) % 2147483647) / 2147483647; };

function env(node, t, a, d, peak) { node.gain.setValueAtTime(0.0001, t); node.gain.exponentialRampToValueAtTime(Math.max(.0002, peak), t + a); node.gain.exponentialRampToValueAtTime(.0001, t + a + d); }
function tone(type, f, t, a, d, peak, lp) {
  const o = ctx.createOscillator(), g = ctx.createGain(); o.type = type; o.frequency.value = f; env(g, t, a, d, peak);
  let out = o; if (lp) { const fl = ctx.createBiquadFilter(); fl.type = 'lowpass'; fl.frequency.value = lp; o.connect(fl); out = fl; }
  out.connect(g); g.connect(master); o.start(t); o.stop(t + a + d + .05);
}
function noise(t, d, peak, hp, lp) {
  const s = ctx.createBufferSource(); s.buffer = noiseBuf; const g = ctx.createGain(); env(g, t, .002, d, peak);
  const f = ctx.createBiquadFilter(); f.type = hp ? 'highpass' : 'lowpass'; f.frequency.value = hp || lp; s.connect(f); f.connect(g); g.connect(master); s.start(t); s.stop(t + d + .05);
}
function kick(t, p = .5) { const o = ctx.createOscillator(), g = ctx.createGain(); o.frequency.setValueAtTime(140, t); o.frequency.exponentialRampToValueAtTime(45, t + .12); env(g, t, .003, .16, p); o.connect(g); g.connect(master); o.start(t); o.stop(t + .25); }

function playStep(T, s, t) {
  const bar = Math.floor(s / 16), k = s % 16, ch = T.prog[bar % T.prog.length], notes = IV[ch[1]].map(i => T.root + ch[0] + i), r = rng(bar * 131 + k * 17 + 7);
  const sw = (T.swing && k % 2) ? T.swing * 60 / T.bpm / 4 : 0; t += sw;
  // 드럼
  const dr = T.drums;
  if (dr === 'four') { if (k % 4 === 0) kick(t, .45); if (k % 8 === 4) noise(t, .12, .22, 1800); if (k % 2) noise(t, .03, .07, 7000); }
  else if (dr === 'bossa') { if ([0, 6, 8, 14].includes(k)) kick(t, .28); if ([2, 5, 8, 11, 14].includes(k)) noise(t, .025, .13, 4500); if (k % 2 === 0) noise(t, .02, .05, 8000); }
  else if (dr === 'lofi') { if ([0, 7, 10].includes(k)) kick(t, .4); if (k === 4 || k === 12) noise(t, .14, .18, 1500); if (k % 2) noise(t, .025, .06, 6500); }
  else if (dr === 'soft') { if (k === 0 || k === 8) kick(t, .22); if (k === 4 || k === 12) noise(t, .06, .09, 3000); if (k % 4 === 2) noise(t, .02, .05, 7500); }
  else if (dr === 'funk') { if ([0, 3, 10].includes(k)) kick(t, .42); if (k === 4 || k === 12) noise(t, .1, .24, 1700); noise(t, .02, k % 2 ? .08 : .05, 7000); }
  else if (dr === 'ride') { if ([0, 4, 6, 8, 12, 14].includes(k)) noise(t, .16, .06, 6500); if (k === 4 || k === 12) noise(t, .05, .05, 3500); if (k === 0) kick(t, .1); }
  else if (dr === 'brush') { if (k % 4 === 0) noise(t, .1, .05, 0, 2200); if (k === 8) kick(t, .12); }
  // 베이스
  const bn = T.root - 24 + ch[0];
  if (T.bass === 1 && (k === 0 || k === 6 || k === 10)) tone('triangle', hz(bn), t, .01, .28, .3, 500);
  if (T.bass === 2 && (k === 0 || k === 8 || k === 11)) tone('sine', hz(bn + (k === 11 ? 7 : 0)), t, .01, .34, .34, 400);
  if (T.bass === 4 && k % 4 === 0) { const q = [0, 2, 1, 3][(k / 4) | 0], nt = notes[q % notes.length] - 24 + (q === 3 ? -1 : 0); tone('triangle', hz(nt), t, .008, .3, .32, 520); }
  if (T.bass === 3 && [0, 3, 6, 8, 11, 14].includes(k)) tone('sawtooth', hz(bn + ([6, 14].includes(k) ? 12 : 0)), t, .005, .14, .22, 420);
  // 아르페지오·코드
  if (T.arp && k % T.arp === 0 && k % 2 === 0 && T.arp !== 0) { const n = notes[(k / 2) % notes.length] + 12; tone(T.lead, hz(n), t, .004, .2, .17, 2600); }
  if (T.arp === 0 && [2, 5, 7, 10, 13].includes(k)) { notes.slice(1).forEach(n => tone('square', hz(n + 12), t, .004, .07, .05, 1800)); }
  if (T.comp && (k === 6 || k === 14 || (k === 0 && !T.pad))) notes.forEach((n, i) => tone('triangle', hz(n + (i ? 0 : 12)), t, .006, .38, .06, 1900));
  if (T.pad && k === 0) notes.forEach(n => { tone('sawtooth', hz(n), t, .5, 60 / T.bpm * 3.4, .05, 900); });
  // 멜로디(펜타토닉, 마디마다 같은 패턴으로 반복)
  if (k % 2 === 0 && r() < T.mel) { const SC = T.scale || PENT, deg = SC[Math.floor(r() * SC.length)] + (r() < .35 ? 12 : 0); const n = T.root + 12 + deg; tone(T.lead === 'square' ? 'triangle' : T.lead, hz(n), t, .006, .3, .2, 3200); if (T.bell && r() < .5) tone('sine', hz(n + 12), t, .002, .5, .05); }
}

function tick() {
  if (!ctx || !cur) return; const sd = 60 / cur.bpm / 4;
  while (nextT < ctx.currentTime + .12) { playStep(cur, step, nextT); nextT += sd; step++; }
}

export const music = {
  tracks: TRACKS,
  get id() { return cur ? cur.id : null; },
  get volume() { return vol; },
  play(id, opt) {
    const T0 = TRACKS.find(x => x.id === id); if (!T0) return false; opt = opt || {};
    const T = Object.assign({}, T0, { bpm: T0.bpm * (opt.tempo || 1), rain: T0.rain || opt.rain, id: T0.id });   // 비 오는 날은 빗소리를 섞고, 마감 임박 날은 템포를 살짝 올린다
    const AC = window.AudioContext || window.webkitAudioContext; if (!AC) return false;
    if (!ctx) {
      ctx = new AC(); master = ctx.createGain(); master.gain.value = vol * .5; const comp = ctx.createDynamicsCompressor(); master.connect(comp); comp.connect(ctx.destination);
      noiseBuf = ctx.createBuffer(1, ctx.sampleRate * 1.2, ctx.sampleRate); const d = noiseBuf.getChannelData(0); for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
    }
    if (ctx.state === 'suspended') ctx.resume();
    this.stopRain(); cur = T; step = 0; nextT = ctx.currentTime + .08;
    if (T.rain) { const s = ctx.createBufferSource(); s.buffer = noiseBuf; s.loop = true; const f = ctx.createBiquadFilter(); f.type = 'bandpass'; f.frequency.value = 2400; f.Q.value = .4; const g = ctx.createGain(); g.gain.value = .18; s.connect(f); f.connect(g); g.connect(master); s.start(); rainNode = s; }
    clearInterval(timer); timer = setInterval(tick, 30); return true;
  },
  stopRain() { try { rainNode && rainNode.stop(); } catch (e) { /* 이미 멈춤 */ } rainNode = null; },
  stop() { clearInterval(timer); timer = null; cur = null; this.stopRain(); if (ctx && ctx.state === 'running') ctx.suspend(); },
  setVolume(v) { vol = Math.max(0, Math.min(1, v)); if (master) master.gain.value = vol * .5; try { localStorage.setItem('o3.vol', String(vol)); } catch (e) { /* 저장 불가 */ } },
};
document.addEventListener('visibilitychange', () => { if (!ctx || !cur) return; if (document.hidden) ctx.suspend(); else ctx.resume(); });
