import { Group, Scene, PerspectiveCamera, WebGLRenderer, HemisphereLight, DirectionalLight, AnimationMixer, LoopRepeat, Clock, Color, Box3, Vector3, PCFSoftShadowMap, MeshPhysicalMaterial, SRGBColorSpace } from 'three';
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
scene.add(new HemisphereLight(0xffffff, 0xd6e4d9, 1.2));
const sun = new DirectionalLight(0xffffff, 1.7); sun.position.set(2.5, 4, 4); scene.add(sun);
const rim = new DirectionalLight(0xffe6cc, 0.9); rim.position.set(-3, 2.5, -3); scene.add(rim);

function resize(){
  const w = $('stage').clientWidth, h = $('stage').clientHeight;
  renderer.setSize(w, h, false); cam.aspect = w / h; cam.updateProjectionMatrix();
}
addEventListener('resize', resize); resize();

let pip, pivot, mixer, actions = {}, current = null, spin = 0, vel = 0, hop = 0, dragging = false, moved = 0, lastX = 0;
const clock = new Clock();
const t0 = performance.now();

new GLTFLoader().load('pip.glb', gltf => {
  pip = gltf.scene; pivot = new Group(); pivot.add(pip); scene.add(pivot);
  const box = new Box3().setFromObject(pip), size = box.getSize(new Vector3()), ctr = box.getCenter(new Vector3());
  pip.position.sub(ctr);   // centre it inside the pivot
  const dist = (size.y * 0.62) / Math.tan(cam.fov * Math.PI / 360) + size.z;
  cam.position.set(0, size.y * 0.05, dist); cam.lookAt(0, 0, 0);
  ['hat_crown','hat_beanie','glasses_round_L','glasses_round_R'].forEach(n => { const o = pip.getObjectByName(n); if(o) o.visible = false; });
  // soft vinyl-toy look: swap to physical materials with a gentle clearcoat (names kept so fur colours still swap)
  const conv = new Map();
  pip.traverse(o => { if(o.isMesh && o.material){
    const m = o.material; if(!conv.has(m)){
      const glossy = m.name === 'eye' || m.name === 'shine';
      const n = new MeshPhysicalMaterial({color: m.color.clone(), roughness: glossy ? 0.15 : 0.62, metalness: 0, clearcoat: glossy ? 1 : 0.35, clearcoatRoughness: 0.35, sheen: glossy ? 0 : 0.5, sheenRoughness: 0.6, sheenColor: m.color.clone().lerp(new Color('#ffffff'), 0.5)});
      n.name = m.name; conv.set(m, n);
    } o.material = conv.get(m);
    // tail: the exported vertex colour is a soft mask; turn it into a crisp cream tip (fur colour swaps leave the cream alone)
    if(o.geometry && o.geometry.attributes.color && m.name === 'fur'){
      const tm = o.material.clone(); tm.name = 'fur'; tm.vertexColors = true;
      const cream = new Color('#FCF0DB');
      tm.onBeforeCompile = sh => {
        sh.fragmentShader = sh.fragmentShader.replace('#include <color_fragment>',
          'float tipM = smoothstep(0.46, 0.54, vColor.r); diffuseColor.rgb = mix(diffuseColor.rgb, vec3(' + cream.r.toFixed(4) + ',' + cream.g.toFixed(4) + ',' + cream.b.toFixed(4) + '), tipM);');
      };
      o.material = tm;
    }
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
  if(current) current.crossFadeTo(next, 0.35, false);
  current = next;
  document.querySelectorAll('#anims button').forEach(b => b.classList.toggle('on', b.dataset.a === name));
  window.__pipClip = name;
}

// pointer: drag to spin, tap to hop
const cv = $('c');
cv.addEventListener('pointerdown', e => { dragging = true; moved = 0; lastX = e.clientX; vel = 0; cv.setPointerCapture(e.pointerId); });
cv.addEventListener('pointermove', e => { if(!dragging) return; const dx = e.clientX - lastX; lastX = e.clientX; moved += Math.abs(dx); spin += dx * 0.012; vel = dx * 0.012; });
const up = () => { if(!dragging) return; dragging = false; if(moved < 6){ hop = 1; if(current && current === actions.sleep) play('idle'); } };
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
  if(pivot){
    if(!dragging){ spin += vel; vel *= 0.92; if(Math.abs(vel) < 0.0005){ vel = 0; spin += (0 - spin) * 0.03; } }   // ease back to facing you
    pivot.rotation.y = spin;
    if(hop > 0){ hop = Math.max(0, hop - dt * 2.2); const p = Math.sin((1 - hop) * Math.PI); pivot.scale.set(1 + 0.05 * (1 - p), 1 - 0.07 * (1 - p) + 0.08 * p, 1 + 0.05 * (1 - p)); pivot.position.y = p * 0.35; }
    else { pivot.scale.set(1, 1, 1); pivot.position.y = 0; }
  }
  renderer.render(scene, cam);
}
frame();
