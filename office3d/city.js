// 오피스 주변 도시: 인스턴싱 건물·나무·도로·신호·다양한 차량·버스 정류장(신문+키워드 책). 호출 수를 줄이는 것이 목표.
import * as THREE from 'three';

const STOP = { x: 18, z: 11.3 };          // 버스 정류장 위치
const LANE = { east: 18.6, west: 15.4 };   // 차선 z (east=+x 진행)

/* ---------- 작은 도우미 ---------- */
const mulberry = (a) => () => { a |= 0; a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
const canvasTex = (w, h, draw, rep) => { const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'), w, h); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; if (rep) { t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(rep[0], rep[1]); } return t; };
const FONT = '"Malgun Gothic","Apple SD Gothic Neo",system-ui,sans-serif';

function wrapText(g, text, x, y, maxW, lh, maxLines) {
  const words = String(text).split(''); let line = '', n = 0;
  for (const ch of words) { const t = line + ch; if (g.measureText(t).width > maxW && line) { g.fillText(line, x, y + n * lh); line = ch; n++; if (n >= maxLines) return n; } else line = t; }
  if (line && n < maxLines) { g.fillText(line, x, y + n * lh); n++; }
  return n;
}

/* 키워드 아트(워드클라우드): 많이 나온 말일수록 크게 */
export function wordCloud(g, w, h, words, color) {
  g.fillStyle = '#fffdf7'; g.fillRect(0, 0, w, h);
  const base = new THREE.Color(color), occ = [];
  const max = Math.max(1, ...words.map(x => x.n)), min = Math.min(...words.map(x => x.n));
  const sorted = words.slice().sort((a, b) => b.n - a.n).slice(0, 26);
  sorted.forEach((wd, idx) => {
    const k = max === min ? .6 : (wd.n - min) / (max - min), fs = Math.round(15 + k * k * 44 + (1 - idx / sorted.length) * 6);
    g.font = `${idx < 3 ? 900 : 700} ${fs}px ${FONT}`; const tw = g.measureText(wd.w).width, th = fs * 1.05;
    const col = base.clone().offsetHSL((idx % 5 - 2) * .015, 0, -.12 + (idx % 3) * .08); g.fillStyle = '#' + col.getHexString();
    for (let a = 0, rr = 0; a < 900; a++) {
      const ang = a * .55, r2 = rr += .55; const cx = w / 2 + Math.cos(ang) * r2 * 1.5, cy = h / 2 + Math.sin(ang) * r2 * .9;
      const x0 = cx - tw / 2, y0 = cy - th / 2;
      if (x0 < 6 || y0 < 6 || x0 + tw > w - 6 || y0 + th > h - 6) continue;
      if (occ.some(b => x0 < b[2] && x0 + tw > b[0] && y0 < b[3] && y0 + th > b[1])) continue;
      g.textAlign = 'left'; g.textBaseline = 'top'; g.fillText(wd.w, x0, y0); occ.push([x0, y0, x0 + tw, y0 + th]); break;
    }
  });
}

export function buildCity(c) {
  const { world, std, box, night, day, rainy, snowy, season, Q, o } = c;
  const rnd = mulberry(20261219);
  const dyn = { cars: [], signals: [], books: [], disposables: [] };

  /* ===== 1. 도로 ===== */
  const asphalt = canvasTex(128, 128, (g, w, h) => { const r = mulberry(5); g.fillStyle = '#3b4048'; g.fillRect(0, 0, w, h); for (let i = 0; i < 800; i++) { g.fillStyle = `rgba(${r() > .5 ? '255,255,255' : '0,0,0'},${r() * .07})`; g.fillRect(r() * w, r() * h, 2, 2); } }, [60, 2]);
  const wet = rainy ? .35 : snowy ? .6 : 0;
  const roadMat = new THREE.MeshStandardMaterial({ map: asphalt, roughness: rainy ? .28 : .92, metalness: rainy ? .25 : 0, color: snowy ? '#9aa1ab' : '#ffffff' });
  const flat = (w, d, mat, x, y, z) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(w, d), mat); m.rotation.x = -Math.PI / 2; m.position.set(x, y, z); m.receiveShadow = true; world.add(m); return m; };
  // 뒷길(건물 뒤)
  flat(260, 6, roadMat, 0, -.27, -14);
  const dash = new THREE.MeshBasicMaterial({ color: '#f8e08a' });
  for (let x = -120; x < 120; x += 6) flat(2.6, .18, dash, x, -.265, -14);
  // 횡단보도(앞 큰길 신호 앞뒤)
  const zebra = canvasTex(64, 64, (g, w, h) => { g.fillStyle = 'rgba(0,0,0,0)'; g.clearRect(0, 0, w, h); g.fillStyle = '#f3f4f6'; for (let i = 0; i < 4; i++) g.fillRect(0, i * 16 + 2, w, 9); });
  [-9.2, 9.2].forEach(x => { const m = new THREE.MeshBasicMaterial({ map: zebra, transparent: true, opacity: .92 }); flat(2.2, 9, m, x, -.262, 17); });
  // 비 오는 날: 웅덩이(하늘빛 반사) — 앞 큰길 위에 얇은 판 14개, 빗방울 파문처럼 천천히 커졌다 작아진다
  const puddles = [];
  if (rainy) { const pt = canvasTex(64, 64, (g, w, h) => { const gr = g.createRadialGradient(32, 32, 2, 32, 32, 30); gr.addColorStop(0, 'rgba(190,215,255,.75)'); gr.addColorStop(.6, 'rgba(150,185,235,.38)'); gr.addColorStop(1, 'rgba(150,185,235,0)'); g.fillStyle = gr; g.fillRect(0, 0, w, h); });
    const pm = new THREE.MeshBasicMaterial({ map: pt, transparent: true, depthWrite: false }); const pr = mulberry(41);
    for (let i = 0; i < 14; i++) { const m = flat(1.6 + pr() * 2.2, .9 + pr() * 1.1, pm, -34 + pr() * 68, -.256, 13.2 + pr() * 7.6); m.userData.ph = pr() * 6.28; m.receiveShadow = false; puddles.push(m); } }
  // 점선 중앙선(앞 큰길)
  for (let x = -120; x < 120; x += 5) flat(2.2, .16, dash, x, -.262, 17);

  /* ===== 2. 건물(인스턴싱): 6가지 형태 × 재질 1개 ===== */
  const TYPES = [[8, 10, 8, 3], [7, 16, 7, 3], [10, 7, 9, 3.2], [6, 24, 6, 3], [12, 12, 8, 3.4], [9, 18, 9, 3]];
  const pal = ['#e9d8c4', '#cfd9e6', '#f0d4cf', '#d5e3d3', '#e8e2f0', '#f1e6bf', '#c8d6e2', '#e3d0bb'];
  const winTex = (tw, th, mask) => canvasTex(96, 96, (g, w, h) => {
    g.fillStyle = mask ? '#000' : '#f4f1ea'; g.fillRect(0, 0, w, h);
    g.fillStyle = mask ? '#fff' : '#7fa6c9'; g.fillRect(14, 16, 68, 52);
    if (!mask) { g.fillStyle = 'rgba(255,255,255,.35)'; g.fillRect(14, 16, 68, 14); g.fillStyle = 'rgba(0,0,0,.14)'; g.fillRect(0, 84, w, 12); }
  });
  const zonesBack = []; const rect = (x0, x1, z0, z1) => ({ x0, x1, z0, z1 });
  const keepOut = [rect(-24, 24, -8, 12), rect(-40, -22, -9, 9), rect(22, 41, -8, 15), rect(12, 28, -33, -19), rect(-120, 120, -17.5, -10.5), rect(-130, 130, 9, 30)];
  const hits = (x, z, hw, hd) => keepOut.some(k => x + hw > k.x0 && x - hw < k.x1 && z + hd > k.z0 && z - hd < k.z1);
  const spots = [];
  for (let row = 0; row < 4; row++) { let x = -96 + rnd() * 6; const zc = [-24, -40, -57, -74][row]; while (x < 96) { const ti = Math.floor(rnd() * TYPES.length), T = TYPES[ti], hw = T[0] / 2 + 1.2, hd = T[2] / 2; const z = zc + (rnd() - .5) * 5; if (!hits(x, z, hw, hd)) spots.push({ ti, x, z, rot: 0, ci: Math.floor(rnd() * pal.length) }); x += T[0] + 2.2 + rnd() * 4; } }
  // 양옆(길가) 건물
  [-1, 1].forEach(s => { let z = 8; for (let k = 0; k < 7; k++) { const ti = Math.floor(rnd() * TYPES.length), T = TYPES[ti]; const x = s * (50 + rnd() * 18); if (!hits(x, z - 12, T[0] / 2, T[2] / 2)) spots.push({ ti, x, z: z - 12 - k * 8, rot: s > 0 ? -Math.PI / 2 : Math.PI / 2, ci: Math.floor(rnd() * pal.length) }); z -= 3; } });
  const byType = TYPES.map(() => []); spots.forEach(s => byType[s.ti].push(s));
  const dummy = new THREE.Object3D(); const heights = [];
  TYPES.forEach((T, ti) => {
    const list = byType[ti]; if (!list.length) return;
    const g = new THREE.BoxGeometry(T[0], T[1], T[2]); g.translate(0, T[1] / 2, 0);
    const rep = [T[0] / T[3], T[1] / T[3]]; const map = winTex(), em = winTex(0, 0, 1); map.repeat.set(...rep); em.repeat.set(...rep); map.wrapS = map.wrapT = em.wrapS = em.wrapT = THREE.RepeatWrapping;
    const mat = new THREE.MeshStandardMaterial({ map, emissiveMap: em, emissive: '#ffd98a', emissiveIntensity: .02 + night * .55, roughness: .75, metalness: .05 });
    const im = new THREE.InstancedMesh(g, mat, list.length); im.castShadow = false; im.receiveShadow = Q > 0;
    list.forEach((s, k) => { dummy.position.set(s.x, 0, s.z); dummy.rotation.y = s.rot; dummy.updateMatrix(); im.setMatrixAt(k, dummy.matrix); im.setColorAt(k, new THREE.Color(pal[s.ci])); heights.push(T[1]); });
    world.add(im);
  });

  /* ===== 3. 나무(인스턴싱): 가로수·공원·뒷산 ===== */
  const treePts = [];
  for (let i = -8; i <= 8; i++) { const x = i * 8.2 + (i % 2) * 1.3; if (Math.abs(x) < 17 || Math.abs(x - STOP.x) < 4.5) continue; treePts.push([x, 11.3 + (i % 2) * .2, .85 + rnd() * .3]); }
  [-9.4, -18.8].forEach(zz => { for (let x = -98; x < 98; x += 9 + rnd() * 5) if (!(zz < -15 && x > 11 && x < 29) && !(zz > -12 && Math.abs(x) < 24)) treePts.push([x, zz, .9 + rnd() * .4]); });
  for (let k = 0; k < 36; k++) { const x = (rnd() - .5) * 190, z = -8 - rnd() * 60; if (!hits(x, z, 2, 2) && Math.abs(z + 14) > 4) treePts.push([x, z, 1 + rnd() * .7]); }
  [[-44, 3], [-47, -6], [44, -9], [46, 9]].forEach(([x, z]) => treePts.push([x, z, 1.2]));
  const foliage = { 봄: ['#f2b8cf', '#f7cddb', '#e79cba'], 여름: ['#58a94a', '#6cbc58', '#7fcb69'], 가을: ['#e8892f', '#d9a02b', '#c9582a'], 겨울: ['#e5edf4', '#d3dfe9', '#f3f7fa'] }[season] || ['#58a94a', '#6cbc58', '#7fcb69'];
  const N = treePts.length, trunk = new THREE.InstancedMesh(new THREE.CylinderGeometry(.14, .2, 1.6, 6), std('#7c5a3a', .9), N); trunk.castShadow = Q > 0;
  const crowns = foliage.map((col, k) => { const m = new THREE.InstancedMesh(new THREE.IcosahedronGeometry(1, 0), std(col, .85), N); m.castShadow = Q > 1 && k === 0; return m; });
  treePts.forEach(([x, z, s], k) => {
    dummy.rotation.set(0, k, 0); dummy.position.set(x, .8 * s, z); dummy.scale.set(s, s, s); dummy.updateMatrix(); trunk.setMatrixAt(k, dummy.matrix);
    [[1.5, 2.4], [1.15, 3.3], [.75, 4.1]].forEach(([r, y], j) => { dummy.position.set(x, y * s * .8, z); dummy.scale.setScalar(r * s); dummy.updateMatrix(); crowns[j].setMatrixAt(k, dummy.matrix); });
  });
  dummy.scale.set(1, 1, 1); world.add(trunk); crowns.forEach(m => world.add(m));

  /* ===== 4. 신호등 ===== */
  [-9.2, 9.2].forEach(x => {
    const p = new THREE.Group(); p.position.set(x + (x < 0 ? -1.6 : 1.6), 0, 12.2); world.add(p);
    box(.1, 4, .1, std('#475569', .5, .6), 0, 2, 0, p); box(.5, 1.3, .35, std('#111827', .6), 0, 4.1, 0, p, false);
    const lamps = ['#ef4444', '#facc15', '#22c55e'].map((col, k) => { const m = new THREE.MeshStandardMaterial({ color: '#222', emissive: col, emissiveIntensity: 0 }); const s = new THREE.Mesh(new THREE.SphereGeometry(.13, 10, 8), m); s.position.set(0, 4.55 - k * .4, .2); p.add(s); return m; });
    dyn.signals.push(lamps);
  });
  let phase = 'green'; const setSignal = (ph) => { phase = ph; dyn.signals.forEach(l => { l[0].emissiveIntensity = ph === 'red' ? 2.2 : .08; l[1].emissiveIntensity = ph === 'yellow' ? 2.2 : .08; l[2].emissiveIntensity = ph === 'green' ? 2.2 : .08; }); }; setSignal('green');

  /* ===== 5. 차량 ===== */
  const M = {}; const mat = (k, col, r = .4, m = .45) => M[k + col] || (M[k + col] = std(col, r, m));
  const glassM = std('#1b2a3a', .15, .7), tireM = std('#111827', .85), lightM = new THREE.MeshStandardMaterial({ color: '#fff', emissive: '#ffe9a8', emissiveIntensity: .1 + night * 2 });
  const wheels = (g, xs, zw, r = .3) => xs.forEach(x => [-zw, zw].forEach(z => { const w = new THREE.Mesh(new THREE.CylinderGeometry(r, r, .24, 10), tireM); w.rotation.x = Math.PI / 2; w.position.set(x, r, z); g.add(w); }));
  const headlights = (g, fx, y, z) => [-z, z].forEach(zz => { const l = new THREE.Mesh(new THREE.BoxGeometry(.06, .16, .3), lightM); l.position.set(fx, y, zz); g.add(l); });
  const KINDS = {
    sedan(col) { const g = new THREE.Group(); box(2.6, .7, 1.2, mat('b', col), 0, .55, 0, g); box(1.35, .55, 1.1, glassM, -.1, 1.1, 0, g); wheels(g, [-.9, .9], .56); headlights(g, 1.31, .62, .4); return { g, len: 2.8, v: 4.6 }; },
    taxi() { const g = new THREE.Group(); box(2.7, .7, 1.2, mat('b', '#facc15'), 0, .55, 0, g); box(1.35, .55, 1.1, glassM, -.1, 1.1, 0, g); box(.5, .18, .3, std('#fff', .4), -.1, 1.5, 0, g, false); wheels(g, [-.9, .9], .56); headlights(g, 1.36, .62, .4); return { g, len: 2.8, v: 5 }; },
    bus(col) { const g = new THREE.Group(); box(7.4, 2.5, 2.2, mat('b', col, .4, .3), 0, 1.6, 0, g); box(7.42, .9, 2.22, glassM, 0, 2.05, 0, g, false); box(7.42, .22, 2.22, mat('b', '#7c3aed', .4, .2), 0, 1.05, 0, g, false); box(.5, .5, 1.8, std('#e5e7eb', .5), 3.2, 3.0, 0, g, false); wheels(g, [-2.4, 2.4], 1.0, .45); headlights(g, 3.71, .95, .8); return { g, len: 7.6, v: 3.6, bus: 1 }; },
    truck(col) { const g = new THREE.Group(); box(1.7, 1.9, 2.1, mat('b', col), 2.1, 1.35, 0, g); box(.15, .7, 1.9, glassM, 2.95, 1.7, 0, g, false); box(4.2, 2.3, 2.2, mat('b', '#f8fafc', .6, .1), -.9, 1.7, 0, g); box(4.22, .4, 2.22, mat('b', '#00B3E3', .5, .1), -.9, 1.1, 0, g, false); wheels(g, [-2.3, -.4, 2.2], .95, .42); headlights(g, 3.0, .9, .7); return { g, len: 6.2, v: 3.8 }; },
    van(col) { const g = new THREE.Group(); box(3.6, 1.3, 1.6, mat('b', col), 0, .95, 0, g); box(1.2, .6, 1.62, glassM, 1.0, 1.35, 0, g, false); wheels(g, [-1.2, 1.2], .74); headlights(g, 1.81, .8, .55); return { g, len: 3.8, v: 4.2 }; },
  };
  const plan = [['bus', '#00B3E3', -1, 60], ['sedan', '#ef4444', 1, -60], ['truck', '#f59e0b', -1, 10], ['taxi', '', 1, -20], ['sedan', '#2563eb', -1, -30], ['van', '#8b5cf6', 1, 25], ['bus', '#22c55e', 1, 70], ['sedan', '#f8fafc', 1, 50], ['truck', '#ef4444', -1, -55], ['taxi', '', -1, 35], ['van', '#0ea5e9', -1, 80]];
  plan.forEach(([kind, col, dir, x], k) => {
    const K = KINDS[kind](col); const g = K.g; g.position.set(x, 0, dir > 0 ? LANE.east : LANE.west); g.rotation.y = dir > 0 ? 0 : Math.PI;
    g.traverse(n => { if (n.isMesh) n.castShadow = Q > 1; });
    g.userData = { dir, v0: K.v + (k % 3) * .5, v: K.v, len: K.len, bus: !!K.bus, dwell: 0, served: false }; world.add(g); dyn.cars.push(g);
  });

  /* ===== 6. 버스 정류장 ===== */
  const stop = new THREE.Group(); stop.position.set(STOP.x, 0, STOP.z); world.add(stop);
  const glassPane = std('#9ec9f0', .08, .7, { transparent: true, opacity: .35 });
  box(4.2, .14, 1.7, std('#1f2937', .5, .5), 0, 2.7, 0, stop); [-1.9, 1.9].forEach(x => box(.1, 2.7, .1, std('#475569', .4, .7), x, 1.35, -.65, stop));
  box(4, 2.2, .05, glassPane, 0, 1.4, -.7, stop, false); box(.05, 2.2, 1.3, glassPane, -2.0, 1.4, 0, stop, false);
  box(2.6, .1, .5, std('#7c5a3a', .7), 0, .55, -.35, stop); [-1.1, 1.1].forEach(x => box(.08, .5, .4, std('#475569', .5, .6), x, .27, -.35, stop));
  const lamp = new THREE.Mesh(new THREE.BoxGeometry(3.6, .06, .4), new THREE.MeshStandardMaterial({ color: '#fff', emissive: '#fff3c9', emissiveIntensity: .3 + night * 2.2 })); lamp.position.set(0, 2.6, 0); stop.add(lamp);
  const sign = new THREE.Mesh(new THREE.PlaneGeometry(1.1, 1.5), new THREE.MeshStandardMaterial({ map: canvasTex(128, 180, (g, w, h) => { g.fillStyle = '#1d4ed8'; g.fillRect(0, 0, w, h); g.fillStyle = '#fff'; g.beginPath(); g.arc(w / 2, 50, 30, 0, 7); g.fill(); g.fillStyle = '#1d4ed8'; g.font = `900 34px ${FONT}`; g.textAlign = 'center'; g.fillText('B', w / 2, 62); g.fillStyle = '#fff'; g.font = `800 20px ${FONT}`; g.fillText('비바샘 앞', w / 2, 110); g.font = `600 14px ${FONT}`; g.fillText('☂ 신문 · 책', w / 2, 140); }), emissive: '#fff', emissiveIntensity: night * .25, roughness: .6 }));
  sign.position.set(-2.7, 2.4, .2); stop.add(sign); box(.07, 3.2, .07, std('#94a3b8', .4, .8), -2.7, 1.6, .12, stop);

  // 신문 가판대: 텃밭 '오늘의 소식'
  const news = o.news || {};
  const paperTex = canvasTex(384, 512, (g, w, h) => {
    g.fillStyle = '#f7f3e8'; g.fillRect(0, 0, w, h); g.fillStyle = '#111827'; g.fillRect(0, 0, w, 74); g.fillStyle = '#fff'; g.font = `900 38px ${FONT}`; g.textAlign = 'center'; g.fillText('비바샘 일보', w / 2, 52);
    g.fillStyle = '#6b7280'; g.font = `600 17px ${FONT}`; g.fillText(`${news.date || ''} ${news.kicker ? '· ' + news.kicker : ''}`, w / 2, 100);
    g.fillStyle = '#e11d48'; g.fillRect(24, 112, 60, 6); g.fillStyle = '#111827'; g.textAlign = 'left'; g.font = `900 32px ${FONT}`; const n = wrapText(g, news.headline || '데이터 준비 중', 24, 160, w - 48, 40, 4);
    g.fillStyle = '#374151'; g.font = `500 18px ${FONT}`; wrapText(g, news.sub || news.lede || '', 24, 160 + n * 40 + 22, w - 48, 26, 5);
    g.fillStyle = '#9ca3af'; for (let i = 0; i < 4; i++) g.fillRect(24, 400 + i * 22, i % 2 ? w - 110 : w - 48, 6);
  });
  const stand = new THREE.Group(); stand.position.set(3.5, 0, .2); stop.add(stand);
  box(1.5, .9, .7, std('#b91c1c', .6), 0, .45, 0, stand); const paper = new THREE.Mesh(new THREE.PlaneGeometry(1.3, 1.7), new THREE.MeshStandardMaterial({ map: paperTex, roughness: .85, emissive: '#fff', emissiveMap: paperTex, emissiveIntensity: night * .18 })); paper.position.set(0, 1.78, .0); paper.rotation.x = -.12; stand.add(paper);
  box(1.4, .06, .06, std('#475569', .4, .7), 0, .92, .3, stand, false); [-.6, .6].forEach(x => box(.05, 1.6, .05, std('#475569', .4, .7), x, 1.7, -.05, stand, false));
  const label = new THREE.Mesh(new THREE.PlaneGeometry(1.4, .34), new THREE.MeshBasicMaterial({ map: canvasTex(280, 68, (g, w, h) => { g.fillStyle = '#b91c1c'; g.fillRect(0, 0, w, h); g.fillStyle = '#fff'; g.font = `800 36px ${FONT}`; g.textAlign = 'center'; g.fillText('📰 오늘의 소식', w / 2, 48); }) })); label.position.set(0, .5, .36); stand.add(label);

  // 키워드 책장: 방별 워드클라우드 책 5권
  const rack = new THREE.Group(); rack.position.set(-3.6, 0, .2); stop.add(rack);
  box(3.2, .12, .7, std('#7c5a3a', .7), 0, .5, 0, rack); box(3.2, .12, .7, std('#7c5a3a', .7), 0, 1.15, 0, rack); [-1.55, 1.55].forEach(x => box(.08, 1.9, .6, std('#7c5a3a', .7), x, .95, 0, rack));
  (o.keywords || []).slice(0, 5).forEach((K, k) => {
    const words = (K.words && K.words.length >= 4) ? K.words : [{ w: '데이터 준비 중', n: 1 }];
    const bt = canvasTex(256, 320, (g, w, h) => { wordCloud(g, w, h - 44, words, K.color); g.fillStyle = K.color; g.fillRect(0, h - 44, w, 44); g.fillStyle = '#fff'; g.font = `800 24px ${FONT}`; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(K.name, w / 2, h - 22); });
    const book = new THREE.Mesh(new THREE.PlaneGeometry(.58, .72), new THREE.MeshStandardMaterial({ map: bt, roughness: .8, emissive: '#fff', emissiveMap: bt, emissiveIntensity: night * .15 }));
    const row = k < 3 ? 0 : 1, col = k < 3 ? k : k - 3; book.position.set(-.95 + col * 1.0 + (row ? .5 : 0), row ? 1.58 : .93, .22); book.rotation.x = -.18; rack.add(book);
    box(.6, .74, .05, std(K.color, .6), book.position.x, book.position.y, .18, rack, false);
    dyn.books.push({ pos: new THREE.Vector3(STOP.x - 3.6 + book.position.x, book.position.y + .45 + (k % 2) * .55, STOP.z + .5), name: K.name, idx: k });
  });
  // 벤치 위 사람 + 승객
  const people = [{ x: -.6, z: -.25, k: 'sit', i: 3 }, { x: .6, z: -.25, k: 'sit', i: 5 }, { x: 1.6, z: .9, k: 'idle', i: 0 }];
  people.forEach(pp => { const g = new THREE.Group(); g.position.set(STOP.x + pp.x, pp.k === 'sit' ? .1 : 0, STOP.z + pp.z); g.rotation.y = pp.k === 'sit' ? Math.PI : Math.PI * .8; world.add(g); c.slots.push({ g, k: pp.k, i: pp.i }); });

  /* ===== 7. 매 프레임 ===== */
  let clock = 0;
  const update = (dt) => {
    if (puddles.length) { const tt = performance.now() / 1400; puddles.forEach(m => { const k = 1 + Math.sin(tt + m.userData.ph) * .06; m.scale.set(k, k, 1); }); }
    clock += dt; const cyc = clock % 20; const ph = cyc < 12 ? 'green' : cyc < 14 ? 'yellow' : 'red'; if (ph !== phase) setSignal(ph);
    const cars = dyn.cars;
    cars.forEach(a => {
      const u = a.userData; let target = u.v0;
      // 앞차와 간격 유지
      cars.forEach(b => { if (b === a || b.userData.dir !== u.dir) return; const gap = (b.position.x - a.position.x) * u.dir - (b.userData.len + u.len) / 2; if (gap > 0 && gap < 7) target = Math.min(target, b.userData.v * Math.max(0, (gap - 1.5) / 5.5)); });
      // 빨간불 정지선
      if (phase !== 'green') { const line = u.dir > 0 ? -11 : 11, d = (line - a.position.x) * u.dir - u.len / 2; if (d > -.5 && d < 7) target = Math.min(target, Math.max(0, d - .2) * 1.1); }
      // 버스 정류장 정차
      if (u.bus && u.dir < 0) { const d = a.position.x - (STOP.x + 1.6); if (u.dwell > 0) { u.dwell -= dt; target = 0; } else if (d > -.3 && d < 8 && !u.served) { target = Math.min(target, Math.max(.3, d * .7)); if (d < .4) { u.dwell = 4; u.served = true; } } if (a.position.x > STOP.x + 20) u.served = false; }
      u.v += (target - u.v) * Math.min(1, dt * 2.2); a.position.x += u.dir * u.v * dt;
      if (a.position.x > 80) a.position.x = -80; else if (a.position.x < -80) a.position.x = 80;
    });
  };
  return { update, stop: { pos: new THREE.Vector3(STOP.x, 3.0, STOP.z), paperPos: new THREE.Vector3(STOP.x + 3.5, 2.8, STOP.z + .4), cam: new THREE.Vector3(STOP.x - 2, 3.3, 24), target: new THREE.Vector3(STOP.x - .5, 1.5, STOP.z) }, books: dyn.books };
}
