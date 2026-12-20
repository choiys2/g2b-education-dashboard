/* 비바샘 인텔리전스 오피스 3D (three.js) — 낮의 오피스 빌딩 + 주변 거리, 1층 각 방으로 확대.
   외부 자료·네트워크를 쓰지 않는다. 화면 글자는 모두 textContent 로만 넣는다(이스케이프 불필요). 빌드: office3d/build.sh */
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { music } from './music.js';
import { ShaderPass } from 'three/addons/postprocessing/ShaderPass.js';
import { buildCity } from './city.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { clone as skClone } from 'three/addons/utils/SkeletonUtils.js';
import c1 from './assets/crowd_spectator_man_navy_suit_tie.glb';
import c2 from './assets/crowd_spectator_old_woman_navy_blazer.glb';
import c3 from './assets/crowd_spectator_woman_purple_jacket.glb';
import c4 from './assets/crowd_spectator_man_white_polo.glb';
import c5 from './assets/crowd_worker_man_light_blue_shirt.glb';
import c6 from './assets/crowd_spectator_woman_pink_tshirt.glb';

// 캐릭터(CC0): 한 번만 읽어 모든 장면이 공유. 실패하면 기본 도형 사람이 그대로 남는다.
let charsP = null;
function loadChars() {
  if (charsP) return charsP;
  const ld = new GLTFLoader();
  charsP = Promise.all([c1, c2, c3, c4, c5, c6].map(b => new Promise((ok, no) => { const ab = b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength); ld.parse(ab, '', ok, no); }))).catch(() => null);
  return charsP;
}

const RW = 5.8, RD = 8, RH = 4;                 // 방 너비·깊이·높이
const STATE = { '정상': '#22c55e', '없음': '#94a3b8' };
const stColor = s => STATE[s] || '#f59e0b';
let styleOn = false;

function css() {
  if (styleOn) return; styleOn = true;
  const s = document.createElement('style');
  s.textContent = `.o3{position:relative;width:100%;aspect-ratio:16/9;min-height:340px;max-height:78vh;border-radius:14px;overflow:hidden;background:#cfe6f7;touch-action:pan-y;}
.o3 canvas{display:block;width:100%;height:100%;outline:none;}
.o3-ui{position:absolute;inset:0;pointer-events:none;overflow:hidden;}
.o3-lab[hidden],.o3-bar>*[hidden]{display:none!important;}
.o3-lab{position:absolute;left:0;top:0;transform:translate(-50%,-100%);pointer-events:auto;appearance:none;border:0;cursor:pointer;font:inherit;font-size:12.5px;font-weight:700;color:#0f172a;background:rgba(255,255,255,.92);padding:6px 11px;border-radius:999px;box-shadow:0 2px 10px rgba(15,23,42,.22);white-space:nowrap;min-height:32px;display:flex;gap:6px;align-items:center;will-change:transform;}
.o3-lab i{width:9px;height:9px;border-radius:50%;display:inline-block;}
.o3-lab:hover,.o3-lab:focus-visible{background:#fff;outline:2px solid var(--accent,#2563eb);}
.o3-lab small{font-weight:600;opacity:.7;}
.o3-npc{background:rgba(15,23,42,.82);color:#fff;font-weight:600;}
.o3-npc:hover,.o3-npc:focus-visible{background:#0f172a;}
.o3-bar{position:absolute;left:10px;top:10px;display:flex;gap:6px;flex-wrap:wrap;pointer-events:none;}
.o3-bar>*{pointer-events:auto;appearance:none;border:0;font:inherit;font-size:12.5px;font-weight:700;padding:7px 12px;border-radius:999px;background:rgba(255,255,255,.92);color:#0f172a;box-shadow:0 2px 10px rgba(15,23,42,.2);cursor:pointer;min-height:34px;}
.o3-bar .o3-t{background:#0f172a;color:#fff;cursor:default;}
.o3-hint{position:absolute;right:10px;bottom:8px;font-size:11.5px;color:#0f172a;background:rgba(255,255,255,.78);padding:4px 9px;border-radius:999px;pointer-events:none;}
.o3-list{display:flex;gap:6px;flex-wrap:wrap;margin:8px 0 0;}.o3-cs{display:none;}.o3-one{position:absolute;left:50%;top:10px;transform:translateX(-50%);max-width:min(78%,640px);font-size:12px;font-weight:700;color:#fff;background:rgba(15,23,42,.82);padding:6px 14px;border-radius:999px;pointer-events:none;text-align:center;line-height:1.35;}.o3-one[hidden]{display:none;}
.o3-sr{margin:8px 0 0;position:relative;}.o3-sr input{width:100%;box-sizing:border-box;font:inherit;font-size:13px;padding:8px 12px;border-radius:999px;border:1px solid rgba(127,127,127,.4);background:rgba(127,127,127,.1);color:inherit;}.o3-sr ul{list-style:none;margin:4px 0 0;padding:4px;border-radius:12px;border:1px solid rgba(127,127,127,.35);background:Canvas;color:CanvasText;position:absolute;left:0;right:0;z-index:5;max-height:240px;overflow:auto;}.o3-sr li button{appearance:none;border:0;background:transparent;color:inherit;font:inherit;font-size:13px;text-align:left;width:100%;padding:7px 10px;border-radius:8px;cursor:pointer;}.o3-sr li button:hover{background:rgba(37,99,235,.14);}.o3-sr em{font-style:normal;opacity:.6;font-size:11.5px;margin-left:6px;}.o3-bdg{margin-left:8px;}
.o3-tip{position:absolute;pointer-events:none;z-index:4;min-width:150px;max-width:230px;background:rgba(15,23,42,.94);color:#fff;border-radius:12px;padding:8px 12px;font-size:12px;line-height:1.45;box-shadow:0 6px 20px rgba(0,0,0,.35);}.o3-tip b{display:block;font-size:18px;margin:2px 0;}.o3-tip[hidden]{display:none;}
.o3-toast{position:absolute;left:50%;bottom:46px;transform:translateX(-50%);background:#0f172a;color:#fff;font-size:13px;font-weight:700;padding:8px 16px;border-radius:999px;box-shadow:0 6px 20px rgba(0,0,0,.4);pointer-events:none;z-index:6;}
.o3-dock{position:absolute;right:0;top:50%;z-index:8;display:flex;align-items:center;pointer-events:none;transform:translate(var(--dx,230px),-50%);transition:transform .28s cubic-bezier(.2,.8,.2,1);}
.o3-dock.open{--dx:0px;}.o3-dk-t{pointer-events:auto;appearance:none;border:0;font:inherit;cursor:pointer;background:rgba(15,23,42,.88);color:#fff;border-radius:12px 0 0 12px;padding:14px 8px;min-width:34px;min-height:64px;font-size:12px;font-weight:800;line-height:1.25;box-shadow:-2px 2px 10px rgba(15,23,42,.3);position:relative;}
.o3-dk-t i{position:absolute;top:4px;left:4px;font-style:normal;background:#ef4444;color:#fff;border-radius:999px;font-size:10px;min-width:16px;height:16px;line-height:16px;text-align:center;}
.o3-dk-p{pointer-events:auto;width:222px;box-sizing:border-box;max-height:min(70vh,380px);overflow:auto;background:rgba(255,255,255,.97);color:#0f172a;border-radius:0 0 0 14px;padding:10px;display:flex;flex-direction:column;gap:8px;box-shadow:-4px 4px 18px rgba(15,23,42,.3);}
.o3-dock:not(.open) .o3-dk-p{visibility:hidden;transition:visibility 0s .28s;}
.o3-dk-p .o3-mu,.o3-dk-p .o3-snp{position:static!important;display:block!important;margin:0!important;}.o3-dk-p .o3-mup{margin:6px 0 0!important;box-shadow:none;border:1px solid #e2e8f0;min-width:0;}.o3-dk-p .o3-mub,.o3-dk-p .o3-snp{width:100%;box-sizing:border-box;text-align:left;background:#f1f5f9;box-shadow:none;}
.o3-dk-h{font-size:11px;font-weight:800;color:#64748b;margin:2px 2px 0;}.o3-dk-a{appearance:none;border:0;font:inherit;font-size:12.5px;text-align:left;padding:8px 10px;border-radius:10px;background:#fee2e2;color:#7f1d1d;cursor:pointer;font-weight:700;min-height:36px;}
.o3-bl{display:none!important;}
@media (max-width:640px){.o3-dock{top:auto;bottom:8px;transform:translate(var(--dx,230px),0);}.o3-dk-t{min-height:48px;border-radius:12px 0 0 12px;}.o3-dk-p{border-radius:12px 0 0 12px;max-height:60vh;}}
.o3-snp{position:absolute;right:10px;top:56px;appearance:none;border:0;font:inherit;font-size:12.5px;font-weight:700;padding:7px 12px;border-radius:999px;background:rgba(255,255,255,.92);color:#0f172a;box-shadow:0 2px 10px rgba(15,23,42,.2);cursor:pointer;min-height:34px;z-index:3;}
.o3-cc{position:absolute;left:50%;bottom:12px;transform:translateX(-50%);width:min(92%,420px);background:rgba(255,255,255,.97);color:#0f172a;border-radius:16px;padding:12px 14px;box-shadow:0 10px 32px rgba(15,23,42,.4);z-index:7;font-size:13px;}.o3-cc[hidden]{display:none;}.o3-cc p{margin:0 0 8px;font-weight:700;}.o3-cc button{appearance:none;display:block;width:100%;text-align:left;border:1px solid #cbd5e1;background:#f8fafc;border-radius:10px;padding:8px 10px;margin:5px 0 0;font:inherit;font-size:12.5px;cursor:pointer;color:#0f172a;}.o3-cc button:hover{background:#e0f2fe;}.o3-cc .o3-ccx{position:absolute;right:8px;top:6px;width:auto;border:0;background:transparent;font-size:15px;}.o3-bl{position:absolute;left:0;top:0;pointer-events:auto;appearance:none;border:0;cursor:pointer;font:inherit;font-size:12px;font-weight:800;color:#fff;background:#dc2626;padding:4px 10px;border-radius:999px;box-shadow:0 3px 12px rgba(220,38,38,.45);animation:o3bob 1.6s ease-in-out infinite;}@keyframes o3bob{50%{margin-top:-5px;}}.o3-bl[hidden]{display:none!important;}
.o3-list button{appearance:none;border:1px solid rgba(127,127,127,.4);background:rgba(127,127,127,.12);color:inherit;font:inherit;font-size:12.5px;padding:6px 12px;border-radius:999px;cursor:pointer;min-height:36px;}
.o3-mu{position:absolute;right:10px;top:10px;pointer-events:auto;z-index:3;}
.o3-mub{appearance:none;border:0;font:inherit;font-size:12.5px;font-weight:700;padding:7px 12px;border-radius:999px;background:rgba(255,255,255,.92);color:#0f172a;box-shadow:0 2px 10px rgba(15,23,42,.2);cursor:pointer;min-height:34px;max-width:200px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}
.o3-mup{margin-top:6px;background:rgba(255,255,255,.96);border-radius:14px;box-shadow:0 6px 24px rgba(15,23,42,.28);padding:8px;display:flex;flex-direction:column;gap:4px;min-width:210px;}
.o3-mup[hidden]{display:none;}
.o3-mut{font-size:11px;font-weight:800;color:#64748b;padding:2px 6px;}
.o3-mup button{appearance:none;border:0;font:inherit;font-size:12.5px;text-align:left;padding:8px 10px;border-radius:10px;background:transparent;color:#0f172a;cursor:pointer;min-height:36px;}
.o3-mup button:hover,.o3-mup button.on{background:#e0f2fe;font-weight:800;}
.o3-mup em{font-style:normal;font-size:10.5px;color:#fff;background:#00B3E3;border-radius:999px;padding:1px 7px;margin-left:4px;}
.o3-muv{display:flex;gap:8px;align-items:center;padding:4px 8px;}.o3-muv input{flex:1;}
@media (pointer:coarse){.o3-lab,.o3-bar>*,.o3-list button{min-height:44px;}}
@media (max-width:640px){.o3-snp{top:auto;bottom:8px;right:10px;}.o3-bl:nth-of-type(n+3){display:none!important;}.o3-bl{font-size:11px;padding:3px 8px;max-width:62%;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;}.o3{aspect-ratio:auto;height:min(66vh,540px);min-height:380px;}
.o3-lab{font-size:11px;padding:3px 8px;}.o3-lab small{display:none;}
.o3-list{flex-wrap:nowrap;overflow-x:auto;scroll-snap-type:x mandatory;-webkit-overflow-scrolling:touch;padding-bottom:4px;}.o3-list button{flex:0 0 64%;scroll-snap-align:start;text-align:left;border-radius:14px;padding:10px 12px;border-left:4px solid var(--rc,#2563eb);}.o3-list b{display:block;font-size:13.5px;}.o3-cs{display:block!important;font-size:11.5px;opacity:.75;margin-top:2px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}
.o3-hint{display:none;}
.o3-bar{right:10px;}.o3-bar .o3-t{max-width:calc(100% - 4px);overflow:hidden;text-overflow:ellipsis;white-space:nowrap;}
.o3-mu{top:auto;bottom:8px;left:10px;right:auto;display:flex;flex-direction:column-reverse;}.o3-mup{margin:0 0 6px;}}
@media (prefers-reduced-motion:reduce){.o3-lab{transition:none;}}`;
  document.head.appendChild(s);
}

/* ---------- 작은 도우미 ---------- */
const ease = t => (t < .5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);
const tex = (w, h, draw, rep) => { const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'), w, h);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; if (rep) { t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(rep[0], rep[1]); } return t; };
const std = (c, r = .8, m = 0, extra) => new THREE.MeshStandardMaterial(Object.assign({ color: c, roughness: r, metalness: m }, extra));
const box = (w, h, d, mat, x, y, z, par, shadow = true) => { const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), mat); m.position.set(x, y, z); m.castShadow = shadow; m.receiveShadow = true; par && par.add(m); return m; };
const rng = (s => () => (s = (s * 9301 + 49297) % 233280) / 233280)(11);

function groundTextures() {
  const grass = tex(256, 256, (g, w, h) => { g.fillStyle = '#9fd18a'; g.fillRect(0, 0, w, h); for (let i = 0; i < 1400; i++) { g.fillStyle = `rgba(${90 + rng() * 40 | 0},${170 + rng() * 40 | 0},${90 + rng() * 30 | 0},.35)`; g.fillRect(rng() * w, rng() * h, 2, 2 + rng() * 3); } }, [26, 18]);
  const road = tex(256, 256, (g, w, h) => { g.fillStyle = '#4b5563'; g.fillRect(0, 0, w, h); for (let i = 0; i < 900; i++) { g.fillStyle = `rgba(255,255,255,${rng() * .05})`; g.fillRect(rng() * w, rng() * h, 2, 2); } g.fillStyle = '#e5e7eb'; g.fillRect(0, h / 2 - 3, w * .5, 6); }, [30, 1]);
  const walk = tex(128, 128, (g, w, h) => { g.fillStyle = '#d6d3cd'; g.fillRect(0, 0, w, h); g.strokeStyle = 'rgba(0,0,0,.12)'; g.lineWidth = 2; g.strokeRect(0, 0, w, h); }, [60, 2]);
  return { grass, road, walk };
}

function woodTex() { return tex(256, 128, (g, w, h) => { g.fillStyle = '#d9c3a1'; g.fillRect(0, 0, w, h); for (let i = 0; i < 70; i++) { g.strokeStyle = `rgba(120,85,50,${.05 + (i % 5) * .02})`; g.lineWidth = 1 + (i % 3) * .6; const y = (i * 37) % h; g.beginPath(); g.moveTo(0, y); g.bezierCurveTo(w * .3, y + (i % 7) - 3, w * .6, y - (i % 5) + 2, w, y + (i % 4) - 1); g.stroke(); } }); }
function tileTex() { return tex(256, 256, (g, w, h) => { g.fillStyle = '#ffffff'; g.fillRect(0, 0, w, h); g.strokeStyle = 'rgba(15,23,42,.10)'; g.lineWidth = 2; for (let i = 0; i <= 4; i++) { g.beginPath(); g.moveTo(i * w / 4, 0); g.lineTo(i * w / 4, h); g.moveTo(0, i * h / 4); g.lineTo(w, i * h / 4); g.stroke(); } for (let i = 0; i < 400; i++) { g.fillStyle = `rgba(15,23,42,${Math.random() * .035})`; g.fillRect(Math.random() * w, Math.random() * h, 3, 3); } }, [2, 3]); }

/* 가구 세트(Tripo 갤러리의 오피스 구성 — 원형 회의 테이블·긴 우드 데스크·인체공학 의자·가죽 소파·제도 테이블·서류장 — 을 참고해 직접 모델링) */
function chairE(par, x, z, ry, c = '#1f2937') {
  const g = new THREE.Group(); g.position.set(x, 0, z); g.rotation.y = ry; par.add(g);
  box(.5, .09, .48, std(c, .6), 0, .5, 0, g); box(.46, .52, .07, std(c, .6), 0, .82, -.23, g); box(.06, .3, .06, std('#94a3b8', .3, .9), 0, .3, 0, g);
  box(.52, .04, .06, std('#94a3b8', .3, .9), 0, .12, 0, g); box(.06, .04, .52, std('#94a3b8', .3, .9), 0, .12, 0, g);
  [[-.26, 0], [.26, 0], [0, -.26], [0, .26]].forEach(([a, b]) => { const w = new THREE.Mesh(new THREE.SphereGeometry(.04, 8, 6), std('#0f172a', .8)); w.position.set(a, .08, b); g.add(w); });
  return g;
}
function roundTable(par, x, z, col) {
  const g = new THREE.Group(); g.position.set(x, 0, z); par.add(g);
  const top = new THREE.Mesh(new THREE.CylinderGeometry(.8, .8, .07, 32), new THREE.MeshStandardMaterial({ map: woodTex(), roughness: .4, metalness: .05 })); top.position.y = .76; top.castShadow = top.receiveShadow = true; g.add(top);
  const ped = new THREE.Mesh(new THREE.CylinderGeometry(.08, .2, .72, 16), std('#334155', .4, .6)); ped.position.y = .38; ped.castShadow = true; g.add(ped);
  for (let k = 0; k < 4; k++) { const a = k * Math.PI / 2 + .4; chairE(g, Math.sin(a) * 1.15, Math.cos(a) * 1.15, a + Math.PI, col); }
  box(.5, .01, .35, std('#f8fafc', .6), .1, .8, .05, g, false);
  return g;
}
function sofa(par, x, z, ry, c = '#7c5a3a') {
  const g = new THREE.Group(); g.position.set(x, 0, z); g.rotation.y = ry; par.add(g); const m = std(c, .75);
  box(1.9, .3, .8, m, 0, .32, 0, g); box(1.9, .5, .2, m, 0, .7, -.32, g); [-1, 1].forEach(s => box(.2, .5, .8, m, s * .85, .5, 0, g));
  [-.45, .45].forEach(s => box(.8, .14, .62, std(c, .6), s, .52, .05, g)); [-.7, .7].forEach(s => box(.06, .12, .06, std('#111827', .5), s, .06, .3, g));
  return g;
}
function drafting(par, x, z, ry = 0) {
  const g = new THREE.Group(); g.position.set(x, 0, z); g.rotation.y = ry; par.add(g);
  const top = box(1.4, .05, .9, std('#e2e8f0', .5), 0, .95, 0, g); top.rotation.x = -.25;
  [-.6, .6].forEach(s => box(.05, .95, .05, std('#475569', .4, .7), s, .48, .3, g)); [-.6, .6].forEach(s => box(.05, .7, .05, std('#475569', .4, .7), s, .35, -.3, g));
  box(.5, .01, .35, std('#fde68a', .8), -.3, 1.0, -.02, g, false).rotation.x = -.25;
  return g;
}
function cabinet(par, x, z, w = 1.6, ry = 0) {
  const g = new THREE.Group(); g.position.set(x, 0, z); g.rotation.y = ry; par.add(g);
  box(w, .9, .45, std('#cbd5e1', .5, .3), 0, .5, 0, g); for (let k = 0; k < Math.floor(w / .4); k++) box(.3, .02, .02, std('#475569', .4, .8), -w / 2 + .25 + k * .4, .75, .24, g, false);
  box(w + .04, .04, .49, std('#e2e8f0', .5), 0, .97, 0, g);
  return g;
}
function art(par, x, y, z, ry, w, h, c) {
  const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ map: tex(160, 100, (g, W, H) => { g.fillStyle = '#f8fafc'; g.fillRect(0, 0, W, H); g.fillStyle = c; g.fillRect(14, 62, 26, 28); g.fillStyle = '#041A72'; g.fillRect(48, 36, 26, 54); g.fillStyle = '#00B3E3'; g.fillRect(82, 18, 26, 72); g.fillStyle = '#fbbf24'; g.fillRect(116, 48, 26, 42); }) }));
  m.position.set(x, y, z); m.rotation.y = ry; par.add(m);
  const f = box(w + .08, h + .08, .04, std('#1f2937', .5), 0, 0, -.025, m, false);
  return m;
}
function pendant(par, x, z, c) {
  const g = new THREE.Group(); g.position.set(x, 0, z); par.add(g);
  box(.01, .8, .01, std('#475569', .4), 0, RH - .5, 0, g, false);
  const sh = new THREE.Mesh(new THREE.CylinderGeometry(.12, .3, .22, 20, 1, true), new THREE.MeshStandardMaterial({ color: c, side: THREE.DoubleSide, emissive: c, emissiveIntensity: .35, roughness: .5 })); sh.position.y = RH - 1.0; g.add(sh);
  const bulb = new THREE.Mesh(new THREE.SphereGeometry(.08, 10, 8), new THREE.MeshBasicMaterial({ color: '#fff4cf' })); bulb.position.y = RH - 1.05; g.add(bulb);
}
function rugTex(c) { return tex(256, 256, (g, w, h) => { g.fillStyle = c; g.fillRect(0, 0, w, h); g.strokeStyle = 'rgba(255,255,255,.55)'; g.lineWidth = 6; g.strokeRect(14, 14, w - 28, h - 28); g.lineWidth = 2; g.strokeRect(30, 30, w - 60, h - 60); g.fillStyle = 'rgba(255,255,255,.12)'; for (let i = 0; i < 6; i++) for (let j = 0; j < 6; j++) if ((i + j) % 2 === 0) g.fillRect(44 + i * 28, 44 + j * 28, 28, 28); }); }

/* 방마다 다른 분위기: 바닥·뒷벽 질감과 책상 배치 */
const rnd = (s) => { let x = s * 9301 + 49297; return () => (x = (x * 9301 + 49297) % 233280) / 233280; };
function floorTex(kind) {
  if (kind === 0) return tex(256, 256, (g, w, h) => { g.fillStyle = '#f4f7fb'; g.fillRect(0, 0, w, h); g.strokeStyle = 'rgba(30,64,175,.16)'; g.lineWidth = 2; for (let i = 0; i <= 4; i++) { g.beginPath(); g.moveTo(i * w / 4, 0); g.lineTo(i * w / 4, h); g.moveTo(0, i * h / 4); g.lineTo(w, i * h / 4); g.stroke(); } }, [2, 3]);
  if (kind === 1) return tex(256, 256, (g, w, h) => { const r = rnd(3); for (let j = 0; j < 8; j++) { for (let i = 0; i < 3; i++) { g.fillStyle = `hsl(${30 + r() * 8},${48 + r() * 10}%,${70 + r() * 10}%)`; g.fillRect(i * w / 2 + (j % 2) * w / 4 - w / 4, j * h / 8, w / 2, h / 8); } } g.strokeStyle = 'rgba(90,60,30,.35)'; g.lineWidth = 2; for (let j = 0; j <= 8; j++) { g.beginPath(); g.moveTo(0, j * h / 8); g.lineTo(w, j * h / 8); g.stroke(); } }, [2, 3]);
  if (kind === 2) return tex(128, 128, (g, w, h) => { const r = rnd(5); g.fillStyle = '#3b4658'; g.fillRect(0, 0, w, h); for (let i = 0; i < 1400; i++) { g.fillStyle = `rgba(${r() > .5 ? '255,255,255' : '0,0,0'},${r() * .08})`; g.fillRect(r() * w, r() * h, 2, 2); } }, [3, 4]);
  if (kind === 3) return tex(256, 256, (g, w, h) => { const r = rnd(7); g.fillStyle = '#b9bec6'; g.fillRect(0, 0, w, h); for (let i = 0; i < 900; i++) { g.fillStyle = `rgba(${r() > .5 ? '255,255,255' : '40,45,55'},${r() * .06})`; g.fillRect(r() * w, r() * h, 6, 6); } g.strokeStyle = 'rgba(30,35,45,.35)'; g.lineWidth = 3; g.strokeRect(0, 0, w, h); }, [2, 3]);
  return tex(256, 256, (g, w, h) => { const r = rnd(9); const s = 32; for (let y = 0; y < h; y += s) for (let x = 0; x < w; x += s) { g.save(); g.translate(x + s / 2, y + s / 2); g.rotate(((x / s + y / s) % 2 ? 1 : -1) * Math.PI / 4); g.fillStyle = `hsl(${24 + r() * 8},${46 + r() * 10}%,${42 + r() * 10}%)`; g.fillRect(-s * .72, -s * .2, s * 1.44, s * .4); g.restore(); } }, [2, 3]);
}
function wallTex(kind) {
  return tex(512, 256, (g, w, h) => {
    const r = rnd(kind + 11);
    if (kind === 0) { g.fillStyle = '#dbe8f5'; g.fillRect(0, 0, w, h); g.fillStyle = 'rgba(30,64,175,.16)'; for (let i = 0; i < 260; i++) g.fillRect(((i * 53) % w), ((i * 29) % h), 4, 4); g.strokeStyle = 'rgba(30,64,175,.18)'; for (let i = 0; i < 9; i++) { g.beginPath(); g.moveTo(0, i * h / 8); g.lineTo(w, i * h / 8); g.stroke(); } }
    else if (kind === 1) { g.fillStyle = '#c9a373'; g.fillRect(0, 0, w, h); for (let x = 0; x < w; x += 22) { g.fillStyle = `hsl(${30 + r() * 6},${44 + r() * 10}%,${52 + r() * 14}%)`; g.fillRect(x, 0, 18, h); } }
    else if (kind === 2) { g.fillStyle = '#134e4a'; g.fillRect(0, 0, w, h); g.fillStyle = 'rgba(255,255,255,.07)'; for (let y = 0; y < h; y += 16) for (let x = (y / 16 % 2) * 20; x < w; x += 40) g.fillRect(x, y, 38, 14); }
    else if (kind === 3) { g.fillStyle = '#9aa1ab'; g.fillRect(0, 0, w, h); for (let i = 0; i < 1100; i++) { g.fillStyle = `rgba(${r() > .5 ? '255,255,255' : '30,34,44'},${r() * .08})`; g.fillRect(r() * w, r() * h, 5, 5); } g.fillStyle = '#f59e0b'; g.fillRect(0, h - 22, w, 6); }
    else { g.fillStyle = '#f4efe6'; g.fillRect(0, 0, w, h); for (let i = 0; i < 80; i++) { const x = r() * w, y = r() * h; g.fillStyle = `hsl(${105 + r() * 30},${45 + r() * 15}%,${34 + r() * 18}%)`; g.beginPath(); g.ellipse(x, y, 14 + r() * 14, 8 + r() * 8, r() * 3, 0, 7); g.fill(); } }
  });
}
/* 책상 자리: x, z, 회전. 0 격자 / 1 마주 보는 롱테이블 / 2 원형 팟 / 3 어긋난 대각 / 4 ㄷ자 */
function seat(i, k) {
  const L = i % 5;
  if (L === 0) return { x: (k % 3 - 1) * 1.75, z: Math.floor(k / 3) ? 1.7 : -.9, ry: 0 };
  if (L === 1) { const c = k % 2, row = Math.floor(k / 2); return { x: c ? 1.4 : -1.4, z: -2.3 + row * 1.25, ry: c ? -Math.PI / 2 : Math.PI / 2 }; }
  if (L === 2) { const a = k * Math.PI / 4 + .2; return { x: Math.sin(a) * 1.95, z: .1 + Math.cos(a) * 1.75, ry: a + Math.PI }; }
  if (L === 3) { const c = k % 2, row = Math.floor(k / 2); return { x: c ? 1.55 : -1.55, z: -2.3 + row * 1.5 + (c ? .55 : 0), ry: c ? -.35 : .35 }; }
  if (k < 3) return { x: -2.0, z: -1.6 + k * 1.3, ry: Math.PI / 2 };
  if (k < 6) return { x: 2.0, z: -1.6 + (k - 3) * 1.3, ry: -Math.PI / 2 };
  return { x: k === 6 ? -.9 : .9, z: -2.7, ry: 0 };
}

/* 창밖 풍경: 오늘 날씨·시간 반영(맑음/흐림/비/눈, 낮·노을·밤) + 기온 표시 */
function skyTex(s) {
  return tex(200, 420, (g, w, h) => {
    const { cond, day, night, wx } = s, rain = /비|소나기/.test(cond), snow = /눈/.test(cond), cl = /흐|구름|안개/.test(cond);
    const top = night > .6 ? '#0b1430' : rain ? '#5b6b7e' : (snow || cl) ? '#9aa6b4' : day < .5 ? '#f2a56b' : '#58a8ee', bot = night > .6 ? '#1c2a55' : rain ? '#8696a8' : (snow || cl) ? '#c8d0da' : day < .5 ? '#ffd9a8' : '#cfe8fb';
    const gr = g.createLinearGradient(0, 0, 0, h * .8); gr.addColorStop(0, top); gr.addColorStop(1, bot); g.fillStyle = gr; g.fillRect(0, 0, w, h);
    const r = rnd(4);
    if (night > .6) { for (let i = 0; i < 40; i++) { g.fillStyle = `rgba(255,255,255,${.4 + r() * .6})`; g.fillRect(r() * w, r() * h * .6, 2, 2); } g.fillStyle = '#fff6c9'; g.beginPath(); g.arc(w * .7, h * .18, 20, 0, 7); g.fill(); }
    else if (!rain && !snow && !cl) { g.fillStyle = '#fff3b0'; g.shadowColor = '#fff3b0'; g.shadowBlur = 40; g.beginPath(); g.arc(w * .68, h * .16 + (day < .5 ? h * .12 : 0), 26, 0, 7); g.fill(); g.shadowBlur = 0; }
    const cn = rain || snow ? 7 : cl ? 5 : 2; for (let i = 0; i < cn; i++) { g.fillStyle = `rgba(255,255,255,${rain ? .4 : .75})`; const x = r() * w, y = 20 + r() * h * .35; for (let k = 0; k < 4; k++) { g.beginPath(); g.ellipse(x + k * 22 - 30, y + (k % 2) * 6, 30, 15, 0, 0, 7); g.fill(); } }
    g.fillStyle = night > .6 ? '#0f1c3a' : '#6b7c93'; for (let i = 0; i < 6; i++) { const bw = 26 + r() * 22, bh = 70 + r() * 120; g.fillRect(i * 34 - 8, h * .8 - bh, bw, bh); if (night > .3) { g.fillStyle = '#ffd966'; for (let k = 0; k < 8; k++) g.fillRect(i * 34 - 2 + (k % 2) * 12, h * .8 - bh + 10 + Math.floor(k / 2) * 22, 6, 8); g.fillStyle = night > .6 ? '#0f1c3a' : '#6b7c93'; } }
    g.fillStyle = night > .6 ? '#122a1c' : snow ? '#f1f5f9' : '#6fb25a'; g.fillRect(0, h * .8, w, h * .2);
    if (rain) { g.strokeStyle = 'rgba(210,225,245,.65)'; g.lineWidth = 1.6; for (let i = 0; i < 90; i++) { const x = r() * w, y = r() * h * .8; g.beginPath(); g.moveTo(x, y); g.lineTo(x - 5, y + 20); g.stroke(); } }
    if (snow) { g.fillStyle = '#fff'; for (let i = 0; i < 90; i++) { g.beginPath(); g.arc(r() * w, r() * h * .85, 1.6 + r() * 2, 0, 7); g.fill(); } }
    g.fillStyle = 'rgba(15,23,42,.62)'; g.fillRect(0, h - 74, w, 74); g.fillStyle = '#fff'; g.textAlign = 'center'; g.textBaseline = 'middle';
    g.font = '800 34px system-ui,"Malgun Gothic",sans-serif'; g.fillText(cond || '오늘', w / 2, h - 50);
    g.font = '700 26px system-ui,sans-serif'; const tm = (wx.tmin != null || wx.tmax != null) ? `${wx.tmin ?? '-'}° / ${wx.tmax ?? '-'}°` : ''; g.fillText(tm, w / 2, h - 18);
  });
}

function appCard(g, w, h, G) {
  const A = G.app, c = new THREE.Color(G.color), c2 = c.clone().offsetHSL(.08, 0, -.22);
  const gr = g.createLinearGradient(0, 0, w, h); gr.addColorStop(0, '#' + c.getHexString()); gr.addColorStop(1, '#' + c2.getHexString()); g.fillStyle = gr; g.fillRect(0, 0, w, h);
  g.fillStyle = 'rgba(255,255,255,.08)'; for (let i = 0; i < 9; i++) { g.beginPath(); g.arc(120 + i * 110, 60 + (i % 3) * 140, 70 + (i % 4) * 20, 0, 7); g.fill(); }
  g.fillStyle = '#fff'; g.textAlign = 'left'; g.textBaseline = 'middle';
  g.font = '200px system-ui,"Apple Color Emoji","Segoe UI Emoji",sans-serif'; g.fillText((A && A.icon) || '🛋️', 70, h / 2 - 10);
  g.font = '800 70px system-ui,"Malgun Gothic",sans-serif'; g.fillText(A ? String(A.name) : G.name, 330, h / 2 - 70);
  g.font = '500 38px system-ui,"Malgun Gothic",sans-serif'; g.fillStyle = 'rgba(255,255,255,.88)'; g.fillText(A ? String(A.desc || '') : '앱 연결 준비 중', 330, h / 2 - 6);
  g.fillStyle = '#fff'; g.beginPath(); g.roundRect(330, h / 2 + 56, 340, 84, 42); g.fill(); g.fillStyle = '#' + c2.getHexString(); g.font = '800 40px system-ui,"Malgun Gothic",sans-serif'; g.textAlign = 'center'; g.fillText(A ? '▶ 눌러서 열기' : '준비 중', 500, h / 2 + 98);
}

let _zzz = null;
function zzzTex() { if (_zzz) return _zzz; const c = document.createElement('canvas'); c.width = c.height = 64; const g = c.getContext('2d'); g.font = '700 44px system-ui,sans-serif'; g.fillStyle = '#334155'; g.strokeStyle = '#fff'; g.lineWidth = 5; g.strokeText('z', 8, 46); g.fillText('z', 8, 46); g.font = '700 30px system-ui,sans-serif'; g.strokeText('Z', 30, 28); g.fillText('Z', 30, 28); _zzz = new THREE.CanvasTexture(c); _zzz.colorSpace = THREE.SRGBColorSpace; return _zzz; }
function person(color) {
  const g = new THREE.Group();
  const b = new THREE.Mesh(new THREE.CapsuleGeometry(.17, .55, 4, 10), std(color, .7)); b.position.y = .85; b.castShadow = true; g.add(b);
  const h = new THREE.Mesh(new THREE.SphereGeometry(.15, 14, 12), std('#f1c9a5', .6)); h.position.y = 1.43; h.castShadow = true; g.add(h);
  const l = new THREE.Mesh(new THREE.CylinderGeometry(.07, .07, .5, 8), std('#334155', .8)); l.position.y = .27; l.castShadow = true; g.add(l);
  return g;
}

function tree(par, x, z, s = 1) {
  const g = new THREE.Group();
  const tr = new THREE.Mesh(new THREE.CylinderGeometry(.14 * s, .2 * s, 1.6 * s, 8), std('#7c5a3a', .9)); tr.position.y = .8 * s; tr.castShadow = true; g.add(tr);
  [['#58a94a', 1.5, 2.4], ['#6cbc58', 1.15, 3.3], ['#7fcb69', .75, 4.1]].forEach(([c, r, y]) => { const f = new THREE.Mesh(new THREE.IcosahedronGeometry(r * s, 1), std(c, .85)); f.position.y = y * s * .8; f.castShadow = true; f.receiveShadow = true; g.add(f); });
  g.position.set(x, 0, z); par.add(g); return g;
}

/* ---------- 메인 ---------- */
function office3d(host, o) {
  css();
  const probe = document.createElement('canvas');
  if (!(probe.getContext('webgl2') || probe.getContext('webgl'))) throw new Error('webgl');
  const reduce = !!(window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches);
  const coarse = !!(window.matchMedia && matchMedia('(pointer:coarse)').matches);
  const low = coarse && Math.min(screen.width, screen.height) < 700;
  const gpuName = (() => { try { const c = document.createElement('canvas'), g = c.getContext('webgl'), e = g && g.getExtension('WEBGL_debug_renderer_info'), n = e ? String(g.getParameter(e.UNMASKED_RENDERER_WEBGL)) : ''; const lc = g && g.getExtension('WEBGL_lose_context'); lc && lc.loseContext(); return n; } catch (e) { return ''; } })();
  const soft = /swiftshader|llvmpipe|software|basic render/i.test(gpuName), weak = (navigator.deviceMemory && navigator.deviceMemory <= 2) || (navigator.hardwareConcurrency && navigator.hardwareConcurrency <= 2);
  let Q = (low || soft) ? 0 : ((coarse || weak) ? 1 : 2);   // 시작 때 기기를 보고 품질 등급을 먼저 정한다(소프트웨어 렌더링·저사양·모바일은 한 단계 낮게)                 // 품질 등급(느리면 자동으로 한 단계씩 낮춘다)

  host.textContent = '';
  const wrap = document.createElement('div'); wrap.className = 'o3'; host.appendChild(wrap);
  const ui = document.createElement('div'); ui.className = 'o3-ui'; wrap.appendChild(ui);

  const renderer = new THREE.WebGLRenderer({ antialias: !low, powerPreference: 'high-performance' });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, Q === 2 ? 1.75 : Q === 1 ? 1.5 : 1.25));
  renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFShadowMap;
  renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = .82;
  const cv = renderer.domElement; cv.setAttribute('role', 'img'); cv.setAttribute('aria-label', '비바샘 오피스 빌딩 3D — 아래 방 버튼으로도 이동할 수 있어요'); wrap.insertBefore(cv, ui);

  const scene = new THREE.Scene();
  const hour = (o.hour != null) ? o.hour : (new Date(Date.now() + (new Date().getTimezoneOffset() + 540) * 60000)).getHours() + (new Date().getMinutes() / 60);
  const day = Math.max(0, Math.min(1, (Math.sin(Math.PI * (hour - 6) / 12) + .15) / 1.0));
  const night = 1 - Math.min(1, day * 2.2);
  const kst = new Date(Date.now() + (new Date().getTimezoneOffset() + 540) * 60000), month = kst.getMonth() + 1;
  const season = month >= 3 && month <= 5 ? '봄' : month >= 6 && month <= 8 ? '여름' : month >= 9 && month <= 11 ? '가을' : '겨울';
  const COND = o.wx && o.wx.cond ? String(o.wx.cond) : '';
  const rainy = /비|소나기/.test(COND), snowy = /눈/.test(COND), cloudy = /흐|구름|안개/.test(COND);
  const gray = rainy ? .75 : snowy ? .6 : cloudy ? .45 : 0;   // 날씨가 햇빛을 얼마나 가리는지
  const sky = new THREE.Color('#5aaeea').lerp(new THREE.Color('#f2b27d'), Math.max(0, .5 - day) * .9).lerp(new THREE.Color('#0b1430'), night * .9);
  sky.lerp(new THREE.Color(snowy ? '#cfd6df' : '#8d99a8'), gray * Math.min(1, day * 1.6)); scene.background = sky; scene.fog = new THREE.Fog(sky.clone().lerp(new THREE.Color('#ffffff'), .35), 90, 230);
  const pm = new THREE.PMREMGenerator(renderer); scene.environment = pm.fromScene(new RoomEnvironment(), .04).texture; scene.environmentIntensity = .12 + .14 * day;

  const camera = new THREE.PerspectiveCamera(38, 16 / 9, .5, 400);
  const OV = { p: new THREE.Vector3(0, 19, 50), t: new THREE.Vector3(0, 2.6, 1) };
  camera.position.copy(OV.p); camera.lookAt(OV.t);

  /* 빛 */
  const hemi = new THREE.HemisphereLight('#cfe6ff', '#8aa874', (.3 + .35 * day) * (1 + gray * .25)); scene.add(hemi);
  const sun = new THREE.DirectionalLight(night > .6 ? '#8aa5ff' : (day < .45 ? '#ffb27a' : '#fff4de'), night > .6 ? .45 : 1.7 * (.35 + .65 * day));
  sun.intensity *= (1 - .62 * gray);
  sun.position.set(-26, 18 + 40 * day, 38); sun.castShadow = true; sun.shadow.mapSize.set(low ? 1024 : 2048, low ? 1024 : 2048);
  Object.assign(sun.shadow.camera, { left: -52, right: 52, top: 40, bottom: -40, near: 1, far: 170 }); sun.shadow.bias = -.0004; sun.shadow.normalBias = .04;
  scene.add(sun);

  const world = new THREE.Group(); scene.add(world);
  const T = groundTextures();

  /* 땅·길 */
  const gr = new THREE.Mesh(new THREE.PlaneGeometry(260, 180), new THREE.MeshStandardMaterial({ map: T.grass, roughness: 1 })); gr.rotation.x = -Math.PI / 2; gr.position.y = -.31; gr.receiveShadow = true; world.add(gr);
  const road = new THREE.Mesh(new THREE.PlaneGeometry(260, 9), new THREE.MeshStandardMaterial({ map: T.road, roughness: .95 })); road.rotation.x = -Math.PI / 2; road.position.set(0, -.28, 17); road.receiveShadow = true; world.add(road);
  [11.1, 22.9].forEach(z => { const w = new THREE.Mesh(new THREE.PlaneGeometry(260, 2.4), new THREE.MeshStandardMaterial({ map: T.walk, roughness: .9 })); w.rotation.x = -Math.PI / 2; w.position.set(0, -.27, z); w.receiveShadow = true; world.add(w); });
  const plaza = new THREE.Mesh(new THREE.PlaneGeometry(34, 8), new THREE.MeshStandardMaterial({ map: T.walk, roughness: .9, color: '#e7e2d8' })); plaza.rotation.x = -Math.PI / 2; plaza.position.set(0, -.26, 8.2); plaza.receiveShadow = true; world.add(plaza);

  /* ===== 본관: 1층 사무실(단면) + 위층 유리 ===== */
  const NR = o.noSpecial ? Math.min(7, o.groups.length) : Math.min(5, o.groups.length) + 2, BW = RW * NR + .4, BD = RD;
  const frm = std('#e8edf3', .5, .1), glass = std('#9ec9f0', .08, .7, { transparent: true, opacity: .32 });
  box(BW + .6, .3, BD + .6, std('#cfd6df', .8), 0, -.15, 0, world);                       // 기초
  box(BW, .12, BD, std('#9aa4b2', .9), 0, 0, 0, world);                                  // 바닥판
  box(BW + .4, .22, BD + .4, frm, 0, RH + .1, 0, world);                                // 2층 바닥(=1층 천장)
  box(BW, RH, .3, std('#f1f4f8', .85), 0, RH / 2, -BD / 2 - .15, world);                // 뒷벽
  [-1, 1].forEach(s => box(.3, RH, BD, std('#e6ebf1', .85), s * (BW / 2 + .15), RH / 2, 0, world));
  // 위층(뒤로 물러난 유리 매스) + 가로 띠
  const UP = new THREE.Group(); world.add(UP);
  const upD = BD - 3.2, upH = 4.9;
  box(BW - .6, upH, upD, glass, 0, RH + .21 + upH / 2, -1.6, UP, false);
  for (let i = 0; i <= 24; i++) box(.08, upH, .1, frm, -BW / 2 + .3 + i * ((BW - .6) / 24), RH + .21 + upH / 2, -1.6 + upD / 2, UP, false);
  [1, 2].forEach(i => box(BW - .6, .1, upD + .1, frm, 0, RH + .21 + i * 2.4, -1.6, UP, false));
  box(BW + .2, .25, upD + .6, frm, 0, RH + .21 + upH + .1, -1.6, UP);                  // 옥상 바닥
  // 창 불빛(밤에 켜짐): 위층 안쪽 판
  const winMat = new THREE.MeshStandardMaterial({ color: new THREE.Color('#aecbe8').lerp(new THREE.Color('#fff3c9'), night), emissive: '#ffe9a8', emissiveIntensity: .02 + night * 1.6, roughness: .35, metalness: .3 });
  const win = new THREE.InstancedMesh(new THREE.PlaneGeometry(1.7, 1.5), winMat, 36); const m4 = new THREE.Matrix4(); let wi = 0;
  for (let fl = 0; fl < 2; fl++) for (let i = 0; i < 12; i++) { if (rng() < .22) continue; m4.makeTranslation(-BW / 2 + 1.6 + i * 2.35, RH + 1.4 + fl * 2.4, -1.6 + upD / 2 - .15); win.setMatrixAt(wi++, m4); }
  win.count = wi; UP.add(win);
  // 옥상 설비·간판
  box(3.2, 1.2, 2, std('#c7ced8', .6, .3), -8, RH + .21 + upH + .85, -3.2, UP); box(2.4, 1, 1.6, std('#c7ced8', .6, .3), 6, RH + .21 + upH + .75, -3.4, UP);
  const SG = { v: null, s: null };
  const drawSign = (g, w, h) => {
    const bg = g.createLinearGradient(0, 0, w, 0); bg.addColorStop(0, '#041A72'); bg.addColorStop(.55, '#0a2fa8'); bg.addColorStop(1, '#4a1d96'); g.fillStyle = bg; g.fillRect(0, 0, w, h);
    g.fillStyle = '#00B3E3'; g.fillRect(0, h - 16, w * .62, 16); g.fillStyle = '#7c3aed'; g.fillRect(w * .62, h - 16, w * .38, 16);
    const plate = (x, iw, img, txt, col) => { g.fillStyle = '#ffffff'; g.beginPath(); g.roundRect(x, 26, iw, h - 70, 22); g.fill(); if (img && img.complete && img.naturalWidth) { const k = Math.min((iw - 36) / img.naturalWidth, (h - 100) / img.naturalHeight); const dw = img.naturalWidth * k, dh = img.naturalHeight * k; g.drawImage(img, x + (iw - dw) / 2, 26 + (h - 70 - dh) / 2, dw, dh); } else { g.fillStyle = col; g.font = '900 78px system-ui,sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(txt, x + iw / 2, h / 2 - 14); } };
    plate(34, 330, SG.v, 'visang', '#00B3E3'); plate(w - 34 - 470, 470, SG.s, 'VIVASAM', '#6d28d9');
    g.fillStyle = '#ffffff'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.font = '800 64px system-ui,"Malgun Gothic",sans-serif'; g.fillText('비바샘 원격교육연수원', w / 2 + 6, h / 2 - 22);
    g.fillStyle = '#7fe3ff'; g.font = '700 30px system-ui,sans-serif'; g.fillText('TEACHER TRAINING INSTITUTE', w / 2 + 6, h / 2 + 34);
  };
  const signTex = tex(1536, 246, drawSign);
  ['visang', 'vivasam'].forEach((k, n) => { const src = o.logos && o.logos[k]; if (!src || !/^data:image\//.test(src)) return; const im = new Image(); im.onload = () => { SG[n ? 's' : 'v'] = im; if (dead) return; const c = signTex.image; drawSign(c.getContext('2d'), c.width, c.height); signTex.needsUpdate = true; }; im.src = src; });
  const sign = new THREE.Mesh(new THREE.PlaneGeometry(10, 1.6), new THREE.MeshStandardMaterial({ map: signTex, emissive: '#ffffff', emissiveMap: signTex, emissiveIntensity: .1 + night * .5, roughness: .5 }));
  sign.position.set(0, RH + .21 + upH + 1.6, -1.6 + upD / 2 + .2); sign.castShadow = true; UP.add(sign);
  box(10.4, 2, .12, frm, 0, RH + .21 + upH + 1.6, -1.6 + upD / 2 + .08, UP);
  [-11, 11].forEach((fx, n) => { box(.08, 5, .08, std('#94a3b8', .4, .7), fx, 2.5, 9.8, world); const fl = new THREE.Mesh(new THREE.PlaneGeometry(1.1, 2.4), new THREE.MeshStandardMaterial({ map: tex(110, 240, (g, w, h) => { const gr = g.createLinearGradient(0, 0, 0, h); gr.addColorStop(0, n ? '#6d28d9' : '#00B3E3'); gr.addColorStop(1, '#041A72'); g.fillStyle = gr; g.fillRect(0, 0, w, h); g.fillStyle = '#fff'; g.font = '900 34px system-ui,sans-serif'; g.textAlign = 'center'; g.fillText(n ? 'VIVA' : 'vi', w / 2, 70); g.fillText(n ? 'SAM' : 'sang', w / 2, 112); g.fillStyle = 'rgba(255,255,255,.7)'; g.fillRect(w * .25, 150, w * .5, 4); }), side: THREE.DoubleSide, roughness: .7 })); fl.position.set(fx + .6, 3.3, 9.8); fl.castShadow = true; world.add(fl); });
  // 1층 입구 차양

  /* ===== 방 5개 ===== */
  const rooms = [], pendingEggs = [];
  const slots = []; const WOOD = woodTex(), TILE = tileTex(); const SKY = skyTex({ cond: COND, hour, day, night, wx: o.wx || {} });
  const AP = o.apps || {};
  const groups = o.noSpecial ? o.groups.slice(0, 7) : o.groups.slice(0, 5).concat([
    { name: '휴게실', color: (AP.game && AP.game.color) || '#15803d', tabs: [], special: 'lounge', app: AP.game },
    { name: '회의실', color: (AP.meeting && AP.meeting.color) || '#4338ca', tabs: [], special: 'meeting', app: AP.meeting }]);
  groups.forEach((G, i) => {
    const gx = (i - (groups.length - 1) / 2) * RW, col = new THREE.Color(G.color);
    const r = new THREE.Group(); r.position.set(gx, 0, 0); world.add(r);
    const floorMat = std(col.clone().lerp(new THREE.Color('#ffffff'), .72), .38, 0, { emissive: col, emissiveIntensity: 0 }); floorMat.map = floorTex(i % 5); floorMat.color.lerp(new THREE.Color('#ffffff'), .82);
    const fl = box(RW - .06, .06, RD - .1, floorMat, 0, .09, 0, r, false); fl.userData.room = i;
    box(RW - .06, .02, .05, std(col, .5), 0, .13, RD / 2 - .2, r, false);                  // 입구 띠
    if (i < groups.length - 1) { box(.05, RH - .2, RD - .1, glass, RW / 2, RH / 2, 0, r, false); [0, RH - .2].forEach(y => box(.09, .08, RD - .1, frm, RW / 2, y + .1, 0, r, false)); }
    // 천장 조명 + 방 등
    box(1.4, .05, .5, new THREE.MeshStandardMaterial({ color: '#fff', emissive: '#fff6dc', emissiveIntensity: .7 }), 0, RH - .16, 0, r, false);
    box(1.4, .05, .5, new THREE.MeshStandardMaterial({ color: '#fff', emissive: '#fff6dc', emissiveIntensity: .7 }), 0, RH - .16, -2.4, r, false);
    const pl = new THREE.PointLight(gray > .4 ? '#e8f0ff' : '#fff1d6', 5 + night * 12 + gray * 6, 11, 2); pl.position.set(0, RH - .6, 1); r.add(pl);
    // 화이트보드(뒷벽): 방 이름 + 핵심 숫자
    const tabs = G.tabs;
    const wbT = tex(1024, 480, (g, w, h) => { if (G.special) { appCard(g, w, h, G); return; } g.fillStyle = '#f8fafc'; g.fillRect(0, 0, w, h); g.fillStyle = G.color; g.fillRect(0, 0, w, 74);
      g.fillStyle = '#fff'; g.font = '800 44px system-ui,"Malgun Gothic",sans-serif'; g.textBaseline = 'middle'; g.fillText(G.name, 28, 38);
      { const okN = tabs.filter(t => t.state === '정상').length, nT = tabs.length || 1; g.fillStyle = '#e2e8f0'; g.fillRect(28, h - 40, w - 56, 14); g.fillStyle = okN === nT ? '#16a34a' : okN / nT >= .6 ? '#f59e0b' : '#dc2626'; g.fillRect(28, h - 40, (w - 56) * okN / nT, 14); g.fillStyle = '#475569'; g.font = '700 24px system-ui,"Malgun Gothic",sans-serif'; g.fillText('자료 최신 ' + okN + '/' + nT, 28, h - 56); }
      g.fillStyle = '#0f172a'; let y = 118; tabs.filter(t => t.k).slice(0, 3).forEach(t => { g.font = '600 30px system-ui,"Malgun Gothic",sans-serif'; g.fillStyle = '#475569'; g.fillText(String(t.name).slice(0, 12), 28, y); g.font = '800 50px system-ui,"Malgun Gothic",sans-serif'; g.fillStyle = '#0f172a'; g.fillText(String(t.k).slice(0, 12), 380, y + 4); y += 108; }); });
    const wb = new THREE.Mesh(new THREE.PlaneGeometry(3.9, 1.83), new THREE.MeshBasicMaterial({ map: wbT })); wb.scale.set(.86, .86, 1); wb.position.set(.35, 2.3, -RD / 2 + .1); r.add(wb); box(4.06 * .86, 1.99 * .86, .06, std('#94a3b8', .5, .6), .35, 2.3, -RD / 2 + .02, r);
    { const wd = new THREE.Mesh(new THREE.PlaneGeometry(1.0, 2.1), new THREE.MeshBasicMaterial({ map: SKY })); wd.position.set(-2.2, 2.0, -RD / 2 + .09); r.add(wd);
      const fr = std('#f1f5f9', .4, .1); box(1.12, .07, .08, fr, -2.2, 3.08, -RD / 2 + .08, r); box(1.12, .07, .08, fr, -2.2, .95, -RD / 2 + .08, r); [-2.76, -1.64].forEach(x => box(.07, 2.2, .08, fr, x, 2.0, -RD / 2 + .08, r)); box(.04, 2.1, .06, fr, -2.2, 2.0, -RD / 2 + .09, r); box(1.0, .04, .06, fr, -2.2, 2.0, -RD / 2 + .09, r); box(1.2, .06, .22, fr, -2.2, .92, -RD / 2 + .15, r); }
    // 책장: 책 색 = 자료 최신 상태
    const shelf = new THREE.Group(); shelf.position.set(RW / 2 - .45, 0, -RD / 2 + .5); r.add(shelf);
    box(.7, 2.6, .5, std('#8b6b4a', .8), 0, 1.3, 0, shelf);
    tabs.slice(0, 10).forEach((t, k) => { const row = k % 4, cc = Math.floor(k / 4); const b = new THREE.Mesh(new THREE.BoxGeometry(.14, .42, .34), std(stColor(t.state), .6)); b.position.set(-.22 + cc * .22, .5 + row * .6, .02); b.castShadow = true; shelf.add(b); });
    { const aw = new THREE.Mesh(new THREE.PlaneGeometry(RW - .1, RH - .25), new THREE.MeshStandardMaterial({ map: wallTex(i % 5), roughness: .8 })); aw.position.set(0, RH / 2 + .08, -RD / 2 + .03); aw.receiveShadow = true; r.add(aw); }
    // 책상(=화면 하나): 모니터 불빛은 방 색
    const labels = [];
    tabs.slice(0, 8).forEach((t, k) => {
      const S = seat(i, k), cx = S.x, cz = S.z;
      const d = new THREE.Group(); d.position.set(cx, 0, cz); d.rotation.y = S.ry; r.add(d);
      box(1.4, .07, .75, new THREE.MeshStandardMaterial({ map: WOOD, roughness: .5, metalness: .02 }), 0, .76, 0, d); [-.62, .62].forEach(x => [-.3, .3].forEach(z => box(.06, .74, .06, std('#64748b', .5, .6), x, .37, z, d)));
      const scr = new THREE.Mesh(new THREE.BoxGeometry(.7, .44, .04), new THREE.MeshStandardMaterial({ color: '#0f172a', emissive: col, emissiveIntensity: .9, roughness: .3 })); scr.position.set(0, 1.12, .02); scr.castShadow = true; d.add(scr);
      box(.06, .22, .06, std('#475569', .5, .6), 0, .9, .02, d); box(.5, .02, .2, std('#e2e8f0', .5), 0, .81, .22, d);
      box(.5, .08, .5, std('#334155', .7), 0, .5, -.62, d); box(.5, .55, .07, std('#334155', .7), 0, .82, -.88, d); box(.06, .5, .06, std('#94a3b8', .4, .8), 0, .25, -.62, d);
      const pp = person(col); pp.position.set(0, 0, -.7); pp.scale.setScalar(.95); pp.visible = (t.state === '정상' || t.state === '지연'); d.add(pp); slots.push({ g: pp, k: 'sit', i: slots.length, st: t.state });
      labels.push({ pos: new THREE.Vector3(gx + cx, 1.5 + ((k * 7) % 5) * .17, cz), t });
    });
    if (G.special) labels.push({ pos: new THREE.Vector3(gx + .35, 3.35, -RD / 2 + .4), t: { id: '__app', name: G.app ? G.name + ' · ' + G.app.name + ' 열기' : G.name + ' · 준비 중', icon: (G.app && G.app.icon) || '🛋️', state: G.app ? '정상' : '없음' }, app: G.app });
    // 오피스 가구 세트: 방마다 쓰임에 맞는 구성(앞쪽 공간)
    const rug = new THREE.Mesh(new THREE.PlaneGeometry(4.6, 2.6), new THREE.MeshStandardMaterial({ map: rugTex('#' + col.clone().lerp(new THREE.Color('#ffffff'), .35).getHexString()), roughness: 1 })); rug.rotation.x = -Math.PI / 2; rug.position.set(0, .125, 3.0); rug.receiveShadow = true; r.add(rug);
    const kit = G.special === 'lounge' ? 5 : G.special === 'meeting' ? 6 : i % 5;
    const WM = () => new THREE.MeshStandardMaterial({ map: WOOD, roughness: .45 });
    if (kit === 5) {                       // 휴게실: 소파·빈백·커피 테이블·축구공, 벽 TV에 앱
      sofa(r, -1.3, 1.4, Math.PI, '#15803d'); sofa(r, 1.3, 1.4, Math.PI, '#0f766e');
      box(1.2, .06, .7, WM(), 0, .4, .2, r); [-.5, .5].forEach(x => box(.05, .4, .05, std('#334155', .4, .7), x, .2, .2, r));
      const ball = new THREE.Mesh(new THREE.SphereGeometry(.14, 16, 12), std('#ffffff', .5)); ball.position.set(.1, .57, .2); ball.castShadow = true; r.add(ball); ball.userData.base = .57; pendingEggs.push({ obj: ball, fn: () => { ball.userData.t = 1.4; found('ball'); } });
      [['#f59e0b', -2.1, 3.0], ['#ec4899', 2.1, 3.1], ['#38bdf8', 0, 3.4]].forEach(([cc, x, z]) => { const bb = new THREE.Mesh(new THREE.SphereGeometry(.42, 14, 10), std(cc, .85)); bb.scale.y = .72; bb.position.set(x, .33, z); bb.castShadow = true; r.add(bb); });
      box(.5, .9, .3, std('#e2e8f0', .4, .2), -RW / 2 + .5, .5, -1.8, r); box(.4, .05, .3, std('#38bdf8', .4), -RW / 2 + .5, 1.0, -1.8, r, false);
    } else if (kit === 6) {                // 회의실: 긴 회의 테이블 + 의자 8
      box(3.8, .08, 1.3, WM(), 0, .76, .9, r); [-1.5, 1.5].forEach(x => box(.12, .74, 1.1, std('#334155', .4, .6), x, .37, .9, r));
      [-1.4, -.47, .47, 1.4].forEach((x, n) => { chairE(r, x, .1, 0, '#1f2937'); chairE(r, x, 1.7, Math.PI, '#1f2937'); [[.1, 0], [1.7, Math.PI]].forEach(([z, ry], m) => { const sg = new THREE.Group(); sg.position.set(x, .06, z + (m ? .08 : -.08)); sg.rotation.y = ry; sg.scale.setScalar(.95); r.add(sg); slots.push({ g: sg, k: 'sit', i: n + m * 2 }); }); });
      box(.4, .02, .3, std('#f8fafc', .5), .3, .81, .9, r, false); const mic = new THREE.Mesh(new THREE.CylinderGeometry(.08, .1, .08, 12), std('#111827', .4, .6)); mic.position.set(-.3, .83, .9); r.add(mic);
    } else if (kit === 0) { drafting(r, -1.5, 3.0, .15); drafting(r, 1.5, 3.0, -.15); }
    else if (kit === 1) { box(1.1, .07, 4.4, WM(), 0, .76, -.5, r); [-1.9, .9].forEach(z => { box(.08, .74, .08, std('#e2e8f0', .4, .5), -.45, .37, z, r); box(.08, .74, .08, std('#e2e8f0', .4, .5), .45, .37, z, r); }); box(.4, .02, .3, std('#f8fafc', .5), 0, .8, -1.2, r, false); cabinet(r, 0, 3.55, 2.6); }
    else if (kit === 2) { const tb = new THREE.Mesh(new THREE.CylinderGeometry(.55, .55, .06, 28), WM()); tb.position.set(0, .76, .1); tb.castShadow = tb.receiveShadow = true; r.add(tb); const ped = new THREE.Mesh(new THREE.CylinderGeometry(.07, .18, .72, 14), std('#334155', .4, .6)); ped.position.set(0, .38, .1); r.add(ped); const vs = new THREE.Mesh(new THREE.CylinderGeometry(.08, .06, .22, 12), std('#f8fafc', .4)); vs.position.set(0, .9, .1); r.add(vs); sofa(r, 0, 3.4, Math.PI, '#0e7490'); }
    else if (kit === 3) { box(2.2, .06, .7, WM(), 0, 1.0, 3.2, r); [-.9, .9].forEach(x => box(.06, 1.0, .06, std('#334155', .4, .7), x, .5, 3.2, r)); [-.7, 0, .7].forEach(x => { const st = new THREE.Mesh(new THREE.CylinderGeometry(.17, .15, .05, 14), std('#f59e0b', .5)); st.position.set(x, .72, 3.75); r.add(st); box(.04, .7, .04, std('#94a3b8', .3, .9), x, .36, 3.75, r); }); }
    else { sofa(r, -1.0, 3.2, Math.PI, '#7c5a3a'); box(.9, .04, .6, WM(), 1.0, .38, 3.1, r); [-.4, .4].forEach(s => box(.04, .36, .04, std('#334155', .4, .7), 1.0 + s, .2, 3.1, r)); chairE(r, 1.9, 3.3, Math.PI + .4, '#7c5a3a'); }
    pendant(r, -1.2, 3.0, '#f59e0b'); pendant(r, 1.2, 3.0, '#38bdf8');
    // 화분
    const pot = new THREE.Mesh(new THREE.CylinderGeometry(.22, .17, .38, 12), std('#b45309', .8)); pot.position.set(-RW / 2 + .5, .25, RD / 2 - .6); pot.castShadow = true; r.add(pot);
    const lf = new THREE.Mesh(new THREE.IcosahedronGeometry(.34, 1), std('#4ea84a', .8)); lf.position.set(-RW / 2 + .5, .78, RD / 2 - .6); lf.castShadow = true; r.add(lf);
    rooms.push({ i, G, x: gx, grp: r, floor: fl, floorMat, labels });
  });

  /* ===== 주변 거리 ===== */
  const NP = [];                                                                          // 건물 라벨 후보
  const stone = std('#d9d2c3', .8), brick = std('#b9674d', .85), slate = std('#5b6b80', .25, .6);
  // 교육청 청사(왼쪽): 기둥과 삼각 지붕, 태극기 대신 깃발
  const edu = new THREE.Group(); edu.position.set(-31, 0, -2); world.add(edu);
  box(14, 9, 9, stone, 0, 4.5, 0, edu); box(15, .5, 10, std('#bfb8a8', .8), 0, 9.25, 0, edu);
  for (let i = 0; i < 6; i++) box(.7, 7.6, .7, std('#f1ece1', .7), -5 + i * 2, 3.8, 4.9, edu);
  const ped = new THREE.Mesh(new THREE.CylinderGeometry(5.4, 5.4, 10, 3, 1), stone); ped.rotation.set(Math.PI / 2, 0, Math.PI / 2); ped.scale.set(1, 1, .22); ped.position.set(0, 9.9, 4.9); ped.castShadow = true; edu.add(ped);
  const eduWin = new THREE.InstancedMesh(new THREE.PlaneGeometry(1.2, 1.5), winMat, 12); let ew = 0; for (let f = 0; f < 2; f++) for (let i = 0; i < 6; i++) { m4.makeTranslation(-5 + i * 2, 2.4 + f * 3.8, 4.55); eduWin.setMatrixAt(ew++, m4); } edu.add(eduWin);
  const pole = box(.1, 6, .1, std('#cbd5e1', .4, .8), 8.4, 3, 6, edu); box(1.5, .9, .05, std('#2563eb', .7), 9.2, 5.4, 6, edu);
  NP.push({ pos: new THREE.Vector3(-31, 12.6, 2), name: '🏛️ 교육청', link: o.links && o.links.edu });
  // 학교(오른쪽): 벽돌 건물 + 시계탑 + 운동장
  const sch = new THREE.Group(); sch.position.set(31, 0, -1); world.add(sch);
  box(16, 6.4, 7, brick, 0, 3.2, 0, sch); box(16.6, .4, 7.6, std('#a3a3a3', .8), 0, 6.5, 0, sch); box(3.2, 11, 3.2, brick, 6.4, 5.5, -.6, sch);
  const clock = new THREE.Mesh(new THREE.CircleGeometry(1, 32), new THREE.MeshStandardMaterial({ map: tex(128, 128, (g, w, h) => { g.fillStyle = '#fff'; g.fillRect(0, 0, w, h); g.strokeStyle = '#111'; g.lineWidth = 6; g.beginPath(); g.arc(64, 64, 58, 0, 7); g.stroke(); g.lineWidth = 7; g.beginPath(); g.moveTo(64, 64); g.lineTo(64, 28); g.moveTo(64, 64); g.lineTo(92, 70); g.stroke(); }) })); clock.position.set(6.4, 9, 1.05); sch.add(clock);
  const sw = new THREE.InstancedMesh(new THREE.PlaneGeometry(1.2, 1.3), winMat, 16); let sc = 0; for (let f = 0; f < 2; f++) for (let i = 0; i < 6; i++) { m4.makeTranslation(-6.5 + i * 2.1, 1.9 + f * 2.5, 3.55); sw.setMatrixAt(sc++, m4); } sw.count = sc; sch.add(sw);
  const field = new THREE.Mesh(new THREE.PlaneGeometry(14, 8), new THREE.MeshStandardMaterial({ color: '#c98f6a', roughness: 1 })); field.rotation.x = -Math.PI / 2; field.position.set(31, -.25, 9); field.receiveShadow = true; world.add(field);
  NP.push({ pos: new THREE.Vector3(31, 12.8, 2), name: '🏫 학교', link: o.links && o.links.school });
  // 경쟁 연수원(뒤쪽 오른쪽): 어두운 유리 건물
  const riv = new THREE.Group(); riv.position.set(20, 0, -26); world.add(riv);
  box(12, 14, 9, slate, 0, 7, 0, riv); box(12.4, .4, 9.4, std('#334155', .6), 0, 14.2, 0, riv);
  const rw = new THREE.InstancedMesh(new THREE.PlaneGeometry(1.4, 1.1), winMat, 40); let rc = 0; for (let f = 0; f < 5; f++) for (let i = 0; i < 7; i++) { if ((i + f) % 5 === 0) continue; m4.makeTranslation(-4.2 + i * 1.4, 2 + f * 2.5, 4.55); rw.setMatrixAt(rc++, m4); } rw.count = rc; riv.add(rw);
  NP.push({ pos: new THREE.Vector3(20, 15.8, -22), name: '🏢 경쟁 연수원', link: o.links && o.links.rival });
  // 안내 데스크(로비 앞 광장) — 오늘 알림
  const desk = new THREE.Group(); desk.position.set(0, 0, 9.4); world.add(desk);
  box(3.4, 1.05, .9, std('#0b1f55', .5, .2), 0, .52, 0, desk); box(3.5, .08, 1, std('#e5e7eb', .4), 0, 1.07, 0, desk);
  NP.push({ pos: new THREE.Vector3(0, 2.3, 9.4), name: '🔔 안내 데스크 · 오늘 볼 것', fn: () => concierge() });

  // 가로등
  const lampLights = [];
  [-24, -8, 8, 24].forEach(x => { const p = new THREE.Group(); p.position.set(x, 0, 11.5); world.add(p); box(.12, 5, .12, std('#475569', .5, .6), 0, 2.5, 0, p); box(.9, .1, .1, std('#475569', .5, .6), .35, 5, 0, p);
    const bulb = new THREE.Mesh(new THREE.SphereGeometry(.18, 12, 10), new THREE.MeshStandardMaterial({ color: '#fff', emissive: '#ffe3a0', emissiveIntensity: .2 + night * 3 })); bulb.position.set(.75, 4.9, 0); p.add(bulb);
    if (night > .3) { const l = new THREE.PointLight('#ffd48a', 14 * night, 16, 2); l.position.set(.75, 4.7, 0); p.add(l); lampLights.push(l); } });

  /* 움직임: 차·사람·구름·날씨 */
  const walkers = [], mixers = [];
  const city = buildCity({ world, std, box, night, day, rainy, snowy, season, Q, o, slots });
  const fx = [], eggs = pendingEggs.slice();
  fx.push((now, dt) => { pendingEggs.forEach(e => { const b = e.obj; if (b.userData.t > 0) { b.userData.t -= dt; b.position.y = b.userData.base + Math.abs(Math.sin((1.4 - b.userData.t) * 7)) * .8 * (b.userData.t / 1.4); if (b.userData.t <= 0) b.position.y = b.userData.base; } }); });   // fx: 매 프레임 호출(연출), eggs: 눌러 볼 숨은 요소
  const roofY = RH + .21 + upH + .225;
  // 8. 계절 연출: 겨울 눈 쌓임(잔디·옥상) + 12월 크리스마스 장식(처마 전구·트리)
  if (season === '겨울') {
    const sn = new THREE.Mesh(new THREE.PlaneGeometry(260, 180), new THREE.MeshStandardMaterial({ color: '#eef4fa', roughness: 1 })); sn.rotation.x = -Math.PI / 2; sn.position.y = -.305; sn.receiveShadow = true; world.add(sn);
    box(BW + .2, .12, upD + .6, std('#f4f8fc', 1), 0, roofY + .06, -1.6, world, false);
  }
  const dnow = new Date(), xmas = (dnow.getMonth() === 11 && dnow.getDate() >= 10) || (dnow.getMonth() === 0 && dnow.getDate() <= 7) || /[?&]season=/.test(location.search);
  if (xmas) {
    const cols = ['#ef4444', '#facc15', '#22c55e', '#38bdf8'], bulbs = cols.map(c => new THREE.MeshStandardMaterial({ color: c, emissive: c, emissiveIntensity: 1.2 }));
    const bg = new THREE.SphereGeometry(.09, 8, 6), N = 46; const parts = cols.map((c, k) => new THREE.InstancedMesh(bg, bulbs[k], Math.ceil(N / 4) + 1)), cnt = [0, 0, 0, 0], m4 = new THREE.Matrix4();
    for (let i = 0; i < N; i++) { const k = i % 4; m4.makeTranslation(-BW / 2 + .4 + i * ((BW - .8) / (N - 1)), RH + .12 - Math.abs(Math.sin(i * .7)) * .12, RD / 2 + .3); parts[k].setMatrixAt(cnt[k]++, m4); }
    parts.forEach((pm, k) => { pm.count = cnt[k]; world.add(pm); });
    const tree = new THREE.Group(); tree.position.set(-15.5, 0, 10); world.add(tree);
    [[1.5, 1.4, 1.0], [1.15, 1.2, 2.0], [.8, 1.0, 2.9]].forEach(([r, h, y]) => { const c = new THREE.Mesh(new THREE.ConeGeometry(r, h, 10), std('#2f7d3a', .9)); c.position.y = y; c.castShadow = true; tree.add(c); });
    box(.3, .5, .3, std('#7c4a21', .9), 0, .25, 0, tree);
    const star = new THREE.Mesh(new THREE.OctahedronGeometry(.22), new THREE.MeshStandardMaterial({ color: '#facc15', emissive: '#facc15', emissiveIntensity: 1.5 })); star.position.y = 3.6; tree.add(star);
    // 시즌 장식: 현관 리스, 트리 밑 선물, 눈사람, 가로수 전구
    const wr = new THREE.Mesh(new THREE.TorusGeometry(.5, .13, 8, 20), std('#1f8a4c', .8)); wr.position.set(0, 2.5, RD / 2 + .35); world.add(wr);
    const rb = new THREE.Mesh(new THREE.SphereGeometry(.16, 8, 6), new THREE.MeshStandardMaterial({ color: '#ef4444', emissive: '#ef4444', emissiveIntensity: .5 })); rb.position.set(0, 2.0, RD / 2 + .4); world.add(rb);
    [['#ef4444', 0, .45, 0], ['#38bdf8', .6, .35, .3], ['#facc15', -.6, .3, .35]].forEach(([c, gx, s2, gz]) => { box(s2, s2, s2, std(c, .6), -15.5 + gx + 1.6, s2 / 2, 10 + gz + .6, world); box(s2 + .02, .06, .1, std('#fff', .5), -15.5 + gx + 1.6, s2 / 2 + .01, 10 + gz + .6, world); });
    const sm = new THREE.Group(); sm.position.set(-12.2, 0, 11.2); world.add(sm);
    [[.55, .55], [.4, 1.25], [.28, 1.85]].forEach(([r, y]) => { const b = new THREE.Mesh(new THREE.SphereGeometry(r, 12, 10), std('#f8fafc', .95)); b.position.y = y; b.castShadow = true; sm.add(b); });
    const nz = new THREE.Mesh(new THREE.ConeGeometry(.06, .3, 6), std('#f97316', .8)); nz.rotation.x = Math.PI / 2; nz.position.set(0, 1.85, .3); sm.add(nz);
    const hat = new THREE.Mesh(new THREE.ConeGeometry(.28, .5, 10), std('#ef4444', .8)); hat.position.y = 2.25; sm.add(hat);
    fx.push(now => { sm.rotation.z = Math.sin(now / 900) * .04; });
    fx.push(now => { bulbs.forEach((b, k) => { b.emissiveIntensity = .6 + .9 * Math.abs(Math.sin(now / 520 + k * 1.3)); }); star.rotation.y = now / 600; });
  }
  // 5. 로비 전광판: 오늘의 한 줄·주간 변화·시즌 안내가 흐른다(캔버스 1장, 10fps)
  {
    const mo = dnow.getMonth() + 1, SEASON = window.__SEASON ? window.__SEASON.msg : mo >= 12 || mo <= 2 ? '2027 교육청 업무계획·연수 공고 시즌' : mo <= 4 ? '신학기 연수·운영 점검 시즌' : mo <= 6 ? '상반기 연수 계약 시즌' : mo <= 8 ? '방학 연수·하반기 입찰 준비 시즌' : '연수 결과 정리·내년 계획 시즌';
    const lines = [SEASON].concat((o.ticker || []).map(String)).concat(o.oneLine ? [String(o.oneLine)] : []).filter(Boolean).slice(0, 6), text = '   ●   ' + lines.join('   ●   ') + '   ';
    const W = 1024, H = 128, cvT = document.createElement('canvas'); cvT.width = W; cvT.height = H; const gx = cvT.getContext('2d');
    gx.font = '800 54px system-ui,"Malgun Gothic",sans-serif'; const tw = Math.max(W, gx.measureText(text).width);
    const tT = new THREE.CanvasTexture(cvT); tT.colorSpace = THREE.SRGBColorSpace;
    const draw = off => { gx.fillStyle = '#071329'; gx.fillRect(0, 0, W, H); gx.fillStyle = '#7dd3fc'; gx.font = '800 54px system-ui,"Malgun Gothic",sans-serif'; gx.textBaseline = 'middle'; for (let k = 0; k < 2; k++) gx.fillText(text, -off + k * tw, H / 2 + 2); tT.needsUpdate = true; };
    draw(0);
    const board = new THREE.Mesh(new THREE.PlaneGeometry(5.2, .65), new THREE.MeshBasicMaterial({ map: tT })); board.position.set(0, 3.55, 9.25); world.add(board); box(5.4, .85, .08, std('#0f172a', .5, .4), 0, 3.55, 9.2, world);
    let lt = 0, off = 0; fx.push((now, dt) => { if (reduce || !visible || mode === 'room') return; if (now - lt < 100) return; lt = now; off = (off + 3) % tw; draw(off); });
  }
  // 9. 숨은 요소(눌러 보세요): 옥상 헬리패드 → 드론, 정류장 안내판 → 버스 번호, 휴게실 축구공 → 리프팅
  const EGK = 'o3.eggs', eggGet = () => { try { return JSON.parse(localStorage.getItem(EGK) || '[]'); } catch (e) { return []; } };
  let toastT = 0; const toast = t => { const d = document.createElement('div'); d.className = 'o3-toast'; d.textContent = t; ui.appendChild(d); clearTimeout(toastT); toastT = setTimeout(() => d.remove(), 2600); setTimeout(() => d.remove(), 2700); };
  const found = id => { const a = eggGet(); if (!a.includes(id)) { a.push(id); try { localStorage.setItem(EGK, JSON.stringify(a)); } catch (e) { /* 저장 불가 */ } } toast('🥚 숨은 요소 ' + a.length + '/3 발견!' + (a.length >= 3 ? ' 🏆 전부 찾았어요' : '')); };
  {
    const pad = new THREE.Group(); pad.position.set(13.5, roofY + .03, -1.6); world.add(pad);
    const disc = new THREE.Mesh(new THREE.CylinderGeometry(2.2, 2.2, .06, 28), std('#334155', .8)); pad.add(disc); box(.25, .02, 1.5, std('#f8fafc', .6), -.5, .05, 0, pad, false); box(.25, .02, 1.5, std('#f8fafc', .6), .5, .05, 0, pad, false); box(1.2, .02, .25, std('#f8fafc', .6), 0, .05, 0, pad, false);
    const drone = new THREE.Group(); drone.position.set(0, .3, 0); pad.add(drone); box(.5, .12, .5, std('#111827', .5, .5), 0, 0, 0, drone); [[-.35, -.35], [.35, -.35], [-.35, .35], [.35, .35]].forEach(([x, z]) => { const r = new THREE.Mesh(new THREE.CylinderGeometry(.22, .22, .02, 12), std('#94a3b8', .5)); r.position.set(x, .1, z); r.userData.rot = 1; drone.add(r); });
    let fly = 0; fx.push((now, dt) => { drone.children.forEach(c => { if (c.userData.rot) c.rotation.y += dt * (fly > 0 ? 40 : 3); }); if (fly > 0) { fly -= dt; const k = 6 - fly; drone.position.set(Math.sin(k * 1.4) * 4.5, .3 + Math.min(1, k) * 2.6 + Math.sin(k * 3) * .2, Math.cos(k * 1.4) * 3.5); if (fly <= 0) drone.position.set(0, .3, 0); } });
    eggs.push({ obj: disc, fn: () => { if (fly <= 0) { fly = 6; found('drone'); } } });
    const sg = new THREE.Mesh(new THREE.BoxGeometry(1.6, 2.2, 1.6), new THREE.MeshBasicMaterial({ visible: false })); sg.position.set(city.stop.pos.x, 1.4, city.stop.pos.z - 1.2); world.add(sg);
    eggs.push({ obj: sg, fn: () => { const n = 7000 + ((Math.random() * 40) | 0); toast('🚌 ' + n + '번 버스가 곧 도착합니다'); found('bus'); } });
  }
  // 5-b. 팀 공유 스냅샷: 지금 화면 + 날짜·날씨·한 문장·순회 뱃지
  let wantSnap = false;
  const makeSnap = () => { try {
    const c2 = document.createElement('canvas'), W = cv.width, H = cv.height; c2.width = W; c2.height = H; const g = c2.getContext('2d'); g.drawImage(cv, 0, 0);
    const bh = Math.round(H * .17), gr = g.createLinearGradient(0, H - bh, 0, H); gr.addColorStop(0, 'rgba(7,19,41,0)'); gr.addColorStop(1, 'rgba(7,19,41,.88)'); g.fillStyle = gr; g.fillRect(0, H - bh, W, bh);
    const u = Math.max(12, Math.round(W / 46)); g.fillStyle = '#fff'; g.font = '800 ' + u + 'px system-ui,"Malgun Gothic",sans-serif'; g.textBaseline = 'alphabetic';
    const dt = new Date(), wx = o.wx && o.wx.cond ? ' · ' + o.wx.cond + (o.wx.tmin != null ? ' ' + o.wx.tmin + '~' + o.wx.tmax + '°' : '') : '';
    g.fillText('🏢 비바샘 오피스 · ' + dt.getFullYear() + '.' + (dt.getMonth() + 1) + '.' + dt.getDate() + wx, u, H - bh * .52);
    g.font = '600 ' + Math.round(u * .8) + 'px system-ui,"Malgun Gothic",sans-serif'; g.fillText((o.oneLine ? '💡 ' + String(o.oneLine).slice(0, 48) + '   ' : '') + wkText(wkLoad().r.length), u, H - bh * .16);
    c2.toBlob(b => { if (!b) return; const f = new File([b], 'office-' + dt.toISOString().slice(0, 10) + '.png', { type: 'image/png' });
      if (navigator.canShare && navigator.canShare({ files: [f] }) && coarse) { navigator.share({ files: [f], title: '오늘의 사무실' }).catch(() => {}); return; }
      const a = document.createElement('a'); a.href = URL.createObjectURL(b); a.download = f.name; a.rel = 'noopener'; document.body.appendChild(a); a.click(); setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 800); toast('📸 이미지를 저장했어요'); }, 'image/png');
  } catch (e) { toast('이미지를 만들지 못했어요'); } };
  NP.push({ pos: city.stop.pos.clone().setY(4.4), name: '🚏 정류장 · 신문·키워드', fn: () => spot() });
  ['#f472b6', '#38bdf8', '#a3e635', '#fb923c', '#c084fc'].forEach((c, k) => { const p = person(c); p.position.set(-28 + k * 13, 0, 11.4 + (k % 2) * .7); p.userData = { dir: k % 2 ? 1 : -1, v: .9 + k * .15, b: k }; world.add(p); walkers.push(p); slots.push({ g: p, k: 'walk', i: k + 2 }); });
  // 로비 안내 직원(손 흔들기)·방문객(서 있기)
  [[-3.4, 'wave', 4], [3.6, 'idle', 1]].forEach(([x, k, i]) => { const p = new THREE.Group(); p.position.set(x, -.2, 9.3); p.rotation.y = x < 0 ? .5 : -.5; world.add(p); slots.push({ g: p, k, i }); });
  const clouds = []; for (let i = 0; i < 7; i++) { const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex(128, 64, (g, w, h) => { const gr2 = g.createRadialGradient(64, 32, 4, 64, 32, 62); gr2.addColorStop(0, 'rgba(255,255,255,.95)'); gr2.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = gr2; g.fillRect(0, 0, w, h); }), transparent: true, opacity: .55 * (1 - night * .8), depthWrite: false, fog: false })); sp.scale.set(26 + rng() * 14, 9, 1); sp.position.set(-80 + i * 26, 34 + rng() * 12, -50 - rng() * 25); world.add(sp); clouds.push(sp); }
  let fall = null; const cond = o.wx && o.wx.cond ? String(o.wx.cond) : '';
  if (/비|소나기/.test(cond) || /눈/.test(cond)) { const snow = /눈/.test(cond), N = snow ? 500 : 700, pos = new Float32Array(N * (snow ? 3 : 6));
    for (let i = 0; i < N; i++) { const x = (rng() - .5) * 120, y = rng() * 40, z = (rng() - .5) * 80; if (snow) pos.set([x, y, z], i * 3); else pos.set([x, y, z, x - .15, y - 1.2, z], i * 6); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    fall = { snow, N, pos, obj: snow ? new THREE.Points(g, new THREE.PointsMaterial({ color: '#fff', size: .22, transparent: true, opacity: .85 })) : new THREE.LineSegments(g, new THREE.LineBasicMaterial({ color: '#cfe3ff', transparent: true, opacity: .5 })) }; fall.obj.frustumCulled = false; scene.add(fall.obj); }

  /* ===== 컨트롤·라벨 ===== */
  const controls = new OrbitControls(camera, cv);
  controls.enablePan = false; controls.enableDamping = true; controls.dampingFactor = .08; controls.target.copy(OV.t);
  controls.minDistance = 30; controls.maxDistance = 84; controls.minPolarAngle = 1.0; controls.maxPolarAngle = 1.52; controls.minAzimuthAngle = -.9; controls.maxAzimuthAngle = .9; controls.rotateSpeed = .5; controls.zoomSpeed = .7;
  if (coarse) { controls.enableRotate = false; controls.enableZoom = false; cv.style.touchAction = 'pan-y'; }
  controls.addEventListener('start', () => { dragged = false; }); controls.addEventListener('change', () => { dragged = true; });
  let dragged = false;

  const mk = (cls, text, fn, par) => { const b = document.createElement('button'); b.type = 'button'; b.className = cls; b.textContent = text; if (fn) b.addEventListener('click', fn); (par || ui).appendChild(b); return b; };
  const bar = document.createElement('div'); bar.className = 'o3-bar'; ui.appendChild(bar);
  const backBtn = mk('', '← 건물 전경', () => leave(), bar); const title = document.createElement('span'); title.className = 'o3-t'; bar.appendChild(title); backBtn.hidden = title.hidden = true;
  musicUI();
  const hint = document.createElement('div'); hint.className = 'o3-hint'; hint.textContent = '방 이름을 눌러 들어가기 · 끌어서 돌리기'; ui.appendChild(hint);
  const one = document.createElement('div'); one.className = 'o3-one'; one.hidden = !o.oneLine; one.textContent = o.oneLine ? '💡 ' + String(o.oneLine).slice(0, 90) : ''; ui.appendChild(one);   // 오늘의 한 문장
  // 🏅 이번 주 전관 순회: 이번 주에 들어가 본 방 수(이 브라우저에만 저장) — 전부 돌면 뱃지
  const wkKey = (() => { const d = new Date(), t = new Date(Date.UTC(d.getFullYear(), d.getMonth(), d.getDate())), n = t.getUTCDay() || 7; t.setUTCDate(t.getUTCDate() + 4 - n); const y0 = new Date(Date.UTC(t.getUTCFullYear(), 0, 1)); return t.getUTCFullYear() + 'W' + Math.ceil(((t - y0) / 864e5 + 1) / 7); })();
  const wkLoad = () => { try { const v = JSON.parse(localStorage.getItem('o3.wk') || 'null'); return v && v.w === wkKey ? v : { w: wkKey, r: [] }; } catch (e) { return { w: wkKey, r: [] }; } };
  const wkMark = i => { const v = wkLoad(); if (!v.r.includes(i)) v.r.push(i); try { localStorage.setItem('o3.wk', JSON.stringify(v)); } catch (e) { /* 저장 불가 */ } return v.r.length; };
  const wkText = n => '🏅 이번 주 순회 ' + n + '/' + groups.length + (n >= groups.length ? ' 🎉 전관 순회 달성!' : '');
  const wkBadge = () => { hint.textContent = '방 이름을 눌러 들어가기 · ' + wkText(wkLoad().r.length); };
  const roomLabs = rooms.map(r => { const b = mk('o3-lab', '', () => enter(r.i)); const dot = document.createElement('i'); dot.style.background = r.G.color; b.appendChild(dot); b.appendChild(document.createTextNode(r.G.name)); const n = document.createElement('small'); n.textContent = r.G.special ? (r.G.app ? ' 앱' : '') : ' ' + r.G.tabs.length + '개'; b.appendChild(n);
    b.addEventListener('pointerenter', () => { r.hot = 1; }); b.addEventListener('pointerleave', () => { r.hot = 0; }); b.addEventListener('focus', () => { r.hot = 1; }); b.addEventListener('blur', () => { r.hot = 0; }); return b; });
  const npcLabs = NP.filter(n => n.link || n.fn).map(n => { const b = mk('o3-lab o3-npc', n.name, () => (n.fn ? n.fn() : o.go(n.link))); return { b, n }; });
  const spotLabs = [{ b: mk('o3-lab', '📰 오늘의 소식 열기', () => { o.news && o.openNews && o.openNews(); }), pos: city.stop.paperPos }].concat(city.books.map(bk => ({ b: mk('o3-lab', '📖 ' + bk.name, () => enter(bk.idx)), pos: bk.pos })));
  spotLabs.forEach(s => { s.b.hidden = true; });
  // 알림 풍선: 마감 임박·새 업무계획 같은 '오늘 볼 것'을 방 지붕 위에 띄운다(건물 전경에서만)
  const alertLabs = (o.alerts || []).slice(0, 4).map(A => { const b = document.createElement('button'); b.type = 'button'; b.className = 'o3-bl'; b.textContent = '🔔 ' + String(A.text || '').slice(0, 18); b.hidden = true; b.addEventListener('click', () => o.go && o.go(A.tab)); ui.appendChild(b); return { b, i: Math.max(0, Math.min(rooms.length - 1, A.room | 0)) }; });
  const deskLabs = [];
  rooms.forEach(r => r.labels.forEach(L => { const b = mk('o3-lab', '', () => { if (L.app) { o.open && o.open(L.app.url); } else if (!L.t.id.startsWith('__')) o.go(L.t.id); }); b.hidden = true; const dot = document.createElement('i'); dot.style.background = stColor(L.t.state); b.appendChild(dot); b.appendChild(document.createTextNode((L.t.icon || '') + ' ' + L.t.name)); deskLabs.push({ b, L, r }); }));
  // 1. 책상 위 미니 대시: 말풍선에 마우스를 올리면 대표 숫자·신선도 카드
  { const tip = document.createElement('div'); tip.className = 'o3-tip'; tip.hidden = true; ui.appendChild(tip);
    const ST = { 정상: '🟢 최신', 지연: '🟠 갱신 지연', 중단: '🔴 수집 중단', 없음: '⚪ 자료 없음' };
    deskLabs.forEach(({ b, L }) => { if (!L.t || L.app) return; const show = () => { const t = L.t; tip.textContent = ''; const a = document.createElement('div'); a.textContent = (t.icon || '') + ' ' + t.name; const k = document.createElement('b'); k.textContent = t.k || '—'; const s = document.createElement('div'); s.textContent = (t.sub || '') + (t.sub ? ' · ' : '') + (ST[t.state] || t.state || ''); tip.append(a, k, s);
        const rb = b.getBoundingClientRect(), rw = wrap.getBoundingClientRect(); tip.hidden = false; tip.style.left = Math.max(6, Math.min(rw.width - tip.offsetWidth - 6, rb.left - rw.left + rb.width / 2 - tip.offsetWidth / 2)) + 'px'; tip.style.top = Math.max(6, rb.top - rw.top - tip.offsetHeight - 8) + 'px'; };
      b.addEventListener('pointerenter', e => { if (e.pointerType === 'mouse') show(); }); b.addEventListener('pointerleave', () => { tip.hidden = true; }); b.addEventListener('focus', show); b.addEventListener('blur', () => { tip.hidden = true; }); }); }
  // 📸 스냅샷 버튼
  { const sb = document.createElement('button'); sb.type = 'button'; sb.className = 'o3-snp'; sb.textContent = '📸 오늘의 사무실'; sb.setAttribute('aria-label', '오늘의 사무실 이미지 저장'); sb.addEventListener('click', () => { wantSnap = true; }); ui.appendChild(sb); }
  // 7. 안내원(규칙 기반 컨시어지): 안내 데스크 말풍선 → 오늘 뭐부터 볼지 제안
  const cc = document.createElement('div'); cc.className = 'o3-cc'; cc.hidden = true; ui.appendChild(cc);
  function concierge() {
    const hh = new Date().getHours(), hi = hh < 11 ? '좋은 아침이에요' : hh < 17 ? '안녕하세요' : '오늘도 수고 많으셨어요'; cc.textContent = '';
    const p = document.createElement('p'); p.textContent = '🧑‍💼 ' + hi + '! 오늘은 이것부터 보시면 좋아요.'; cc.appendChild(p);
    const x = document.createElement('button'); x.type = 'button'; x.className = 'o3-ccx'; x.textContent = '✕'; x.setAttribute('aria-label', '닫기'); x.addEventListener('click', () => { cc.hidden = true; }); cc.appendChild(x);
    const add = (t, fn) => { const b = document.createElement('button'); b.type = 'button'; b.textContent = t; b.addEventListener('click', () => { cc.hidden = true; fn(); }); cc.appendChild(b); };
    (o.alerts || []).slice(0, 2).forEach(A => add('🔔 ' + String(A.text || '').slice(0, 40), () => o.go && o.go(A.tab)));
    const stale = rooms.filter(r => !r.G.special).map(r => ({ r, n: (r.G.tabs || []).filter(t => t.state && t.state !== '정상').length })).sort((a, b) => b.n - a.n)[0];
    if (stale && stale.n) add('⚠️ ' + stale.r.G.name + ' — 갱신이 필요한 자료 ' + stale.n + '건', () => enter(stale.r.i)); else add('✅ 모든 방의 자료가 최신이에요 — 가장 궁금한 방을 둘러보세요', () => {});
    if (o.news && o.openNews) add('📰 오늘의 소식(신문) 열기', () => o.openNews());
    if (o.links && o.links.today) add('🗞️ 오늘의 판세 보기', () => o.go(o.links.today));
    add('🚏 정류장에서 방별 키워드 보기', () => spot());
    cc.hidden = false;
  }
  const list = document.createElement('div'); list.className = 'o3-list'; list.setAttribute('role', 'group'); list.setAttribute('aria-label', '방 바로가기');
  rooms.forEach(r => { const b = document.createElement('button'); b.type = 'button'; const T0 = (r.G.tabs || []).find(t => t.k) || (r.G.tabs || [])[0], ok = (r.G.tabs || []).filter(t => t.state === '정상').length, n = (r.G.tabs || []).length;
    const nm = document.createElement('b'); nm.textContent = r.G.name; b.appendChild(nm);
    const sp = document.createElement('span'); sp.className = 'o3-cs'; sp.textContent = r.G.special ? (r.G.app ? r.G.app.name : '준비 중') : (T0 ? (T0.icon || '') + ' ' + T0.name + (T0.k ? ' · ' + T0.k : '') : '') + (n ? ' · 최신 ' + ok + '/' + n : ''); b.appendChild(sp);
    b.style.setProperty('--rc', r.G.color); b.addEventListener('click', () => enter(r.i)); list.appendChild(b); }); host.appendChild(list);

  // 🔎 화면 찾기: 화면 이름·대표 숫자로 찾아 바로 열기(이미 불러온 메뉴 이름만 검색 — 외부 전송 없음)
  { const sr = document.createElement('div'); sr.className = 'o3-sr'; const inp = document.createElement('input'); inp.type = 'search'; inp.placeholder = '🔎 화면 찾기 (예: 입찰, 경쟁, 회원)'; inp.setAttribute('aria-label', '화면 찾기'); const ul = document.createElement('ul'); ul.hidden = true; sr.appendChild(inp); sr.appendChild(ul);
    inp.addEventListener('input', () => { const q = inp.value.trim().toLowerCase(); ul.textContent = ''; if (!q) { ul.hidden = true; return; }
      const hits = []; rooms.forEach(r => (r.G.tabs || []).forEach(t => { if ((t.name + ' ' + (t.k || '') + ' ' + (t.sub || '') + ' ' + r.G.name).toLowerCase().includes(q)) hits.push({ r, t }); }));
      hits.slice(0, 7).forEach(({ r, t }) => { const li = document.createElement('li'), b = document.createElement('button'); b.type = 'button'; b.textContent = (t.icon || '') + ' ' + t.name; const em = document.createElement('em'); em.textContent = r.G.name; b.appendChild(em); b.addEventListener('click', () => { inp.value = ''; ul.hidden = true; o.go && o.go(t.id); }); li.appendChild(b); ul.appendChild(li); });
      if (!hits.length) { const li = document.createElement('li'); li.style.cssText = 'padding:7px 10px;opacity:.7;font-size:12.5px'; li.textContent = '찾는 화면이 없어요'; ul.appendChild(li); } ul.hidden = false; });
    host.insertBefore(sr, list); }
  wkBadge();

  /* 카메라 이동 */
  let mode = 'ov', tw = null, cur = -1;
  const camGoal = (to, tt, ms) => { if (reduce) { camera.position.copy(to); controls.target.copy(tt); camera.lookAt(tt); return; } tw = { a: camera.position.clone(), at: controls.target.clone(), b: to.clone(), bt: tt.clone(), t0: performance.now(), ms }; };

  /* 🎵 배경음 선택(기본 꺼짐 — 누르면 재생, 오늘 날씨·시간에 맞는 곡을 추천 표시) */
  function musicUI() {
    const recAt = hh => rainy || snowy ? 'rain' : (hh >= 20 || hh < 6) ? 'cool' : hh < 11 ? 'morning' : hh < 14 ? 'bossa' : hh < 17 ? 'swing' : 'lounge';
    const rec = recAt(hour), opt = { rain: rainy, tempo: (o.alerts || []).length ? 1.06 : 1 };
    const box2 = document.createElement('div'); box2.className = 'o3-mu'; ui.appendChild(box2);
    const btn = document.createElement('button'); btn.type = 'button'; btn.className = 'o3-mub'; btn.setAttribute('aria-haspopup', 'true'); box2.appendChild(btn);
    const pn = document.createElement('div'); pn.className = 'o3-mup'; pn.hidden = true; box2.appendChild(pn);
    const sync = () => { const id = music.id, T = music.tracks.find(x => x.id === id); btn.textContent = id ? '🎵 ' + T.name.replace(/^\S+\s/, '') : '🎵 배경음'; btn.setAttribute('aria-expanded', String(!pn.hidden)); pn.querySelectorAll('button[data-id]').forEach(b => b.classList.toggle('on', b.dataset.id === id)); };
    pn.innerHTML = '<div class="o3-mut">배경음 선택</div>' + music.tracks.map(T => `<button type="button" data-id="${T.id}">${T.name}${T.id === rec ? ' <em>오늘 추천</em>' : ''}</button>`).join('') + '<div class="o3-muv"><span>🔈</span><input type="range" min="0" max="100" value="' + Math.round(music.volume * 100) + '" aria-label="음량"></div><button type="button" data-off="1">⏹ 끄기</button>';
    btn.addEventListener('click', () => { pn.hidden = !pn.hidden; sync(); });
    pn.addEventListener('click', e => { const b = e.target.closest('button'); if (!b) return; if (b.dataset.off) { music.stop(); window.__o3off = 1; } else if (b.dataset.id) { music.play(b.dataset.id, opt); window.__o3pick = 1; } sync(); });
    // 첫 클릭·터치 때 오늘 추천 재즈를 자동 시작(브라우저는 사용자 동작 뒤에만 소리 허용). 끄기를 누르면 다시 켜지 않는다.
    host.addEventListener('pointerdown', () => { if (!music.id && !window.__o3off) { music.play(rec, opt); sync(); } }, { once: true });
    clearInterval(window.__o3mi); window.__o3mi = setInterval(() => { if (dead || !music.id || window.__o3pick) return; const r2 = recAt(new Date().getHours()); if (r2 !== music.id) { music.play(r2, opt); sync(); } }, 300000);   // 시간대가 바뀌면 곡도 자동으로 바꾼다(직접 고른 뒤에는 그대로)
    pn.querySelector('input').addEventListener('input', e => music.setVolume(e.target.value / 100));
    { let held = null; const ro = new ResizeObserver(es => { const w = es[0].contentRect.width; if (w === 0 && music.id) { held = music.id; music.stop(); sync(); } else if (w > 0 && held && !window.__o3off) { music.play(held, opt); held = null; sync(); } }); ro.observe(host); window.__o3ro && window.__o3ro.disconnect(); window.__o3ro = ro; }   // 타일 보기 등으로 숨겨지면 멈추고, 다시 보이면 이어서
    sync();
  }
  function enter(i) { const r = rooms[i]; wkMark(i); wkBadge(); one.hidden = true; cur = i; mode = 'room'; controls.enabled = false; hint.hidden = true; backBtn.hidden = title.hidden = false; title.textContent = wrap.clientWidth < 520 ? r.G.name : (r.G.special ? r.G.name + ' · 화면을 누르면 앱이 열려요' : r.G.name + ' · 책상을 누르면 그 화면이 열려요');
    camGoal(new THREE.Vector3(r.x, 2.9, RD / 2 + 4.6), new THREE.Vector3(r.x, 1.5, -.8), 900); }
  function spot() { mode = 'spot'; cur = -1; one.hidden = true; controls.enabled = false; hint.hidden = true; backBtn.hidden = title.hidden = false; title.textContent = wrap.clientWidth < 520 ? '🚏 버스정류장' : '🚏 버스정류장 · 신문(오늘의 소식)과 방별 키워드 책'; camGoal(city.stop.cam.clone(), city.stop.target.clone(), 900); }
  function leave() { mode = 'ov'; cur = -1; hint.hidden = false; one.hidden = !o.oneLine; backBtn.hidden = title.hidden = true; controls.enabled = true; camGoal(OV.p.clone(), OV.t.clone(), 800); }
  const onKey = e => { if (e.key === 'Escape' && (mode === 'room' || mode === 'spot')) leave(); };
  window.addEventListener('keydown', onKey);

  /* 바닥 클릭으로도 입장 */
  const ray = new THREE.Raycaster(), mv = new THREE.Vector2(); let down = null;
  cv.addEventListener('pointerdown', e => { down = [e.clientX, e.clientY]; });
  cv.addEventListener('pointerup', e => { if (down && Math.hypot(e.clientX - down[0], e.clientY - down[1]) <= 6) { const rcE = cv.getBoundingClientRect(); mv.set(((e.clientX - rcE.left) / rcE.width) * 2 - 1, -((e.clientY - rcE.top) / rcE.height) * 2 + 1); ray.setFromCamera(mv, camera); const he = ray.intersectObjects(eggs.map(x => x.obj), false)[0]; if (he) { const eg = eggs.find(x => x.obj === he.object); down = null; eg && eg.fn(); return; } }
    if (!down || mode !== 'ov') return; const mvd = Math.hypot(e.clientX - down[0], e.clientY - down[1]); down = null; if (mvd > 6) return;
    const rc2 = cv.getBoundingClientRect(); mv.set(((e.clientX - rc2.left) / rc2.width) * 2 - 1, -((e.clientY - rc2.top) / rc2.height) * 2 + 1); ray.setFromCamera(mv, camera);
    const hit = ray.intersectObjects(rooms.map(r => r.floor), false)[0]; if (hit) enter(hit.object.userData.room); });

  /* 크기 */
  let composer = null, bloom = null, tilt = null, slow = 0, lvl = 0, fcount = 0;
  const resize = () => { const w = wrap.clientWidth || 800, h = wrap.clientHeight || 450; const nar = w / h < 1.2; OV.p.set(0, nar ? 14 : 19, nar ? 46 : 50); OV.t.set(0, nar ? 3.6 : 2.6, nar ? -1.5 : 1); if (mode === 'ov' && !tw) { camera.position.copy(OV.p); controls.target.copy(OV.t); camera.lookAt(OV.t); } renderer.setSize(w, h, false); camera.aspect = w / h; camera.fov = w / h >= 1.5 ? 38 : Math.min(62, 2 * Math.atan(Math.tan(19 * Math.PI / 180) * Math.min(2.1, 1.78 / (w / h)) * .85) * 180 / Math.PI);  /* 세로로 긴 화면(모바일)은 시야각을 넓혀 가로 폭이 잘리지 않게 */ camera.updateProjectionMatrix(); if (composer) { composer.setSize(w, h); } };
  if (!low) { composer = new EffectComposer(renderer); composer.addPass(new RenderPass(scene, camera)); bloom = new UnrealBloomPass(new THREE.Vector2(512, 288), .06 + night * .5, .5, .97); composer.addPass(bloom);
    tilt = new ShaderPass({ uniforms: { tDiffuse: { value: null }, amt: { value: 1 }, focus: { value: .52 }, aspect: { value: 1.78 } },
      vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
      fragmentShader: 'uniform sampler2D tDiffuse; uniform float amt, focus, aspect; varying vec2 vUv; void main(){ float d = abs(vUv.y - focus); float b = smoothstep(.2, .65, d) * amt * .006; if (b < .0003) { gl_FragColor = texture2D(tDiffuse, vUv); return; } vec2 s = vec2(b / aspect, b); vec4 c = texture2D(tDiffuse, vUv) * .25; c += texture2D(tDiffuse, vUv + vec2(s.x, 0.)) * .125 + texture2D(tDiffuse, vUv - vec2(s.x, 0.)) * .125; c += texture2D(tDiffuse, vUv + vec2(0., s.y)) * .125 + texture2D(tDiffuse, vUv - vec2(0., s.y)) * .125; c += texture2D(tDiffuse, vUv + s) * .0625 + texture2D(tDiffuse, vUv - s) * .0625 + texture2D(tDiffuse, vUv + vec2(s.x, -s.y)) * .0625 + texture2D(tDiffuse, vUv + vec2(-s.x, s.y)) * .0625; gl_FragColor = c; }' });
    composer.addPass(tilt); composer.addPass(new OutputPass()); }
  resize(); const ro = typeof ResizeObserver !== 'undefined' ? new ResizeObserver(resize) : null; ro && ro.observe(wrap);

  function degrade() {
    if (lvl === 1) { if (tilt) tilt.enabled = false, tilt = null; if (bloom) bloom.strength *= .6; renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.25)); resize(); }
    else if (lvl === 2) { composer = null; renderer.setPixelRatio(1); resize(); sun.shadow.mapSize.set(1024, 1024); sun.shadow.map && sun.shadow.map.dispose(); sun.shadow.map = null; }
    else { sun.castShadow = false; }
  }
  /* 루프 */
  loadChars().then(L => {
    if (dead || !L) return; const NM = { sit: 'sentar', walk: 'andar', wave: 'acenar', idle: 'parado' };
    slots.forEach(s => {
      const src = L[s.i % L.length]; const m = skClone(src.scene);
      m.traverse(n => { if (n.isMesh) { n.castShadow = true; n.receiveShadow = true; n.frustumCulled = false; if (n.material) { n.material = n.material.clone(); n.material.envMapIntensity = .5; } } });
      s.g.children.slice().forEach(c => { s.g.remove(c); c.geometry && c.geometry.dispose(); });
      if (s.k === 'sit') m.position.y = .02;
      s.g.add(m);
      const clip = src.animations.find(a => a.name === NM[s.k]); if (clip) { const mx = new THREE.AnimationMixer(m); const ac = mx.clipAction(clip); ac.time = (s.i * .37) % clip.duration; ac.play(); mixers.push(mx); }
      if (s.st === '지연') { m.rotation.x = .32; m.position.z += .06; const zz = new THREE.Sprite(new THREE.SpriteMaterial({ map: zzzTex(), transparent: true, depthWrite: false })); zz.scale.set(.5, .5, 1); zz.position.set(.1, 1.75, .1); s.g.add(zz); fx.push(now => { zz.position.y = 1.75 + Math.sin(now / 500 + s.i) * .06; }); const mx0 = mixers[mixers.length - 1]; if (mx0) mx0.timeScale = .25; }
      s.g.userData.real = true;
    });
  });
  let raf = 0, visible = true, dead = false, last = performance.now();
  const io = typeof IntersectionObserver !== 'undefined' ? new IntersectionObserver(es => { visible = es[0].isIntersecting; }) : null; io && io.observe(wrap);
  const v3 = new THREE.Vector3();
  /* 말풍선 겹침 방지: 위치를 모았다가 아래쪽부터 확정하고, 겹치면 위로 밀어 올린다 */
  let placed = [], labTick = 0;
  const place = (el, p) => { v3.copy(p).project(camera); if (v3.z > 1) { el.style.display = 'none'; return; } el.style.display = ''; const w = wrap.clientWidth, h = wrap.clientHeight; placed.push({ el, x: (v3.x * .5 + .5) * w, y: (-v3.y * .5 + .5) * h }); };
  const flushLabels = () => {
    labTick++; const GAP = 4, W = wrap.clientWidth, H = wrap.clientHeight, top = mode === 'ov' ? 4 : 50, done = [];
    /* 방 이름표(점이 있는 것)를 먼저 확정하고 나머지는 아래쪽부터. 겹치면 위·아래·옆으로 후보를 옮겨 빈 자리를 찾고, 없으면 잠시 숨긴다 */
    const list = placed.sort((a, b) => ((b.el.firstChild && b.el.firstChild.tagName === 'I') - (a.el.firstChild && a.el.firstChild.tagName === 'I')) || (b.y - a.y));
    list.forEach(L => { if (!L.el._w || labTick % 12 === 0) { L.el._w = L.el.offsetWidth || 90; L.el._h = L.el.offsetHeight || 30; }
      const hw = L.el._w, hh = L.el._h, room = !!(L.el.firstChild && L.el.firstChild.tagName === 'I');
      const clampX = x => Math.min(W - hw / 2 - 4, Math.max(hw / 2 + 4, x));
      const hit = (x, y) => done.some(D => Math.abs(D.x - x) < (D.w + hw) / 2 + 2 && y - hh < D.y + GAP && y > D.y - D.h - GAP);
      const sx = clampX(L.x), step = hh + GAP; let best = null;
      const cands = []; [0, -1, 1, -2, 2, -3, 3].forEach(k => [0, -1, 1].forEach(m => cands.push([sx + m * (hw / 2 + 6), L.y + k * step])));
      for (const [cx, cy] of cands) { const x = clampX(cx), y = Math.min(H - 4, Math.max(top + hh, cy)); if (!hit(x, y)) { best = [x, y]; break; } }
      if (!best) { if (room) best = [sx, Math.max(top + hh, L.y)]; else { L.el.style.opacity = '0'; L.el.style.pointerEvents = 'none'; return; } }
      L.el.style.opacity = ''; L.el.style.pointerEvents = '';
      done.push({ x: best[0], y: best[1], w: hw, h: hh }); L.el.style.transform = `translate(${best[0].toFixed(1)}px,${best[1].toFixed(1)}px) translate(-50%,-100%)`; });
    placed = [];
  };
  function frame(now) {
    raf = requestAnimationFrame(frame); if (dead || document.hidden || !visible) { last = now; return; }
    const dt = Math.min(.05, (now - last) / 1000); last = now;
    if (tw) { const k = Math.min(1, (now - tw.t0) / tw.ms), e = ease(k); camera.position.lerpVectors(tw.a, tw.b, e); controls.target.lerpVectors(tw.at, tw.bt, e); camera.lookAt(controls.target); if (k >= 1) tw = null; }
    else if (mode === 'ov') controls.update();
    if (!reduce) mixers.forEach(mx => mx.update(dt));
    if (!reduce) {
      city.update(dt);
      walkers.forEach(p => { p.position.x += p.userData.dir * p.userData.v * dt; if (!p.userData.real) p.position.y = Math.abs(Math.sin(now / 260 + p.userData.b)) * .06; if (p.position.x > 60) p.position.x = -60; if (p.position.x < -60) p.position.x = 60; p.rotation.y = p.userData.dir > 0 ? Math.PI / 2 : -Math.PI / 2; });
      clouds.forEach(c => { c.position.x += dt * .8; if (c.position.x > 95) c.position.x = -95; });
      if (fall) { const a = fall.pos, st = fall.snow ? 3 : 6; for (let i = 0; i < fall.N; i++) { const j = i * st, d = (fall.snow ? 2.2 : 30) * dt; a[j + 1] -= d; if (!fall.snow) a[j + 4] -= d; if (fall.snow) a[j] += Math.sin(now / 900 + i) * .01; if (a[j + 1] < 0) { const dy = 40; a[j + 1] += dy; if (!fall.snow) a[j + 4] += dy; } } fall.obj.geometry.attributes.position.needsUpdate = true; }
    }
    fx.forEach(f => f(now, dt));
    rooms.forEach(r => { const target = (r.hot || (mode === 'room' && cur === r.i)) ? .35 : 0; r.floorMat.emissiveIntensity += (target - r.floorMat.emissiveIntensity) * Math.min(1, dt * 8); });
    // 라벨 위치
    const inRoom = mode === 'room' || mode === 'spot';
    roomLabs.forEach((b, i) => { b.hidden = inRoom; if (!inRoom) place(b, v3.set(rooms[i].x, RH + .5 + (i % 2) * .95, RD / 2 + .3).clone()); });
    npcLabs.forEach(({ b, n }) => { b.hidden = inRoom; if (!inRoom) place(b, n.pos); });
    deskLabs.forEach(({ b, L, r }) => { const on = mode === 'room' && cur === r.i; b.hidden = !on; if (on) place(b, L.pos); });
    spotLabs.forEach(s => { const on = mode === 'spot'; s.b.hidden = !on; if (on) place(s.b, s.pos); });
    alertLabs.forEach(({ b, i }, n) => { b.hidden = inRoom; if (!inRoom) { v3.set(rooms[i].x, RH + 1.9, 0).project(camera); const w = wrap.clientWidth, h = wrap.clientHeight, bw = b.offsetWidth || 90; b.style.transform = `translate(${Math.min(w - bw - 4, Math.max(4, (v3.x * .5 + .5) * w - bw / 2)).toFixed(1)}px,${Math.max(4, (-v3.y * .5 + .5) * h - 40 - n * 30).toFixed(1)}px)`; } });
    flushLabels();
    if (tilt) { const goal = mode === 'ov' ? 1 : 0; tilt.uniforms.amt.value += (goal - tilt.uniforms.amt.value) * Math.min(1, dt * 5); tilt.enabled = tilt.uniforms.amt.value > .03; }
    // 느린 기기 자동 대응: 평균 프레임이 길면 후처리 → 해상도 → 그림자 순으로 낮춘다
    if (!tw && ++fcount > 30) { slow = slow * .96 + dt * .04; if (fcount > 150 && slow > .036 && lvl < 3) { lvl++; fcount = 60; slow = .02; degrade(); } }
    if (composer) composer.render(); else renderer.render(scene, camera);
    if (wantSnap) { wantSnap = false; makeSnap(); }
  }
  raf = requestAnimationFrame(frame);

  { // 우측 도구 독: 배경음·📸·알림을 한곳에 모아 슬라이드로 연다(장면 위 겹침 방지)
    const snp = ui.querySelector('.o3-snp'), mu = ui.querySelector('.o3-mu'), AL = (o.alerts || []).slice(0, 4);
    if (snp || mu || AL.length) {
      const dk = document.createElement('div'); dk.className = 'o3-dock';
      const tb = document.createElement('button'); tb.type = 'button'; tb.className = 'o3-dk-t'; tb.setAttribute('aria-expanded', 'false'); tb.setAttribute('aria-label', '도구 열기'); tb.innerHTML = '◀<br>도구' + (AL.length ? '<i>' + AL.length + '</i>' : '');
      const pn = document.createElement('div'); pn.className = 'o3-dk-p';
      if (AL.length) { const h = document.createElement('div'); h.className = 'o3-dk-h'; h.textContent = '🔔 오늘 볼 것'; pn.appendChild(h); AL.forEach(A => { const b = document.createElement('button'); b.type = 'button'; b.className = 'o3-dk-a'; b.textContent = String(A.text || '').slice(0, 40); b.addEventListener('click', () => o.go && o.go(A.tab)); pn.appendChild(b); }); }
      if (mu) pn.appendChild(mu); if (snp) pn.appendChild(snp);
      dk.append(tb, pn); ui.appendChild(dk);
      tb.addEventListener('click', e => { e.stopPropagation(); const op = dk.classList.toggle('open'); tb.setAttribute('aria-expanded', String(op)); tb.innerHTML = (op ? '▶' : '◀') + '<br>도구' + (AL.length ? '<i>' + AL.length + '</i>' : ''); tb.setAttribute('aria-label', op ? '도구 닫기' : '도구 열기'); });
    }
  }
  const dispose = () => { dead = true; try { window.__o3ro && window.__o3ro.disconnect(); } catch (e) {} clearInterval(window.__o3mi); const mk = window.__o3made; setTimeout(() => { if (window.__o3made === mk) music.stop(); }, 1200); cancelAnimationFrame(raf); window.removeEventListener('keydown', onKey); ro && ro.disconnect(); io && io.disconnect(); controls.dispose();
    scene.traverse(n => { if (n.geometry) n.geometry.dispose(); const m = n.material; if (m) (Array.isArray(m) ? m : [m]).forEach(x => { x.map && x.map.dispose(); x.dispose(); }); });
    composer && composer.dispose && composer.dispose(); pm.dispose(); renderer.dispose(); try { renderer.forceContextLoss(); } catch (e) { /* 이미 해제 */ } host.textContent = ''; };
  return { dispose, enter, leave, camera, renderer, host };
}
window.office3d = function (host, o) { window.__o3made = Math.random(); return office3d(host, o); };
