import { Group, Scene, PerspectiveCamera, WebGLRenderer, HemisphereLight, DirectionalLight, AnimationMixer, LoopRepeat, Clock, Color, Shape, ExtrudeGeometry, Mesh, MeshStandardMaterial, MeshBasicMaterial, Sprite, SpriteMaterial, CanvasTexture, PCFShadowMap, MeshPhysicalMaterial, SRGBColorSpace } from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';

const $ = id => document.getElementById(id);
const FURS = {classic:['#F08942','Classic'], honey:['#F5AC4A','Honey'], ember:['#DE5F2E','Ember'], cinnamon:['#B8683B','Cinnamon'], arctic:['#ECE6DB','Arctic'], silver:['#A9AEB5','Silver']};
const ACC = [['hat_crown','👑 Crown'], ['hat_beanie','🧢 Beanie'], ['glasses','👓 Glasses']];
// moods and stages use the same names as the real app
const MOODS = {
  neutral:  {label:'Neutral',  clip:'idle',     parts:['Mouth','Philtrum'],          bubble:'',   line:'Ready when you are.'},
  happy:    {label:'Happy',    clip:'happy',    parts:['Mouth','Philtrum'],          bubble:'',   line:"Pip's feeling good. Keep it going!"},
  ecstatic: {label:'Ecstatic', clip:'ecstatic', parts:['Mouth_big'],                 bubble:'✨', line:'Pip is thrilled. You nailed today!'},
  sleepy:   {label:'Sleepy',   clip:'sleep',    parts:['Mouth','Philtrum'],          bubble:'💤', line:'Pip is asleep. Tap to wake him.'},
  hungry:   {label:'Hungry',   clip:'hungry',   parts:['Mouth_oh'],                  bubble:'🍎', line:'Pip is hungry. Log a meal!'},
  thirsty:  {label:'Thirsty',  clip:'thirsty',  parts:['Mouth','Philtrum','Tongue'], bubble:'💧', line:'Pip is thirsty. Have some water!'},
  lonely:   {label:'Lonely',   clip:'lonely',   parts:['Mouth_frown','Tear'],        bubble:'☁️', line:'Pip missed you.'}
};
const MOUTH_PARTS = ['Mouth','Philtrum','Mouth_big','Mouth_oh','Mouth_frown','Tongue','Tear'];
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
  say('Loaded in ' + Math.round(performance.now() - t0) + ' ms · ' + Math.round(tris).toLocaleString() + ' triangles · drag to spin, tap to hop');
  $('ui').hidden = false;
  window.__pipReady = true;
}, undefined, err => say('Could not load the model: ' + (err && err.message || err)));

const part = n => pip.getObjectByName(n);
const show = (n, on) => { const o = part(n); if(o) o.visible = on; };
function play(name){
  const next = actions[name]; if(!next || next === current) return;
  next.reset().play();
  if(current) current.crossFadeTo(next, 0.7, false);
  current = next;
  window.__pipClip = name;
}
function setMood(m){
  const c = MOODS[m]; if(!c || !pip) return;
  mood = m; play(c.clip);
  MOUTH_PARTS.forEach(n => show(n, c.parts.includes(n)));
  const b = $('bubble'); b.textContent = c.bubble; b.classList.toggle('show', !!c.bubble);
  $('line').textContent = c.line;
  document.querySelectorAll('#moods button').forEach(x => { x.classList.toggle('on', x.dataset.m === m); x.setAttribute('aria-pressed', x.dataset.m === m); });
}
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
  zoomTo = c.zoom; $('stage').dataset.stage = n; dress(); if(grew) hop = 1;
  document.querySelectorAll('#stages button').forEach(x => { x.classList.toggle('on', +x.dataset.s === n); x.setAttribute('aria-pressed', +x.dataset.s === n); });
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
  return {glow, sparks, night};
})();
function animateFx(t){
  if(fx.glow.visible) fx.glow.scale.setScalar(4.6 + Math.sin(t * 1.4) * .12);
  [fx.sparks, fx.night].forEach(g => { if(g.visible) g.children.forEach(m => { const u = m.userData; m.position.y = u.y + Math.sin(t * 1.1 + u.p) * .035; if(!u.moon) m.scale.setScalar(u.k * (.82 + .22 * Math.sin(t * 2.3 + u.p * 2))); }); });
}

// pointer: drag to spin, tap to hop
const cv = $('c');
cv.addEventListener('pointerdown', e => { dragging = true; moved = 0; lastX = e.clientX; lastT = performance.now(); vel = 0; cv.setPointerCapture(e.pointerId); });
cv.addEventListener('pointermove', e => { if(!dragging) return; const dx = e.clientX - lastX; lastX = e.clientX; moved += Math.abs(dx); spin += dx * 0.012; vel = dx * 0.012; lastT = performance.now(); });
const up = () => { if(!dragging) return; dragging = false; if(performance.now() - lastT > 80) vel = 0; if(moved < 6){ hop = 1; if(mood === 'sleepy') setMood('neutral'); } };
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
  const now = performance.now() / 1000;
  animateFx(now);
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
