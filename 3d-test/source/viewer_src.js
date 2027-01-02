import { Group, Scene, PerspectiveCamera, WebGLRenderer, HemisphereLight, DirectionalLight, AnimationMixer, LoopRepeat, Clock, Color, PCFShadowMap, MeshPhysicalMaterial, SRGBColorSpace } from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';

const $ = id => document.getElementById(id);
const FURS = {classic:['#F08942','Classic'], honey:['#F5AC4A','Honey'], ember:['#DE5F2E','Ember'], cinnamon:['#B8683B','Cinnamon'], arctic:['#ECE6DB','Arctic'], silver:['#A9AEB5','Silver']};
const ACC = [['hat_crown','👑 Crown'], ['hat_beanie','🧢 Beanie'], ['glasses','👓 Glasses']];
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
  const half = Math.tan(cam.fov * Math.PI / 360), d = Math.max(1.42 / half, 1.30 / (half * cam.aspect)) + 0.6;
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
  play('idle');
  let tris = 0; pip.traverse(o => { if(o.isMesh) tris += o.geometry.index ? o.geometry.index.count / 3 : o.geometry.attributes.position.count / 3; });
  say('Loaded in ' + Math.round(performance.now() - t0) + ' ms · ' + Math.round(tris).toLocaleString() + ' triangles · drag to spin, tap to hop');
  $('ui').hidden = false;
  window.__pipReady = true;
}, undefined, err => say('Could not load the model: ' + (err && err.message || err)));

function play(name){
  const next = actions[name]; if(!next || next === current) return;
  next.reset().play();
  if(current) current.crossFadeTo(next, 0.7, false);
  current = next;
  document.querySelectorAll('#anims button').forEach(b => b.classList.toggle('on', b.dataset.a === name));
  window.__pipClip = name;
}

// pointer: drag to spin, tap to hop
const cv = $('c');
cv.addEventListener('pointerdown', e => { dragging = true; moved = 0; lastX = e.clientX; lastT = performance.now(); vel = 0; cv.setPointerCapture(e.pointerId); });
cv.addEventListener('pointermove', e => { if(!dragging) return; const dx = e.clientX - lastX; lastX = e.clientX; moved += Math.abs(dx); spin += dx * 0.012; vel = dx * 0.012; lastT = performance.now(); });
const up = () => { if(!dragging) return; dragging = false; if(performance.now() - lastT > 80) vel = 0; if(moved < 6){ hop = 1; if(current && current === actions.sleep) play('idle'); } };
cv.addEventListener('pointerup', up); cv.addEventListener('pointercancel', () => { dragging = false; });

// UI
$('anims').innerHTML = '<button data-a="idle" class="on">Idle</button><button data-a="sleep">Sleep</button>';
$('anims').addEventListener('click', e => { const b = e.target.closest('button'); if(b) play(b.dataset.a); });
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
});

function frame(){
  requestAnimationFrame(frame);
  if(document.hidden) return;
  const dt = Math.min(clock.getDelta(), 0.05);
  if(mixer) mixer.update(dt);
  const now = performance.now() / 1000;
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
