(function(){
const KEY = 'pipTrackerState';
const $ = id => document.getElementById(id);
const pad = n => String(n).padStart(2,'0');
const dayKey = (d = new Date()) => d.getFullYear() + '-' + pad(d.getMonth()+1) + '-' + pad(d.getDate());
function daysBetween(a, b){
const pa = a.split('-').map(Number), pb = b.split('-').map(Number);
return Math.round((Date.UTC(pb[0],pb[1]-1,pb[2]) - Date.UTC(pa[0],pa[1]-1,pa[2])) / 86400000);
}
const xpNeeded = l => 100 + (l-1) * 50;
const CAPS = { feeds:3, plays:3, meals:5, workouts:3 };
const STAGES = [{lvl:1,name:'Kit',icon:'🌱'},{lvl:5,name:'Fox',icon:'🦊'},{lvl:10,name:'Spirit Fox',icon:'✨'},{lvl:20,name:'Mystic Fox',icon:'🌟'}];
const stageOf = l => { let n = 1; STAGES.forEach((s,i) => { if(l >= s.lvl) n = i+1; }); return n; };
const CATS = [['hat','Hats'],['face','Eyewear'],['neck','Neckwear'],['fur','Fur colours'],['bg','Backgrounds']];
const FURS = {
classic:{f:'#F08942',s:'#E57D38',c:'#FDF0DC',t:'#FDF0DC'},
honey:{f:'#F5AC4A',s:'#E4962F',c:'#FFF3DC',t:'#FFF3DC'},
ember:{f:'#DE5F2E',s:'#C44A20',c:'#FDEBD6',t:'#FDEBD6'},
cinnamon:{f:'#B8683B',s:'#A05530',c:'#F7E6D0',t:'#F7E6D0'},
arctic:{f:'#ECE6DB',s:'#D2CBBE',c:'#FFFDF8',t:'#BFD9EA'},
silver:{f:'#A9AEB5',s:'#8F959D',c:'#F0EEEA',t:'#F4F1EC'}
};
const ALWAYS = ['bg','fur'];
const ITEMS = [
{id:'bow', cat:'hat', name:'Star bow', icon:'🎀', cost:60, lvl:1},
{id:'party', cat:'hat', name:'Party hat', icon:'🥳', cost:80, lvl:1},
{id:'beanie', cat:'hat', name:'Cozy beanie', icon:'🧢', cost:120, lvl:2},
{id:'crown', cat:'hat', name:'Gold crown', icon:'👑', cost:300, lvl:4},
{id:'round', cat:'face', name:'Round specs', icon:'👓', cost:90, lvl:1},
{id:'shades', cat:'face', name:'Sunnies', icon:'🕶️', cost:140, lvl:2},
{id:'scarf', cat:'neck', name:'Red scarf', icon:'🧣', cost:100, lvl:1},
{id:'bowtie', cat:'neck', name:'Bow tie', icon:'👔', cost:110, lvl:2},
{id:'classic', cat:'fur', name:'Classic', swatch:'linear-gradient(135deg,#F08942 60%,#FDF0DC 60%)', cost:0, lvl:1},
{id:'honey', cat:'fur', name:'Honey', swatch:'linear-gradient(135deg,#F5AC4A 60%,#FFF3DC 60%)', cost:70, lvl:1},
{id:'ember', cat:'fur', name:'Ember', swatch:'linear-gradient(135deg,#DE5F2E 60%,#FDEBD6 60%)', cost:90, lvl:2},
{id:'cinnamon', cat:'fur', name:'Cinnamon', swatch:'linear-gradient(135deg,#B8683B 60%,#F7E6D0 60%)', cost:90, lvl:2},
{id:'arctic', cat:'fur', name:'Arctic', swatch:'linear-gradient(135deg,#ECE6DB 60%,#BFD9EA 60%)', cost:200, lvl:3},
{id:'silver', cat:'fur', name:'Silver', swatch:'linear-gradient(135deg,#A9AEB5 60%,#F4F1EC 60%)', cost:200, lvl:3},
{id:'forest', cat:'bg', name:'Forest', swatch:'linear-gradient(#2F6B4F,#4C8C68)', cost:0, lvl:1},
{id:'sunset', cat:'bg', name:'Sunset', swatch:'linear-gradient(#B8432F,#E8843C)', cost:150, lvl:2},
{id:'night', cat:'bg', name:'Night sky', swatch:'linear-gradient(#1B1F4B,#3B3F9A)', cost:150, lvl:3},
{id:'meadow', cat:'bg', name:'Meadow', swatch:'linear-gradient(#2E7D4F,#58A55C)', cost:200, lvl:3}
];
function defaults(){
return {
dayKey:'', lastActive:null,
glasses:0, meals:0, workouts:0, feeds:0, plays:0, cal:0, burn:0, questsDone:[],
xp:0, level:1, coins:100,
streak:0, best:0, freezes:0, broke:false, history:{},
owned:['forest','classic'], equipped:{hat:null, face:null, neck:null, fur:'classic', bg:'forest'},
name:'Pip', waterGoal:8, setup:false, theme:'auto', undo:null
};
}
function load(){
let raw = null;
try{ raw = JSON.parse(localStorage.getItem(KEY)); }catch(e){}
const s = defaults();
if(!raw || typeof raw !== 'object') return s;
Object.assign(s, raw);
if(!raw.dayKey){ // state saved by an older version: it stored a date string in `day`
let k = '';
try{ const p = new Date(raw.day); if(!isNaN(p)) k = dayKey(p); }catch(e){}
s.dayKey = k; s.lastActive = k || null;
}
if(!Array.isArray(s.owned) || !s.owned.includes('forest')) s.owned = ['forest'].concat(Array.isArray(s.owned) ? s.owned : []);
s.equipped = Object.assign({hat:null, face:null, neck:null, fur:'classic', bg:'forest'}, s.equipped || {});
if(!Array.isArray(s.questsDone)) s.questsDone = [];
s.level = Math.max(1, s.level|0);
s.best = Math.max(s.best|0, s.streak|0);
if(!s.history || typeof s.history !== 'object' || Array.isArray(s.history)) s.history = {};
const num = (v, d) => (typeof v === 'number' && isFinite(v)) ? v : d;
['xp','coins','streak','best','freezes','glasses','meals','workouts','feeds','plays','cal','burn'].forEach(f => { s[f] = Math.max(0, Math.floor(num(s[f], 0))); });
s.level = Math.min(999, Math.max(1, Math.floor(num(s.level, 1))));
s.broke = !!s.broke;
const clean = {};
Object.keys(s.history).forEach(k => {
const r = s.history[k];
if(/^\d{4}-\d{2}-\d{2}$/.test(k) && r && typeof r === 'object') clean[k] = {w:Math.max(0,num(r.w,0)), m:Math.max(0,num(r.m,0)), c:Math.max(0,num(r.c,0)), b:Math.max(0,num(r.b,0)), k:Math.max(0,num(r.k,0)), q:Math.max(0,num(r.q,0))};
});
s.history = clean;
const ids = ITEMS.map(i => i.id);
s.owned = s.owned.filter(x => ids.includes(x));
if(!s.owned.includes('forest')) s.owned.unshift('forest');
if(!s.owned.includes('classic')) s.owned.unshift('classic');
['hat','face','neck','fur','bg'].forEach(c => { const v = s.equipped[c]; const it = ITEMS.find(i => i.id === v); if(!it || it.cat !== c || !s.owned.includes(v)) s.equipped[c] = c === 'bg' ? 'forest' : c === 'fur' ? 'classic' : null; });
s.questsDone = s.questsDone.filter(q => ['q1','q2','q3','q4'].includes(q));
if(typeof s.name === 'string') s.name = s.name.replace(/[<>&"]/g, '').trim().slice(0, 12);
if(!s.undo || typeof s.undo !== 'object') s.undo = null;
while(s.xp >= xpNeeded(s.level)){ s.xp -= xpNeeded(s.level); s.level++; }
return s;
}
function save(){
if(S.dayKey){
S.history[S.dayKey] = {w:S.glasses, m:S.meals, c:S.cal, b:S.burn, k:S.workouts, q:S.questsDone.length};
const keys = Object.keys(S.history).sort();
while(keys.length > 60) delete S.history[keys.shift()];
}
try{ localStorage.setItem(KEY, JSON.stringify(S)); }catch(e){}
}
const S = load();
if(![6,8,10,12].includes(S.waterGoal)) S.waterGoal = 8;
if(!['auto','light','dark'].includes(S.theme)) S.theme = 'auto';
function applyTheme(t){ const r = document.documentElement; if(t === 'light' || t === 'dark') r.setAttribute('data-theme', t); else r.removeAttribute('data-theme'); }
applyTheme(S.theme);
if(typeof S.name !== 'string' || !S.name.trim()) S.name = 'Pip';
const WG = () => S.waterGoal;
const nm = t => String(t).replace(/\bPip\b/g, S.name);
const notices = [];
function rollover(){
const today = dayKey();
if(S.dayKey === today) return;
const gap = S.lastActive ? daysBetween(S.lastActive, today) : 99;
Object.assign(S, {dayKey:today, glasses:0, meals:0, workouts:0, feeds:0, plays:0, cal:0, burn:0, questsDone:[]});
if(S.streak > 0 && gap > 1){
if(gap === 2 && S.freezes > 0){
S.freezes--;
const y = new Date(); y.setDate(y.getDate() - 1);
S.lastActive = dayKey(y);
notices.push('Streak freeze saved your ' + S.streak + '-day streak ❄️');
} else {
S.streak = 0; S.broke = true;
notices.push('Streak reset. Fresh start today 🌱');
}
}
}
function markActive(){
const today = dayKey();
if(S.lastActive === today) return;
S.streak += 1; S.best = Math.max(S.best, S.streak); S.lastActive = today; S.broke = false;
if(S.streak % 7 === 0 && S.freezes < 2){
S.freezes++;
notices.push(S.streak + '-day streak! You earned a streak freeze ❄️');
}
}
function dailyScore(){
const parts = [S.glasses/WG(), Math.min(S.meals,3)/3, S.workouts > 0 ? 1 : 0, S.questsDone.length/4];
return parts.reduce((a,b) => a+b, 0) / parts.length;
}
const hearts = () => Math.round(dailyScore() * 4);
function computeMood(){
const h = new Date().getHours();
if(S.broke) return 'lonely';
if(h >= 22 || h < 6) return 'sleepy';
const expectWater = Math.max(0, Math.min(WG(), Math.floor((h - 8) / 2 * WG() / 8)));
const hungry = (h >= 12 && S.meals === 0) || (h >= 18 && S.meals < 2);
if(hungry) return 'hungry';
if(S.glasses < expectWater - 1) return 'thirsty';
if(hearts() >= 4) return 'ecstatic';
if(dailyScore() > 0) return 'happy';
return 'neutral';
}
const DKC = '#3F2920', CRC = '#FDF0DC';
const STROKE = 'stroke="'+DKC+'" stroke-width="14" stroke-linecap="round" fill="none"';
const EYE_OPEN = '<ellipse cx="415" cy="522" rx="52" ry="78" fill="'+DKC+'"/><ellipse cx="714" cy="526" rx="54" ry="78" fill="'+DKC+'"/><circle cx="430" cy="482" r="18" fill="'+CRC+'"/><circle cx="730" cy="486" r="18" fill="'+CRC+'"/>';
const EYES = {
open: EYE_OPEN,
happy: '<path d="M345 545 Q415 455 485 545" '+STROKE+'/><path d="M645 550 Q714 460 784 550" '+STROKE+'/>',
sleep: '<path d="M345 515 Q415 575 485 515" '+STROKE+'/><path d="M645 520 Q714 580 784 520" '+STROKE+'/>',
sad: EYE_OPEN.replace(/cy="522"/,'cy="530"').replace(/cy="526"/,'cy="534"')+'<path d="M340 455 Q410 440 485 410" '+STROKE.replace('14','11')+'/><path d="M785 460 Q715 445 645 415" '+STROKE.replace('14','11')+'/><path d="M362 618 Q332 655 362 680 Q392 655 362 618Z" fill="#2DB5A8"/>'
};
const MOUTHS = {
smile: '<path d="M505 662 Q515 694 558 696 Q600 694 611 662" '+STROKE.replace('14','13')+'/>',
big: '<path d="M480 655 Q558 775 636 655 Z" fill="#7A2E2E"/><path d="M515 718 Q558 750 601 718 Q558 690 515 718Z" fill="#FF8A8A"/>',
sleep: '<path d="M518 676 Q558 700 598 676" '+STROKE.replace('14','12')+'/>',
oh: '<ellipse cx="558" cy="695" rx="28" ry="36" fill="#7A2E2E"/><ellipse cx="558" cy="708" rx="14" ry="14" fill="#FF8A8A"/>',
pant: '<path d="M488 655 Q558 690 628 655" '+STROKE.replace('14','13')+'/><path d="M520 672 Q518 742 558 748 Q598 742 596 672Z" fill="#FF8A8A"/><path d="M558 690 V725" stroke="#E56F6F" stroke-width="7" stroke-linecap="round"/>',
frown: '<path d="M505 715 Q558 660 611 715" '+STROKE.replace('14','13')+'/>'
};
const MOOD = {
neutral: {eyes:'open', mouth:'smile', thought:'', line:'Ready when you are. Start with a glass of water?'},
happy: {eyes:'open', mouth:'smile', thought:'', line:"Pip's feeling good. Keep it going!"},
ecstatic: {eyes:'happy', mouth:'big', thought:'✨', line:"Pip is thrilled. You nailed today!"},
sleepy: {eyes:'sleep', mouth:'sleep', thought:'💤', line:"Pip is asleep. Anything you log still counts."},
hungry: {eyes:'open', mouth:'oh', thought:'🍎', line:'Pip is hungry. Log a meal!'},
thirsty: {eyes:'open', mouth:'pant', thought:'💧', line:'Pip is thirsty. Have some water!'},
lonely: {eyes:'sad', mouth:'frown', thought:'☁️', line:'Pip missed you. Do one thing to start a new streak.'}
};
const VB_STD = '110 -70 1060 1300', VB_MYSTIC = '-60 -100 1260 1320';
const ART_VB = {bow:'330 90 450 260', party:'380 -80 350 410', beanie:'225 30 660 420', crown:'320 20 470 300', round:'225 410 680 230', shades:'235 440 655 220', scarf:'270 760 550 350', bowtie:'350 790 390 170'};
function itemArt(it){
const g = document.querySelector('#petSvg .acc[data-id="' + it.id + '"]');
if(!g || !ART_VB[it.id]) return it.icon;
const c = g.cloneNode(true); c.style.display = '';
return '<svg class="pv" viewBox="' + ART_VB[it.id] + '" aria-hidden="true">' + c.outerHTML + '</svg>';
}
function renderPet(){
const svg = $('petSvg');
let hat = false;
document.querySelectorAll('#petSvg .acc').forEach(g => {
const id = g.dataset.id;
const on = (S.equipped.hat === id || S.equipped.face === id || S.equipped.neck === id);
g.style.display = on ? '' : 'none';
if(on && id === S.equipped.hat) hat = true;
});
svg.classList.toggle('has-hat', hat);
const fc = FURS[S.equipped.fur] || FURS.classic;
svg.style.setProperty('--fur', fc.f); svg.style.setProperty('--fur2', fc.s); svg.style.setProperty('--cr', fc.c); svg.style.setProperty('--tip', fc.t);
$('hero').dataset.bg = S.equipped.bg || 'forest';
const st = stageOf(S.level);
$('petWrap').dataset.stage = st;
document.querySelectorAll('#petSvg .evo').forEach(g => { g.style.display = (st >= +g.dataset.min && st <= +(g.dataset.max || 9)) ? '' : 'none'; });
svg.setAttribute('viewBox', st >= 4 ? VB_MYSTIC : VB_STD);
const kit = st === 1;
$('tailG').setAttribute('transform', kit ? 'translate(400,595) scale(.5)' : '');
$('bodyG').setAttribute('transform', kit ? 'translate(155,338) scale(.72)' : '');
$('headG').setAttribute('transform', kit ? 'translate(0,114)' : '');
}
function renderMood(){
const m = computeMood(), c = MOOD[m];
$('petWrap').dataset.mood = m;
$('eyes').innerHTML = EYES[c.eyes];
$('mouth').innerHTML = MOUTHS[c.mouth];
const t = $('thought'); t.textContent = c.thought; t.classList.toggle('show', !!c.thought);
$('moodLine').textContent = nm(c.line);
const n = hearts();
$('hearts').textContent = '❤️'.repeat(n) + '🤍'.repeat(4-n);
$('hearts').setAttribute('aria-label', n + ' of 4 hearts today');
}
function renderHUD(){
$('streakCount').textContent = S.streak;
$('freezeChip').textContent = S.freezes > 0 ? '❄️' + S.freezes : '';
$('coinCount').textContent = S.coins;
const need = xpNeeded(S.level);
$('lvlLabel').textContent = 'Level ' + S.level + ' · ' + STAGES[stageOf(S.level)-1].name;
$('xpText').textContent = S.xp + ' / ' + need + ' XP';
$('xpFill').style.width = Math.min(100, S.xp / need * 100) + '%';
$('waterValue').textContent = (S.glasses * 8) + ' oz';
$('calValue').textContent = S.cal;
$('mealLabel').textContent = 'Calories eaten · ' + S.meals + (S.meals === 1 ? ' meal' : ' meals');
$('burnValue').textContent = S.burn;
const gr = $('glassRow');
if(gr.children.length !== WG()){
gr.innerHTML = '';
for(let i = 0; i < WG(); i++){
const g = document.createElement('button');
g.className = 'glass'; g.setAttribute('aria-label', 'Glass ' + (i+1));
g.addEventListener('click', addWater);
gr.appendChild(g);
}
}
[...gr.children].forEach((g,i) => g.classList.toggle('filled', i < S.glasses));
document.querySelectorAll('.quest-card').forEach(c => {
const done = S.questsDone.includes(c.dataset.quest);
c.classList.toggle('done', done); c.disabled = done;
});
const qd = S.questsDone.length;
$('questCount').textContent = qd + ' / 4';
const pg = (id, t, v, max) => { $(id).style.width = Math.min(100, v / max * 100) + '%'; $(t).textContent = Math.min(v, max) + '/' + max; };
pg('pgWater', 'pgWaterT', S.glasses, WG()); pg('pgMeal', 'pgMealT', S.meals, 3); pg('pgMove', 'pgMoveT', S.workouts, 1);
const TIPS = [['🚰','Drink a glass before each meal. Pip loves a full water row.'],['🥦','Log meals right after eating. It takes five seconds and keeps your streak safe.'],['🚶','A ten-minute walk counts. Log it as a workout and watch Pip perk up.'],['😴','Sleep is a quest too. Tap it when you wake up feeling rested.'],['🎾','Playing with Pip raises its mood. Three plays a day is the limit.'],['🧢','Saving coins? The Shop has new hats that change how Pip looks.'],['🔥','Log something every day. Streak freezes cover one missed day.']];
const tp = TIPS[Math.floor(Date.now() / 86400000) % TIPS.length];
$('tipEmoji').textContent = tp[0]; $('tipText').textContent = nm(tp[1]);
$('petName').textContent = S.name; $('takeCare').textContent = nm('Take care of Pip'); $('tipTitle').textContent = nm("Pip's tip");
$('petSvg').setAttribute('aria-label', 'Pet ' + S.name);
const ub = $('undoBar'), canUndo = !!(S.undo && S.undo.day === S.dayKey && S.undo.label);
ub.hidden = !canUndo; if(canUndo) ub.textContent = '↩ Undo: ' + S.undo.label;
$('waterLabel').textContent = 'Water — goal ' + (WG() * 8) + ' oz (tap a glass)';
document.querySelector('[data-quest="q1"] .quest-title').textContent = 'Drink ' + WG() + ' glasses';
METRICS.water.goal = WG() * 8;
const fl = CAPS.feeds - S.feeds, pl = CAPS.plays - S.plays;
$('feedLeft').textContent = fl + ' left'; $('playLeft').textContent = pl + ' left';
$('btnFeed').classList.toggle('spent', fl <= 0); $('btnPlay').classList.toggle('spent', pl <= 0);
}
let shopTab = 'shop';
function itemCard(it){
const closet = shopTab === 'closet';
const owned = S.owned.includes(it.id), eq = S.equipped[it.cat] === it.id;
const prev = it.swatch ? '<div class="swatch" style="background:' + it.swatch + '"></div>' : '<div class="prev">' + itemArt(it) + '</div>';
let btn;
if(closet){
if(eq) btn = ALWAYS.includes(it.cat) ? '<button class="btn-item on" disabled>Equipped ✓</button>' : '<button class="btn-item on" data-act="equip" data-id="' + it.id + '">Take off</button>';
else btn = '<button class="btn-item equip" data-act="equip" data-id="' + it.id + '">Equip</button>';
} else if(owned) btn = '<button class="btn-item on" disabled>Owned ✓</button>';
else if(S.level < it.lvl) btn = '<button class="btn-item" disabled>🔒 Level ' + it.lvl + '</button>';
else if(S.coins < it.cost) btn = '<button class="btn-item" disabled>🪙 ' + it.cost + '</button><div class="need">Need ' + (it.cost - S.coins) + ' more</div>';
else btn = '<button class="btn-item" data-act="buy" data-id="' + it.id + '">Buy · 🪙 ' + it.cost + '</button>';
return '<div class="item">' + prev + '<div class="nm">' + it.name + '</div>' + btn + '</div>';
}
function renderShop(){
const closet = shopTab === 'closet';
$('tabShop').classList.toggle('on', !closet); $('tabCloset').classList.toggle('on', closet);
$('tabShop').setAttribute('aria-selected', !closet); $('tabCloset').setAttribute('aria-selected', closet);
let html = '';
CATS.forEach(([cat,label]) => {
const list = ITEMS.filter(i => i.cat === cat && (!closet || S.owned.includes(i.id)));
if(list.length) html += '<div class="cat-label">' + label + '</div><div class="item-grid">' + list.map(itemCard).join('') + '</div>';
});
if(closet && S.owned.length <= 1) html += '<div class="hint">Only the forest so far. Earn coins from water, meals, workouts and quests, then visit the Shop.</div>';
$('shopBody').innerHTML = html;
}
const METRICS = {
water:{unit:'oz', get:h => h.w * 8, goal:64},
cal: {unit:'kcal', get:h => h.c},
burn: {unit:'kcal', get:h => h.b}
};
let metric = 'water', selDay = null;
const parseKey = k => { const p = k.split('-').map(Number); return new Date(p[0], p[1]-1, p[2]); };
const fmtDay = k => parseKey(k).toLocaleDateString('en-US', {weekday:'short', month:'short', day:'numeric'});
function lastDays(n){
const out = [];
for(let i = n-1; i >= 0; i--){ const d = new Date(); d.setDate(d.getDate() - i); out.push(dayKey(d)); }
return out;
}
function renderStats(){
const keys = lastDays(7), m = METRICS[metric], today = keys[6];
const vals = keys.map(k => S.history[k] ? m.get(S.history[k]) : 0);
if(!selDay || !keys.includes(selDay)) selDay = today;
$('chartCard').dataset.m = metric;
document.querySelectorAll('#metricSeg button').forEach(b => {
const on = b.dataset.m === metric; b.classList.toggle('on', on); b.setAttribute('aria-pressed', on);
});
const max = Math.max(...vals, m.goal || 0, 1) * 1.12;
let bars = '', axis = '';
keys.forEach((k,i) => {
const v = vals[i], pct = v > 0 ? Math.max(v / max * 100, 2) : 0;
bars += '<button class="bar-col" data-k="' + k + '" aria-label="' + fmtDay(k) + ': ' + v + ' ' + m.unit + '"><span class="bar" style="height:' + pct + '%"></span></button>';
axis += '<span class="' + (k === selDay ? 'sel' : '') + (k === today ? ' today' : '') + '">' + 'SMTWTFS'[parseKey(k).getDay()] + '</span>';
});
const goal = m.goal ? '<div class="goal" style="bottom:' + (m.goal / max * 100) + '%"><span>Goal ' + m.goal + '</span></div>' : '';
$('plot').innerHTML = goal + '<div class="bars">' + bars + '</div>';
$('axis').innerHTML = axis;
const si = keys.indexOf(selDay);
$('chartBig').textContent = vals[si] + ' ' + m.unit;
$('chartSub').textContent = (selDay === today ? 'Today · ' : '') + fmtDay(selDay);
$('chartEmpty').hidden = !vals.every(v => v === 0);
$('chartTable').innerHTML = '<tr><th>Day</th><th>' + ({water:'Water',cal:'Calories',burn:'Burned'})[metric] + ' (' + m.unit + ')</th></tr>' +
keys.map((k,i) => '<tr><td>' + fmtDay(k) + '</td><td>' + vals[i] + '</td></tr>').join('');
const act = keys.filter(k => { const h = S.history[k]; return h && (h.w > 0 || h.m > 0 || h.k > 0 || h.q > 0); });
const workouts = keys.reduce((a,k) => a + (S.history[k] ? S.history[k].k : 0), 0);
const card = (v, l) => '<div class="stat-card"><div class="stat-value">' + v + '</div><div class="stat-label">' + l + '</div></div>';
$('hiGrid').innerHTML = card(S.streak + (S.streak === 1 ? ' day' : ' days'), 'Current streak') + card(S.best + (S.best === 1 ? ' day' : ' days'), 'Best streak') +
card(act.length + ' / 7', 'Active days this week') + card(workouts, 'Workouts this week');
const st = stageOf(S.level);
$('evoTrack').innerHTML = STAGES.map((s,i) => {
const n = i + 1, cls = n < st ? 'done' : n === st ? 'now' : 'locked';
return '<div class="evo-node ' + cls + '"><div class="evo-dot">' + (n < st ? '✓' : n === st ? s.icon : '🔒') + '</div><div class="evo-name">' + s.name + '</div><div class="evo-lvl">Lv ' + s.lvl + '</div></div>';
}).join('');
const nx = STAGES[st];
$('evoNext').textContent = nx ? 'Next: ' + nx.name + ' at level ' + nx.lvl + ' (' + (nx.lvl - S.level) + ' level' + (nx.lvl - S.level === 1 ? '' : 's') + ' to go)' : 'Pip has reached its final form.';
}
/* ---------- week review + streak calendar ---------- */
const actN = k => { const h = S.history[k]; return h ? (h.w > 0) + (h.m > 0) + (h.k > 0) + (h.q > 0) : 0; };
function daysBack(n, from){
const out = [];
for(let i = n-1; i >= 0; i--){ const d = new Date(); d.setDate(d.getDate() - from - i); out.push(dayKey(d)); }
return out;
}
function renderWeek(){
const cur = daysBack(7, 0), prev = daysBack(7, 7);
const sum = (keys, f) => keys.reduce((a,k) => a + (S.history[k] ? S.history[k][f] : 0), 0);
const act = keys => keys.filter(k => actN(k) > 0).length;
const a = act(cur), pa = act(prev);
let best = null;
cur.forEach(k => { if(actN(k) > 0 && (!best || actN(k) >= actN(best))) best = k; });
const msg = a === 7 ? 'A perfect week! Pip is beaming.' : a >= 5 ? 'Strong week. Pip is proud of you.' : a >= 3 ? 'Nice rhythm. A couple more active days and it is a great week.' : a >= 1 ? 'A start is a start. Try for one small thing each day.' : 'Nothing logged yet this week. One glass of water gets things going.';
const d = a - pa;
const vs = pa === 0 && a === 0 ? '' : d > 0 ? 'Up ' + d + (d === 1 ? ' active day' : ' active days') + ' from the week before.' : d < 0 ? 'Down ' + (-d) + (d === -1 ? ' active day' : ' active days') + ' from the week before.' : 'Same number of active days as the week before.';
const chip = (v, l) => '<div class="week-chip"><b>' + v + '</b><span>' + l + '</span></div>';
$('weekCard').innerHTML = '<div class="week-msg">' + nm(msg) + '</div><div class="week-grid">' +
chip(a + '/7', 'Active days') + chip(sum(cur,'w'), 'Glasses') + chip(sum(cur,'m'), 'Meals') + chip(sum(cur,'k'), 'Workouts') + '</div>' +
'<div class="week-foot">' + (best ? 'Best day: ' + fmtDay(best) + '. ' : '') + vs + '</div>';
}
let calMonth = null, calSel = null;
function renderCal(){
const now = new Date(), today = dayKey(now);
if(!calMonth) calMonth = new Date(now.getFullYear(), now.getMonth(), 1);
if(!calSel) calSel = today;
const y = calMonth.getFullYear(), m = calMonth.getMonth();
$('calTitle').textContent = calMonth.toLocaleDateString('en-US', {month:'long', year:'numeric'});
$('calDow').innerHTML = 'SMTWTFS'.split('').map(c => '<span>' + c + '</span>').join('');
const first = new Date(y, m, 1).getDay(), count = new Date(y, m + 1, 0).getDate();
const keys = Object.keys(S.history).sort();
const earliest = keys.length ? parseKey(keys[0]) : now;
const isCur = y === now.getFullYear() && m === now.getMonth();
$('calNext').disabled = isCur;
$('calPrev').disabled = y * 12 + m <= earliest.getFullYear() * 12 + earliest.getMonth();
let html = '';
for(let i = 0; i < first; i++) html += '<span class="cal-day blank"></span>';
for(let d = 1; d <= count; d++){
const dt = new Date(y, m, d), k = dayKey(dt), n = actN(k), future = k > today;
const p = new Date(y, m, d - 1), nx = new Date(y, m, d + 1);
const run = n > 0 && (actN(dayKey(p)) > 0 || (dayKey(nx) <= today && actN(dayKey(nx)) > 0));
const cls = 'cal-day' + (future ? ' future' : ' lv' + n) + (run ? ' run' : '') + (k === today ? ' today' : '') + (k === calSel ? ' sel' : '');
html += '<button class="' + cls + '" data-k="' + k + '"' + (future ? ' disabled' : '') + ' aria-label="' + fmtDay(k) + ': ' + (n ? n + ' of 4 goals touched' : 'nothing logged') + '">' + d + '</button>';
}
$('calGrid').innerHTML = html;
const h = S.history[calSel];
$('calDetail').textContent = fmtDay(calSel) + ' · ' + (h && actN(calSel) ? '💧 ' + h.w + (h.w === 1 ? ' glass' : ' glasses') + ' · 🍽️ ' + h.m + (h.m === 1 ? ' meal' : ' meals') + ' · 💪 ' + h.k + (h.k === 1 ? ' workout' : ' workouts') + ' · ✅ ' + h.q + (h.q === 1 ? ' quest' : ' quests') : 'Nothing logged');
}
$('calPrev').addEventListener('click', () => { calMonth = new Date(calMonth.getFullYear(), calMonth.getMonth() - 1, 1); renderCal(); });
$('calNext').addEventListener('click', () => { calMonth = new Date(calMonth.getFullYear(), calMonth.getMonth() + 1, 1); renderCal(); });
$('calGrid').addEventListener('click', e => { const b = e.target.closest('.cal-day[data-k]'); if(b && !b.disabled){ calSel = b.dataset.k; renderCal(); } });
function renderAll(){ renderPet(); renderHUD(); renderMood(); renderShop(); renderStats(); renderWeek(); renderCal(); }
let toastTimer;
function toast(msg, ms){
const t = $('toast'); t.textContent = nm(msg); t.classList.add('show');
clearTimeout(toastTimer); toastTimer = setTimeout(() => t.classList.remove('show'), ms || 1700);
}
function flushNotices(){
if(!notices.length) return;
const msg = notices.shift();
toast(msg, 2600);
setTimeout(flushNotices, 2900);
}
function bounce(){
const p = $('petSvg'); p.classList.remove('bounce'); void p.getBoundingClientRect(); p.classList.add('bounce');
}
function sparkle(emoji){
const s = document.createElement('span');
s.className = 'sparkle'; s.textContent = emoji;
s.style.left = (30 + Math.random() * 120) + 'px'; s.style.top = (20 + Math.random() * 50) + 'px';
$('petWrap').appendChild(s); setTimeout(() => s.remove(), 1000);
}
function reward(xp, coins){
markActive();
S.coins += coins; S.xp += xp;
let leveled = 0; const stageBefore = stageOf(S.level);
while(S.xp >= xpNeeded(S.level)){ S.xp -= xpNeeded(S.level); S.level++; S.coins += 50; leveled = S.level; }
const evolved = stageOf(S.level) > stageBefore;
save(); renderPet(); renderHUD(); renderMood(); renderShop(); renderStats(); renderWeek(); renderCal(); bounce();
if(evolved) evolveFx();
if(leveled) showLevelUp(leveled, evolved); else flushNotices();
}
function evolveFx(){
const w = $('petWrap'); w.classList.remove('evolving'); void w.offsetWidth; w.classList.add('evolving');
setTimeout(() => w.classList.remove('evolving'), 1800);
for(let i = 0; i < 5; i++) setTimeout(() => sparkle('✨'), i * 160);
}
function showLevelUp(l, evolved){
const unlocks = ITEMS.filter(i => i.lvl === l && i.cost > 0).map(i => i.name);
const name = STAGES[stageOf(l)-1].name;
$('lvlEmoji').textContent = evolved ? '🌟' : '🎉';
$('lvlTitle').textContent = nm(evolved ? 'Pip evolved!' : 'Level ' + l + '!');
$('lvlMsg').textContent = nm(evolved ? 'Pip is now a ' + name + '. ' : '') + '+50 coins.' + (unlocks.length ? ' Now in the shop: ' + unlocks.join(', ') + '.' : ' Keep it up!');
$('levelOverlay').classList.add('show');
$('lvlClose').focus();
}
function closeModal(){ $('levelOverlay').classList.remove('show'); flushNotices(); }
/* ---------- undo ---------- */
const UNDO_FIELDS = ['glasses','meals','workouts','feeds','plays','cal','burn','questsDone','xp','level','coins','streak','best','lastActive','freezes','broke'];
function snap(label){
const st = {}; UNDO_FIELDS.forEach(f => { st[f] = JSON.parse(JSON.stringify(S[f])); });
S.undo = {day:S.dayKey, label:label, st:st};
}
function doUndo(){
const u = S.undo;
if(!u || u.day !== S.dayKey || !u.st){ S.undo = null; save(); renderHUD(); return; }
UNDO_FIELDS.forEach(f => { if(u.st[f] !== undefined) S[f] = JSON.parse(JSON.stringify(u.st[f])); });
S.undo = null; save(); renderAll(); toast('Undone ↩');
}
$('undoBar').addEventListener('click', doUndo);
function addWater(){
if(S.glasses >= WG()){ toast('Water goal reached 💧'); return; }
snap('Water glass'); S.glasses++; reward(3, 2); toast('+8 oz water 💧');
}
function addMeal(c){
if(S.meals >= CAPS.meals){ toast('That is plenty of meals for today 🍽️'); return; }
snap('Meal · ' + c + ' kcal'); S.meals++; S.cal += c; reward(20, 5); toast('Meal logged · ' + c + ' kcal · +20 XP');
}
function addWorkout(c){
if(S.workouts >= CAPS.workouts){ toast('Great effort. Rest up for today 💪'); return; }
snap('Workout · ' + c + ' kcal'); S.workouts++; S.burn += c; reward(25, 10); toast('Workout logged · ' + c + ' kcal · +25 XP');
}
const LOG = {
meal:{emoji:'🍽️', title:'Log a meal', label:'Calories eaten', def:210, max:5000, chips:[150,300,500,800], fn:addMeal},
workout:{emoji:'💪', title:'Log a workout', label:'Calories burned', def:90, max:3000, chips:[50,100,200,300], fn:addWorkout}
};
let logKind = null;
function openLog(kind){
if(kind === 'meal' && S.meals >= CAPS.meals){ toast('That is plenty of meals for today 🍽️'); return; }
if(kind === 'workout' && S.workouts >= CAPS.workouts){ toast('Great effort. Rest up for today 💪'); return; }
logKind = kind; const c = LOG[kind];
$('logEmoji').textContent = c.emoji; $('logTitle').textContent = c.title; $('logLbl').textContent = c.label + ' (kcal)';
$('logIn').value = ''; $('logIn').max = c.max; $('logErr').textContent = '';
$('logChips').innerHTML = c.chips.map(n => '<button type="button" data-n="' + n + '">' + n + '</button>').join('');
$('logQuick').textContent = 'Skip, use ' + c.def + ' kcal';
$('logOverlay').classList.add('show'); $('logIn').focus();
}
function closeLog(){ $('logOverlay').classList.remove('show'); logKind = null; }
function submitLog(useDef){
if(!logKind) return;
const c = LOG[logKind]; const raw = $('logIn').value.trim();
const v = useDef ? c.def : Number(raw);
if(!useDef && (!raw || !Number.isInteger(v) || v < 1)){ $('logErr').textContent = 'Enter a whole number, or skip to use ' + c.def + '.'; return; }
if(v > c.max){ $('logErr').textContent = 'That looks too high. The limit is ' + c.max + ' kcal.'; return; }
const fn = c.fn; closeLog(); fn(v);
}
$('logSave').addEventListener('click', () => submitLog(false));
$('logQuick').addEventListener('click', () => submitLog(true));
$('logCancel').addEventListener('click', closeLog);
$('logIn').addEventListener('keydown', e => { if(e.key === 'Enter') submitLog(false); });
$('logChips').addEventListener('click', e => { const b = e.target.closest('button[data-n]'); if(b){ $('logIn').value = b.dataset.n; $('logErr').textContent = ''; } });
document.addEventListener('keydown', e => { if(e.key === 'Escape' && $('logOverlay').classList.contains('show')) closeLog(); });
function feed(){
if(S.feeds >= CAPS.feeds){ toast('Pip is full for today 🍎'); return; }
const hungry = computeMood() === 'hungry';
snap('Snack'); S.feeds++; reward(8, 0);
toast(hungry ? 'Yum! Pip still wants you to log a real meal 🍎' : 'Pip loved that snack 🍎 +8 XP', hungry ? 2400 : 1700);
}
function play(){
if(S.plays >= CAPS.plays){ toast('Pip is tired out for today 🎾'); return; }
snap('Playtime'); S.plays++; reward(6, 0); toast('Playtime! +6 XP 🎾');
}
function completeQuest(e){
const c = e.currentTarget, id = c.dataset.quest;
if(S.questsDone.includes(id)) return;
snap('Quest: ' + c.querySelector('.quest-title').textContent); S.questsDone.push(id); reward(parseInt(c.dataset.reward, 10), 10);
toast('Quest complete! +' + c.dataset.reward + ' XP · +10 🪙');
const all = S.questsDone.length >= 4;
celebrate(all ? 26 : 12, all);
if(all) setTimeout(() => toast('All quests done! Pip is so proud 🎉', 2400), 1900);
}
function confetti(n){
const hero = $('hero'), E = ['🎉','✨','⭐','💛','🍀','🎊'];
for(let i = 0; i < n; i++){
const s = document.createElement('span');
s.className = 'confetti'; s.textContent = E[i % E.length];
s.style.left = (10 + Math.random() * 80) + '%';
s.style.setProperty('--dx', (Math.random() * 120 - 60) + 'px');
s.style.setProperty('--dy', (60 + Math.random() * 140) + 'px');
s.style.setProperty('--rot', (Math.random() * 540 - 270) + 'deg');
s.style.animationDelay = (Math.random() * 0.3) + 's';
hero.appendChild(s); setTimeout(() => s.remove(), 2200);
}
}
function celebrate(n, big){
const p = $('petSvg'); p.classList.remove('bounce', 'dance'); void p.getBoundingClientRect(); p.classList.add('dance');
setTimeout(() => p.classList.remove('dance'), 1000);
const t = $('thought'); t.textContent = big ? '🏆' : '🎉'; t.classList.add('show');
setTimeout(renderMood, 2200);
confetti(n);
}
/* ---------- setup ---------- */
let setupGoal = 8, setupTheme = 'auto';
function closeSetup(){ $('setupOverlay').classList.remove('show'); setupTheme = S.theme; applyTheme(S.theme); }
function openSetup(first){
$('nameIn').value = S.name; setupGoal = WG(); setupTheme = S.theme; pendingRestore = null; $('restoreRow').hidden = true; dataMsg('');
document.querySelectorAll('#themeSeg button').forEach(b => b.classList.toggle('on', b.dataset.t === setupTheme));
document.querySelectorAll('#goalSeg button').forEach(b => b.classList.toggle('on', +b.dataset.g === setupGoal));
$('setupTitle').textContent = first ? 'Meet your fox' : 'Settings';
$('setupMsg').textContent = first ? 'Name your companion and pick a daily water goal. You can change these later with the gear button.' : 'Change your companion name, water goal or look.';
$('setupSave').textContent = first ? 'Start' : 'Save';
$('setupCancel').hidden = first;
$('setupOverlay').classList.add('show'); $('nameIn').focus();
}
function saveSetup(){
const first = !S.setup;
S.name = $('nameIn').value.replace(/[<>&"]/g, '').trim().slice(0, 12) || 'Pip';
S.waterGoal = setupGoal; S.theme = setupTheme; S.setup = true;
save(); $('setupOverlay').classList.remove('show'); renderAll();
toast(first ? 'Nice to meet you, ' + S.name + '! 🦊' : 'Saved ✓');
}
document.querySelectorAll('#goalSeg button').forEach(b => b.addEventListener('click', () => {
setupGoal = +b.dataset.g;
document.querySelectorAll('#goalSeg button').forEach(x => x.classList.toggle('on', x === b));
}));
$('setupSave').addEventListener('click', saveSetup);
$('setupCancel').addEventListener('click', closeSetup);
document.querySelectorAll('#themeSeg button').forEach(b => b.addEventListener('click', () => {
setupTheme = b.dataset.t; applyTheme(setupTheme);
document.querySelectorAll('#themeSeg button').forEach(x => x.classList.toggle('on', x === b));
}));
$('nameIn').addEventListener('keydown', e => { if(e.key === 'Enter') saveSetup(); });
$('btnSettings').addEventListener('click', () => openSetup(false));
document.addEventListener('keydown', e => { if(e.key === 'Escape' && S.setup && $('setupOverlay').classList.contains('show')) closeSetup(); });
/* ---------- backup ---------- */
let pendingRestore = null;
function dataMsg(t, bad){ const m = $('dataMsg'); m.textContent = t; m.classList.toggle('bad', !!bad); }
function exportBackup(){
const payload = {app:'pip-tracker', version:1, exported:new Date().toISOString(), state:S};
const text = JSON.stringify(payload, null, 1), fname = 'pip-backup-' + dayKey() + '.json';
const file = new File([text], fname, {type:'application/json'});
const ios = /iPhone|iPad|iPod/.test(navigator.userAgent);
if(ios && navigator.canShare && navigator.canShare({files:[file]})){
navigator.share({files:[file], title:'Pip backup'}).then(() => dataMsg('Backup shared. Keep the file somewhere safe.')).catch(() => dataMsg('Sharing was cancelled.'));
return;
}
const url = URL.createObjectURL(file), link = document.createElement('a');
link.href = url; link.download = fname; document.body.appendChild(link); link.click(); link.remove();
setTimeout(() => URL.revokeObjectURL(url), 2000);
dataMsg('Backup saved as ' + fname + '. Check your Downloads.');
}
function restoreDone(){ pendingRestore = null; $('restoreRow').hidden = true; }
function pickImport(e){
const f = e.target.files && e.target.files[0]; e.target.value = '';
if(!f) return;
if(f.size > 1000000){ dataMsg('That file is too large to be a Pip backup.', true); return; }
const fr = new FileReader();
fr.onload = () => {
try{
const p = JSON.parse(String(fr.result));
if(!p || p.app !== 'pip-tracker' || !p.state || typeof p.state !== 'object' || Array.isArray(p.state)) throw new Error('bad');
pendingRestore = p.state;
const lv = Math.max(1, Math.floor(Number(p.state.level) || 1)), sk = Math.max(0, Math.floor(Number(p.state.streak) || 0));
const when = p.exported ? new Date(p.exported) : null;
dataMsg('Backup found: level ' + lv + ', ' + sk + '-day streak' + (when && !isNaN(when) ? ', saved ' + when.toLocaleDateString('en-US', {month:'short', day:'numeric'}) : '') + '. Restoring replaces your current progress.');
$('restoreRow').hidden = false;
}catch(err){ pendingRestore = null; $('restoreRow').hidden = true; dataMsg('That does not look like a Pip backup file.', true); }
};
fr.onerror = () => dataMsg('Could not read that file.', true);
fr.readAsText(f);
}
$('btnExport').addEventListener('click', exportBackup);
$('btnImport').addEventListener('click', () => { restoreDone(); dataMsg(''); $('importFile').click(); });
$('importFile').addEventListener('change', pickImport);
$('restoreNo').addEventListener('click', () => { restoreDone(); dataMsg('Kept your current progress.'); });
$('restoreYes').addEventListener('click', () => {
if(!pendingRestore) return;
const st = pendingRestore; st.setup = true; st.undo = null;
try{ localStorage.setItem(KEY, JSON.stringify(st)); }catch(e){ dataMsg('Could not save the restored data.', true); return; }
location.reload();
});
function poke(){ bounce(); sparkle('💗'); }
function equip(id){
const it = ITEMS.find(i => i.id === id); if(!it || !S.owned.includes(id)) return;
S.equipped[it.cat] = (S.equipped[it.cat] === id && !ALWAYS.includes(it.cat)) ? null : id;
save(); renderPet(); renderShop(); bounce();
}
function buy(id){
const it = ITEMS.find(i => i.id === id); if(!it || S.owned.includes(id)) return;
if(S.level < it.lvl){ toast('Unlocks at level ' + it.lvl); return; }
if(S.coins < it.cost){ toast('Need ' + (it.cost - S.coins) + ' more coins'); return; }
S.coins -= it.cost; S.owned.push(id); S.equipped[it.cat] = id;
save(); renderHUD(); renderPet(); renderShop(); bounce(); sparkle('✨');
toast(it.name + ' is yours! Pip is wearing it');
}
function setView(v){
document.querySelectorAll('.view').forEach(el => el.classList.toggle('active', el.id === 'view-' + v));
document.querySelectorAll('.nav-item').forEach(n => n.classList.toggle('active', n.dataset.view === v));
$('hero').classList.toggle('compact', v !== 'home');
if(v === 'stats'){ renderStats(); renderWeek(); renderCal(); }
window.scrollTo(0, 0);
}
function setShopTab(t){ shopTab = t; renderShop(); }
document.querySelectorAll('.quest-card').forEach(c => c.addEventListener('click', completeQuest));
$('btnMeal').addEventListener('click', () => openLog('meal'));
$('btnWorkout').addEventListener('click', () => openLog('workout'));
$('btnFeed').addEventListener('click', feed);
$('btnPlay').addEventListener('click', play);
$('btnDress').addEventListener('click', () => { setView('shop'); setShopTab('closet'); });
$('tabShop').addEventListener('click', () => setShopTab('shop'));
$('tabCloset').addEventListener('click', () => setShopTab('closet'));
$('shopBody').addEventListener('click', e => {
const b = e.target.closest('button[data-act]'); if(!b) return;
if(b.dataset.act === 'buy') buy(b.dataset.id); else equip(b.dataset.id);
});
document.querySelectorAll('.nav-item').forEach(n => n.addEventListener('click', () => setView(n.dataset.view)));
document.querySelectorAll('#metricSeg button').forEach(b => b.addEventListener('click', () => { metric = b.dataset.m; renderStats(); }));
$('plot').addEventListener('click', e => { const b = e.target.closest('.bar-col'); if(b){ selDay = b.dataset.k; renderStats(); } });
$('plot').addEventListener('mouseover', e => { const b = e.target.closest('.bar-col'); if(b && b.dataset.k !== selDay){ selDay = b.dataset.k; renderStats(); } });
$('tableToggle').addEventListener('click', () => {
const open = $('chartTable').hidden; $('chartTable').hidden = !open;
$('tableToggle').textContent = open ? 'Hide table' : 'View as table'; $('tableToggle').setAttribute('aria-expanded', open);
});
$('petSvg').addEventListener('click', poke);
$('petSvg').addEventListener('keydown', e => { if(e.key === 'Enter' || e.key === ' '){ e.preventDefault(); poke(); } });
$('lvlClose').addEventListener('click', closeModal);
$('lvlShop').addEventListener('click', () => { closeModal(); setView('shop'); setShopTab('shop'); });
document.addEventListener('keydown', e => { if(e.key === 'Escape' && $('levelOverlay').classList.contains('show')) closeModal(); });
function tick(){
if(dayKey() !== S.dayKey){ rollover(); save(); renderAll(); flushNotices(); }
else renderMood();
}
setInterval(tick, 60000);
document.addEventListener('visibilitychange', () => { if(!document.hidden) tick(); });
rollover(); save(); renderAll();
if(!S.setup) openSetup(true); else setTimeout(flushNotices, 600);
})();