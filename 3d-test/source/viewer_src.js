import { Vector3, Group, Scene, PerspectiveCamera, WebGLRenderer, HemisphereLight, DirectionalLight, AnimationMixer, LoopRepeat, LoopOnce, Clock, Color, Shape, ExtrudeGeometry, Mesh, MeshStandardMaterial, MeshBasicMaterial, Sprite, SpriteMaterial, CanvasTexture, PCFShadowMap, MeshPhysicalMaterial, SRGBColorSpace } from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';

const $ = id => document.getElementById(id);
const FURS = {classic:['#F08942','Classic'], honey:['#F5AC4A','Honey'], ember:['#DE5F2E','Ember'], cinnamon:['#B8683B','Cinnamon'], arctic:['#ECE6DB','Arctic'], silver:['#A9AEB5','Silver']};
const ACC = [['hat_crown','👑 Crown'], ['hat_beanie','🧢 Beanie'], ['glasses','👓 Glasses']];
// moods and stages use the same names as the real app
const MOODS = {
  neutral:  {label:'Neutral',  clip:'idle',     parts:['Mouth','Philtrum'],     zoom:1,    line:'Ready when you are.'},
  happy:    {label:'Happy',    clip:'happy',    parts:['Mouth','Philtrum'],     zoom:1,    line:"Pip's feeling good. Keep it going!", burst:['Heart', 7]},
  ecstatic: {label:'Ecstatic', clip:'ecstatic', parts:['Mouth_big'],            zoom:1.06, line:'Pip is thrilled. You nailed today!', prop:'confetti', burst:['Star', 16]},
  sleepy:   {label:'Sleepy',   clip:'sleep',    parts:['Mouth','Philtrum'],     zoom:1,    line:'Shh. Pip is asleep.', prop:'zeds'},
  hungry:   {label:'Hungry',   clip:'hungry',   parts:['Mouth_oh'],             zoom:1.06,    line:'Pip is hungry. Log a meal!', prop:'apple'},
  thirsty:  {label:'Thirsty',  clip:'thirsty',  parts:['Mouth_pant','Tongue'],  zoom:1.06, line:'Pip is thirsty. Have some water!', prop:'glass', burst:['Drop', 10]},
  lonely:   {label:'Lonely',   clip:'lonely',   parts:['Mouth_frown','Tear'],   zoom:1.05,    line:'Pip missed you.', prop:'rain', burst:['Heart', 8], tapParts:['Mouth','Philtrum']}
};
const MOUTH_PARTS = ['Mouth','Philtrum','Mouth_big','Mouth_oh','Mouth_frown','Mouth_pant','Tongue','Tear'];
const STAGES = [null,
  {label:'Kit',         size:.74,  head:1.27, tail:.82, zoom:1.00, parts:['Sprout']},
  {label:'Fox',         size:1,    head:1,    tail:1,   zoom:1.00, parts:[]},
  {label:'Spirit Fox',  size:1.02, head:1,    tail:1,   zoom:1.04, parts:['Mark_spirit']},
  {label:'Mystic Fox',  size:1.06, head:1,    tail:1.28,zoom:1.12, parts:['Mark_mystic','Tail2']}];
const STAGE_PARTS = ['Sprout','Mark_spirit','Mark_mystic','Tail2'];
let mood = 'neutral', stage = 2, zoom = 1, zoomTo = 1, headBase = 1;
const info = $('info');
const say = t => { info.textContent = t; };

let renderer;
try{
  renderer = new WebGLRenderer({canvas: $('c'), antialias: true, alpha: true});
}catch(e){ say('3D is not available on this device.'); throw e; }
renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
const scene = new Scene();
const cam = new PerspectiveCamera(32, 1, 0.1, 50);
// bright, warm daylight with one soft shadow so Pip sits on the grass
scene.add(new HemisphereLight(0xffffff, 0xe9dcc4, 2.0));
const sun = new DirectionalLight(0xfff3e0, 2.3); sun.position.set(-2.2, 4.6, 3.6); scene.add(sun);
renderer.shadowMap.enabled = true; renderer.shadowMap.type = PCFShadowMap;
sun.castShadow = true; sun.shadow.mapSize.set(1024, 1024); sun.shadow.radius = 5; sun.shadow.normalBias = 0.03; sun.shadow.bias = -0.0005;
Object.assign(sun.shadow.camera, {left: -1.9, right: 1.9, top: 1.9, bottom: -1.9, near: 1, far: 12}); sun.shadow.camera.updateProjectionMatrix();
const rim = new DirectionalLight(0xffe6cc, 0.9); rim.position.set(-3, 2.5, -3); scene.add(rim);

function resize(){
  const w = $('stage').clientWidth, h = $('stage').clientHeight;
  renderer.setSize(w, h, false); cam.aspect = w / h; cam.updateProjectionMatrix();
}
addEventListener('resize', resize); resize();

let pip, pivot, world, grass = [], mixer, actions = {}, current = null, spin = 0, vel = 0, hop = 0, dragging = false, moved = 0, lastX = 0, lastT = 0;
const clock = new Clock();
const t0 = performance.now();

// world turns when you drag; pivot (just Pip) hops inside it. Pip's feet are at y = 0.
world = new Group(); pivot = new Group(); world.add(pivot); scene.add(world);
function frameShot(){   // fit Pip by height and the field by width, whatever the screen shape
  const half = Math.tan(cam.fov * Math.PI / 360), d = Math.max(1.42 / half, 1.30 / (half * cam.aspect)) * zoom + 0.6;
  cam.position.set(0, 0.98 + d * 0.17, d); cam.lookAt(0, 0.98, 0);
}
addEventListener('resize', frameShot); frameShot();

new GLTFLoader().load('meadow.glb', g => {
  g.scene.traverse(o => { if(o.isMesh){ o.receiveShadow = true; o.castShadow = !/Ground/.test(o.name) && !/Ground/.test(o.parent.name); } });
  for(let i = 0; i < 12; i++) ['Grass_', 'Flower_'].forEach(n => { const o = g.scene.getObjectByName(n + i); if(o) grass.push(o); });
  world.add(g.scene);
}, undefined, () => {});   // Pip still works without the meadow

new GLTFLoader().load('pip.glb', gltf => {
  pip = gltf.scene; pivot.add(pip);
  pip.traverse(o => { if(o.isMesh){ o.castShadow = true; o.receiveShadow = true; } });
  ['hat_crown','hat_beanie','glasses_round_L','glasses_round_R'].forEach(n => { const o = pip.getObjectByName(n); if(o) o.visible = false; });
  // soft vinyl-toy look: swap to physical materials with a gentle clearcoat (names kept so fur colours still swap)
  const conv = new Map();
  pip.traverse(o => { if(o.isMesh && o.material){
    const m = o.material; if(!conv.has(m)){
      const glossy = /^(eye|eye_iris|shine|nose|gem)$/.test(m.name);
      const n = new MeshPhysicalMaterial({color: m.color.clone(), roughness: glossy ? 0.15 : 0.72, metalness: 0, clearcoat: glossy ? 1 : 0.12, clearcoatRoughness: 0.35, sheen: glossy ? 0 : 0.5, sheenRoughness: 0.6, sheenColor: m.color.clone().lerp(new Color('#ffffff'), 0.5)});
      n.name = m.name; conv.set(m, n);
    } o.material = conv.get(m);
  }});
  mixer = new AnimationMixer(pip);
  gltf.animations.forEach(a => { actions[a.name] = mixer.clipAction(a); actions[a.name].setLoop(LoopRepeat, Infinity); });
  headBase = part('Head').scale.x;
  setStage(2); setMood('neutral');
  let tris = 0; pip.traverse(o => { if(o.isMesh) tris += o.geometry.index ? o.geometry.index.count / 3 : o.geometry.attributes.position.count / 3; });
  say('Loaded in ' + Math.round(performance.now() - t0) + ' ms · ' + Math.round(tris).toLocaleString() + ' triangles · drag to spin, tap to say hi');
  $('ui').hidden = false;
  window.__pipReady = true;
}, undefined, err => say('Could not load the model: ' + (err && err.message || err)));

const part = n => pip.getObjectByName(n);
const show = (n, on) => { const o = part(n); if(o) o.visible = on; };
function play(name){
  const next = actions[name]; if(!next || next === current) return;
  reacting = null; next.reset().play(); next.setEffectiveWeight(1);
  if(current) current.crossFadeTo(next, 0.7, false);
  current = next;
  window.__pipClip = name;
}
const mouths = list => MOUTH_PARTS.forEach(n => show(n, list.includes(n)));
let reacting = null, backAt = 0;
function react(){   // one tap, one reaction; it finishes before the next can start
  const c = MOODS[mood], a = actions['tap_' + mood]; if(!a || reacting) return;
  a.setLoop(LoopOnce, 1); a.clampWhenFinished = true; a.reset().play(); a.setEffectiveWeight(1); current.crossFadeTo(a, 0.14, false);
  reacting = a; backAt = a.getClip().duration - 0.22; current = a; window.__pipClip = 'tap_' + mood;
  if(c.tapParts) mouths(c.tapParts);
  P.kick = 1; if(c.burst) burst(...c.burst);
}
function endReaction(){   // settle back into the mood's own loop
  const c = MOODS[mood], a = reacting; reacting = null; const next = actions[c.clip];
  next.reset().play(); next.setEffectiveWeight(1); a.crossFadeTo(next, 0.22, false); current = next; mouths(c.parts); window.__pipClip = c.clip;
}
function setMood(m){
  const c = MOODS[m]; if(!c || !pip) return;
  mood = m; play(c.clip);
  mouths(c.parts); useProp(c.prop); reframe();
  $('line').textContent = c.line;
  document.querySelectorAll('#moods button').forEach(x => { x.classList.toggle('on', x.dataset.m === m); x.setAttribute('aria-pressed', x.dataset.m === m); });
}
function reframe(){ zoomTo = Math.max(STAGES[stage].zoom, MOODS[mood].zoom); }
function dress(){   // stage details step aside for hats that would sit on them
  const hat = n => { const o = part(n); return !!(o && o.visible); };
  STAGE_PARTS.forEach(n => show(n, STAGES[stage].parts.includes(n)));
  if(hat('hat_crown') || hat('hat_beanie')) show('Sprout', false);
  if(hat('hat_beanie')){ show('Mark_spirit', false); show('Mark_mystic', false); }
}
function setStage(n){
  if(!pip) return; const c = STAGES[n]; const grew = n !== stage; stage = n;
  part('Pip').scale.setScalar(c.size); part('Head').scale.setScalar(headBase * c.head);
  ['TailPivot', 'Tail2Pivot'].forEach(t => part(t).scale.setScalar(c.tail));
  pip.traverse(o => { if(o.isMesh && o.material.name === 'tail_tip') o.material.color.set(n === 3 ? '#B8F3E6' : '#FFF1DC'); });
  fx.glow.visible = n >= 3; fx.sparks.visible = n >= 3; fx.night.visible = n === 4;
  reframe(); $('stage').dataset.stage = n; dress(); if(grew) hop = 1;
  document.querySelectorAll('#stages button').forEach(x => { x.classList.toggle('on', +x.dataset.s === n); x.setAttribute('aria-pressed', +x.dataset.s === n); });
}

// 3D props that go with each mood: they pop in, float, and react when Pip is tapped
const P = {node: new Group(), ready: false, kind: null, grow: 0, kick: 0, sets: {}, bits: [], lib: {}};
scene.add(P.node);
const SPOT = new Vector3(.96, 2.40, .1);
const copy = (n, x = 0, y = 0, z = 0, k = 1) => { const o = P.lib[n].clone(); o.position.set(x, y, z); o.scale.setScalar(k); o.visible = true; return o; };
new GLTFLoader().load('props.glb', g => {
  g.scene.updateMatrixWorld(true);
  ['Bubble','Icon_apple','Icon_glass','Zed','RainCloud','Drop','Heart'].forEach(n => { const o = g.scene.getObjectByName(n); o.removeFromParent(); P.lib[n] = new Group(); P.lib[n].add(o); });
  g.scene.traverse(o => { if(o.isMesh) o.castShadow = false; });
  const st = new Group(); st.add(new Mesh(fx.star, new MeshStandardMaterial({color: '#FFC94A', emissive: '#FFB020', emissiveIntensity: .35, roughness: .4}))); P.lib.Star = st;
  const thought = icon => { const s = new Group(); s.position.copy(SPOT); const b = new Group(); b.add(copy('Bubble', 0, 0, -.05, 1.12)); const ic = copy(icon, 0, icon === 'Icon_glass' ? -.035 : -.02, .28, 1.02); b.add(ic); s.add(b, copy('Bubble', -.34, -.36, 0, .22), copy('Bubble', -.46, -.50, .05, .12)); s.userData = {b, ic}; return s; };
  P.sets.apple = thought('Icon_apple'); P.sets.glass = thought('Icon_glass');
  const z = P.sets.zeds = new Group(); for(let i = 0; i < 3; i++) z.add(copy('Zed'));
  const c = P.sets.rain = new Group(); const cl = copy('RainCloud', 0, 0, 0, 1.25); c.add(cl); for(let i = 0; i < 9; i++) c.add(copy('Drop')); c.userData = {cl}; c.position.set(0, 2.58, -.12);
  const k = P.sets.confetti = new Group(); for(let i = 0; i < 9; i++){ const o = copy(i % 3 === 2 ? 'Heart' : 'Star'); k.add(o); }
  Object.values(P.sets).forEach(x => { x.visible = false; P.node.add(x); });
  P.ready = true; useProp(MOODS[mood].prop);
}, undefined, () => {});   // moods still work without the props
function useProp(k){ if(!P.ready) return; if(k !== P.kind) P.grow = 0; P.kind = k || null; for(const n in P.sets) P.sets[n].visible = n === P.kind; }
const headY = () => 1.5 * STAGES[stage].size + (stage === 1 ? .28 : 0) - (/sleepy|hungry|lonely/.test(mood) ? .2 : 0);
function burst(name, n){   // little things fly out of Pip when he reacts
  if(!P.ready) return; const y = headY();
  for(let i = 0; i < n; i++){ const a = i / n * Math.PI * 2 + Math.random() * .5, o = copy(name, Math.cos(a) * .55, y + .1 + Math.sin(a) * .3, .45);
    P.bits.push({o, vx: Math.cos(a) * (.9 + Math.random() * .8), vy: 1.1 + Math.random() * 1.3, vr: (Math.random() - .5) * 7, life: 0, max: .95 + Math.random() * .5, k: (name === 'Star' ? .9 : name === 'Drop' ? 1.5 : .75) * (.7 + Math.random() * .5), g: name === 'Heart' ? .5 : 3.2}); P.node.add(o); }
}
const bounce = t => t >= 1 ? 1 : 1 + Math.pow(2, -9 * t) * Math.sin((t * 9 - .75) * Math.PI * 2 / 3) * 1;   // springy pop
function animateProps(t, dt){
  P.grow = Math.min(1, P.grow + dt * 1.5); P.kick = Math.max(0, P.kick - dt * (P.kind === 'rain' ? .42 : 1.1));
  const pop = Math.max(.001, bounce(P.grow)), kick = P.kick, s = P.sets[P.kind], lift = STAGES[stage].zoom;
  if(s && (P.kind === 'apple' || P.kind === 'glass')){
    const {b, ic} = s.userData, sq = Math.sin(t * 2.1) * .018;
    s.scale.setScalar(pop); s.position.y = SPOT.y * (stage === 4 ? 1.03 : stage === 1 ? .92 : 1) + Math.sin(t * 1.5) * .035;
    b.scale.set(1 + sq + kick * .10 * Math.sin(t * 26), 1 - sq + kick * .10 * Math.cos(t * 26), 1);
    ic.rotation.z = Math.sin(t * 2.4) * .12 + kick * Math.sin(t * 30) * .30; ic.rotation.y = Math.sin(t * 1.2) * .45; ic.position.y = (P.kind === 'glass' ? -.035 : -.02) + Math.abs(Math.sin(t * 2.4)) * .025 + kick * .07;
  }
  if(s && P.kind === 'zeds') s.children.forEach((o, i) => { const u = (t * .30 + i / 3) % 1, e = Math.sin(Math.min(1, u * 1.15) * Math.PI); o.position.set(.52 + u * .62 + Math.sin(t * 1.6 + i * 2) * .06, headY() + .42 + u * .95, .15); o.rotation.set(0, Math.sin(t + i) * .3, -.18 + Math.sin(t * 1.3 + i) * .16); o.scale.setScalar(Math.max(.001, e * (.75 + u * .85) * pop * (1 - kick * .6))); });
  if(s && P.kind === 'rain'){
    const {cl} = s.userData, calm = Math.min(1, kick * 2.2), top = headY() + 1.13;
    s.position.set(Math.sin(t * .7) * .07, top + Math.sin(t * 1.3) * .03 + calm * .12, -.12); cl.scale.set(1.25 * pop * (1 + Math.sin(t * 1.8) * .02) * (1 - calm * .35), 1.25 * pop * (1 - Math.sin(t * 1.8) * .025) * (1 - calm * .35), 1.25 * pop);
    s.children.slice(1).forEach((o, i) => { const u = (t * .95 + i * .37) % 1; o.position.set(((i * 5) % 9 - 4) * .085, -.16 - u * (1.05), .42 + (i % 3) * .07); o.scale.set(1.25, 1.45, 1.25).multiplyScalar(Math.max(.001, (1 - calm) * pop * Math.min(1, u * 8) * Math.min(1, (1 - u) * 6))); });
  }
  if(s && P.kind === 'confetti') s.children.forEach((o, i) => { const u = (t * .42 + i * .311) % 1, a = i / 9 * Math.PI * 2, rr = .95 + .22 * Math.sin(i * 2.4); o.position.set(Math.cos(a) * rr * 1.12, headY() + .15 + Math.sin(a) * .72 + u * .32, -.25 + .3 * Math.sin(i * 1.7)); o.rotation.set(0, t * 2 + i, Math.sin(t * 2 + i) * .4); o.scale.setScalar(Math.max(.001, Math.sin(u * Math.PI) * (i % 3 === 2 ? .5 : .95) * pop)); });
  P.bits = P.bits.filter(b => { b.life += dt; const u = b.life / b.max; if(u >= 1){ b.o.removeFromParent(); return false; } b.vy -= b.g * dt; b.o.position.x += b.vx * dt; b.o.position.y += b.vy * dt; b.o.rotation.z += b.vr * dt; b.o.scale.setScalar(Math.max(.001, b.k * Math.min(1, u * 7) * Math.min(1, (1 - u) * 3))); return true; });
}

// glow, sparkles, stars and moon for the two magic stages
const fx = (() => {
  const starShape = (pts, R, r) => { const h = new Shape(); for(let i = 0; i < pts * 2; i++){ const a = Math.PI * i / pts, q = i % 2 ? r : R; h[i ? 'lineTo' : 'moveTo'](Math.sin(a) * q, Math.cos(a) * q); } h.closePath(); return h; };
  const solid = (h, d) => { const g = new ExtrudeGeometry(h, {depth: d, bevelEnabled: true, bevelSize: d * .35, bevelThickness: d * .35, bevelSegments: 2, curveSegments: 18}); g.center(); return g; };
  const cv2 = document.createElement('canvas'); cv2.width = cv2.height = 128; const x = cv2.getContext('2d'), gr = x.createRadialGradient(64, 64, 4, 64, 64, 64);
  gr.addColorStop(0, 'rgba(220,255,250,.95)'); gr.addColorStop(.45, 'rgba(184,243,230,.45)'); gr.addColorStop(1, 'rgba(184,243,230,0)'); x.fillStyle = gr; x.fillRect(0, 0, 128, 128);
  const glow = new Sprite(new SpriteMaterial({map: new CanvasTexture(cv2), transparent: true, depthWrite: false})); glow.scale.setScalar(4.6); glow.position.set(0, 1.35, -1.9); glow.renderOrder = -1;
  const mint = new MeshBasicMaterial({color: '#F2FFFB'}), gold = new MeshStandardMaterial({color: '#FFC94A', emissive: '#FFB020', emissiveIntensity: .45, roughness: .4});
  const add = (g, geo, mat, list) => list.forEach(([px, py, pz, k], i) => { const m = new Mesh(geo, mat); m.position.set(px, py, pz); m.scale.setScalar(k); m.userData = {y: py, k, p: i * 1.9}; g.add(m); });
  const sparks = new Group(), night = new Group();
  add(sparks, solid(starShape(4, .1, .026), .02), mint, [[-.98, 1.62, .1, 1], [1.0, 1.35, .15, 1.25], [1.08, .78, .2, .7], [-1.06, .95, .25, .75], [1.02, 2.06, -.1, .7]]);
  add(night, solid(starShape(5, .085, .04), .03), gold, [[.50, 2.64, -.1, .8], [1.10, 2.28, -.1, .9], [-.38, 2.62, -.1, .6], [-1.14, 1.92, 0, .65]]);
  const moon = new Shape(); moon.absarc(0, 0, .2, Math.PI * .28, Math.PI * 1.72, false); moon.absarc(.105, 0, .168, Math.PI * 1.60, Math.PI * .40, true); moon.closePath();
  add(night, solid(moon, .045), gold, [[-.96, 2.46, -.15, 1]]); night.children[4].rotation.z = .35; night.children[4].userData.moon = true;
  [glow, sparks, night].forEach(o => { o.visible = false; scene.add(o); });   // these stay put while Pip turns
  return {glow, sparks, night, star: solid(starShape(5, .085, .04), .03)};
})();
function animateFx(t){
  if(fx.glow.visible) fx.glow.scale.setScalar(4.6 + Math.sin(t * 1.4) * .12);
  [fx.sparks, fx.night].forEach(g => { if(g.visible) g.children.forEach(m => { const u = m.userData; m.position.y = u.y + Math.sin(t * 1.1 + u.p) * .035; if(!u.moon) m.scale.setScalar(u.k * (.82 + .22 * Math.sin(t * 2.3 + u.p * 2))); }); });
}

// pointer: drag to spin, tap to say hi
const cv = $('c');
cv.addEventListener('pointerdown', e => { dragging = true; moved = 0; lastX = e.clientX; lastT = performance.now(); vel = 0; cv.setPointerCapture(e.pointerId); });
cv.addEventListener('pointermove', e => { if(!dragging) return; const dx = e.clientX - lastX; lastX = e.clientX; moved += Math.abs(dx); spin += dx * 0.012; vel = dx * 0.012; lastT = performance.now(); });
const up = () => { if(!dragging) return; dragging = false; if(performance.now() - lastT > 80) vel = 0; if(moved < 6) react(); };
cv.addEventListener('pointerup', up); cv.addEventListener('pointercancel', () => { dragging = false; });

// UI
$('moods').innerHTML = Object.entries(MOODS).map(([k, v]) => '<button data-m="' + k + '">' + v.label + '</button>').join('');
$('moods').addEventListener('click', e => { const b = e.target.closest('button'); if(b) setMood(b.dataset.m); });
$('stages').innerHTML = STAGES.slice(1).map((v, i) => '<button data-s="' + (i + 1) + '">' + v.label + '</button>').join('');
$('stages').addEventListener('click', e => { const b = e.target.closest('button'); if(b) setStage(+b.dataset.s); });
$('furs').innerHTML = Object.entries(FURS).map(([k, v]) => '<button data-k="' + k + '" style="background:' + v[0] + '" aria-label="' + v[1] + '"></button>').join('');
$('furs').addEventListener('click', e => {
  const b = e.target.closest('button'); if(!b || !pip) return;
  pip.traverse(o => { if(o.isMesh && o.material && o.material.name === 'fur') o.material.color.set(FURS[b.dataset.k][0]); });
  document.querySelectorAll('#furs button').forEach(x => x.classList.toggle('on', x === b));
});
$('acc').innerHTML = ACC.map(([k, l]) => '<button data-k="' + k + '" aria-pressed="false">' + l + '</button>').join('');
$('acc').addEventListener('click', e => {
  const b = e.target.closest('button'); if(!b || !pip) return;
  const on = b.getAttribute('aria-pressed') !== 'true'; b.setAttribute('aria-pressed', on); b.classList.toggle('on', on);
  (b.dataset.k === 'glasses' ? ['glasses_round_L','glasses_round_R'] : [b.dataset.k]).forEach(n => { const o = pip.getObjectByName(n); if(o) o.visible = on; });
  dress();
});

function frame(){
  requestAnimationFrame(frame);
  if(document.hidden) return;
  const dt = Math.min(clock.getDelta(), 0.05);
  if(mixer) mixer.update(dt);
  if(reacting && reacting.time >= backAt) endReaction();
  const now = performance.now() / 1000;
  animateFx(now); animateProps(now, dt);
  if(Math.abs(zoomTo - zoom) > 0.0005){ zoom += (zoomTo - zoom) * (1 - Math.exp(-dt * 6)); frameShot(); }
  grass.forEach((o, i) => { o.rotation.z = Math.sin(now * 1.3 + i * 1.7) * 0.045; });
  if(pivot){
    if(!dragging){
      spin += vel; vel *= Math.exp(-dt * 7);
      if(Math.abs(vel) < 0.004){            // settled: take the shortest way round to the front, never more than half a turn
        vel = 0; spin -= Math.round(spin / (Math.PI * 2)) * Math.PI * 2;
        spin *= Math.exp(-dt * 5); if(Math.abs(spin) < 0.001) spin = 0;
      }
    }
    window.__pipSpin = spin;
    world.rotation.y = spin;
    if(hop > 0){ hop = Math.max(0, hop - dt * 2.2); const p = Math.sin((1 - hop) * Math.PI); pivot.scale.set(1 + 0.05 * (1 - p), 1 - 0.07 * (1 - p) + 0.08 * p, 1 + 0.05 * (1 - p)); pivot.position.y = p * 0.35; }
    else { pivot.scale.set(1, 1, 1); pivot.position.y = 0; }
  }
  renderer.render(scene, cam);
}
frame();
