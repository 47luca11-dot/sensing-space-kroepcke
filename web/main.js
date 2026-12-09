// Hannover – Third-Person-Spaziergang mit Carlos (Gaussian Splats + Füll-Mesh), Bewegungsgefühl à la Death Stranding.
import * as THREE from 'three';
import { SparkRenderer } from '@sparkjsdev/spark';
import { World } from './js/world.js';
import { loadCarlos, fillerPush } from './js/carlos.js';
import { Player, P } from './js/player.js';
import { CameraRig } from './js/camera.js';
import { Input } from './js/input.js';
import { Hud } from './js/hud.js';
import { Scan, scanUniforms } from './js/scan.js';
import { Sfx } from './js/fx.js';
import { loadScans } from './js/scans.js';
import { PointCloud, makeOccluderMaterial, PC, SCAN_HOLD } from './js/pointcloud.js';
import { PostFX } from './js/post.js';
import { Grain } from './js/grain.js';
import { AtmoCloud, Atmosphere, WEATHER, fmtTime, ATMO, GRADE, hfOccluder } from './js/atmo.js';
import { Nahbereich } from './js/nahbereich.js';
import { NahPunkte } from './js/nahpunkte.js';   // Modus „Cycles-Punkte“ (?atmo&bakepunkte)
import { Karte } from './js/karte.js';
import { Inventar } from './js/inventar.js';
import { Gelaender } from './js/gelaender.js';
import { Kiosk } from './js/kiosk.js';
import { Grappler, GR } from './js/grappler.js';
import { Beute, ARTEN, fmtKg } from './js/beute.js';   // Gegenstände aufheben (E) / ablegen (B), Rucksack-Gewicht
import { Fang } from './js/fang.js';                   // roter Käfig, wenn eine Drohne den Spieler festhält
import { Auftrag } from './js/auftrag.js';             // Auftrag + Abgabe am U-Bahn-Abgang
import { Alarm, AL, STUFEN } from './js/alarm.js';     // Alarmstufen: Lärm + Entdeckung -> Folgen bei den Drohnen
import { Drohnen } from './js/drohnen.js';         // fliegende Späh-Drohnen (Lichtkegel, Erkennung, Alarm); ?keinedrohnen = aus
import { ScanBrille } from './js/scanbrille.js';   // Taste N: digitaler Punktwolken-Look als Overlay + VR-Brille (nur Atmo-Modi)

const $ = (id) => document.getElementById(id);
const params = new URLSearchParams(location.search);
// Einstieg über Lucas Startbildschirm (Figurenwahl); von dort kommt man mit ?figur=… zurück. Test-Parameter umgehen das.
if (!location.search) location.replace('startbildschirm/');
const canvas = $('gl');

// ---------------- Renderer ----------------
const renderer = new THREE.WebGLRenderer({ canvas, antialias: params.has('aa'), powerPreference: 'high-performance', stencil: false });
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.0;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFShadowMap;
renderer.autoClear = false;
const FOG = new THREE.Color(0xbfc6cc);
// Look: Stadt als Punktwolke in schwarzem Raum (?mesh = alte Mesh-Ansicht; Taste P schaltet um)
let POINTS = !params.has('mesh');
const ATMO_MODE = POINTS && params.has('atmo');      // dritter Modus: atmosphärische Punktwolke (js/atmo.js)
let hudNote = '';
const VOID = new THREE.Color(0x030405);
renderer.setClearColor(POINTS ? VOID : FOG, 1);

const scene = new THREE.Scene();
scene.fog = new THREE.FogExp2(FOG, 0.0032);
const camera = new THREE.PerspectiveCamera(58, innerWidth / innerHeight, 0.05, 2500);
scene.add(camera);

// Spark: eigener Splat-Durchgang auf Layer 1
const spark = new SparkRenderer({ renderer });
spark.layers.set(1);
spark.minSortIntervalMs = 60;                // Sortieren max. ~16x/s (spart GPU-Readbacks)
spark.maxStdDev = 2.4;                       // Splats bei 2.4 Sigma abschneiden (weniger Füllrate, optisch gleich)
scene.add(spark);

// ---------------- Licht: bedeckter Tag ----------------
const hemi = new THREE.HemisphereLight(0xdfe6ee, 0x5d574f, 1.25);
scene.add(hemi);
const sun = new THREE.DirectionalLight(0xfff3e6, 1.9);
const SUN_DIR = new THREE.Vector3(-0.45, 0.8, 0.38).normalize();
sun.castShadow = true;
sun.shadow.mapSize.set(2048, 2048);
const SH = 30;                                                   // ±30 m um den Spieler
Object.assign(sun.shadow.camera, { left: -SH, right: SH, top: SH, bottom: -SH, near: 20, far: 190 });
sun.shadow.bias = -0.0004; sun.shadow.normalBias = 0.035; sun.shadow.radius = 2.5;
sun.shadow.intensity = 0.72;                                     // diffus: Schatten nicht ganz schwarz
scene.add(sun, sun.target);
for (const l of [hemi, sun]) l.layers.enable(1);                 // gleicher Licht-Zustand in beiden Durchgängen

// Himmel (Verlauf, bewölkt) + Umgebungslicht daraus
function makeSky() {
  const mat = new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false, fog: false,
    uniforms: { uTop: { value: new THREE.Color(0x8e9aa6) }, uHor: { value: FOG.clone() }, uBot: { value: new THREE.Color(0x9a9890) }, uSun: { value: SUN_DIR } },
    vertexShader: 'varying vec3 vD; void main(){ vD = normalize(position); vec4 p = projectionMatrix * modelViewMatrix * vec4(position,1.); gl_Position = p.xyww; }',
    fragmentShader: `varying vec3 vD; uniform vec3 uTop, uHor, uBot, uSun;
      void main(){ float h = vD.y; vec3 c = h > 0. ? mix(uHor, uTop, pow(clamp(h,0.,1.), 0.6)) : mix(uHor, uBot, clamp(-h*4.,0.,1.));
        c += vec3(1.,.97,.9) * pow(max(dot(normalize(vD), uSun), 0.), 6.) * 0.22;
        gl_FragColor = vec4(c, 1.); }`,
  });
  const m = new THREE.Mesh(new THREE.SphereGeometry(1000, 32, 16), mat);
  m.frustumCulled = false; m.renderOrder = -10; m.name = 'Himmel';
  return m;
}
const sky = makeSky();
scene.add(sky);
// Grafikstufe: auf integrierten/mobilen GPUs Lambert statt PBR und ohne Umgebungs-Map (spart ~40 % Pixelkosten)
const gpu = (() => { try { const gl = renderer.getContext(), ext = gl.getExtension('WEBGL_debug_renderer_info'); return ext ? gl.getParameter(ext.UNMASKED_RENDERER_WEBGL) : ''; } catch { return ''; } })();
const LOW_POWER = params.has('lambert') || (!params.has('pbr') && /Intel|UHD|Iris|Mali|Adreno|PowerVR|SwiftShader|llvmpipe|Basic Render/i.test(gpu));
if (!LOW_POWER) {
  const pm = new THREE.PMREMGenerator(renderer);
  const envScene = new THREE.Scene(); envScene.add(makeSky());
  scene.environment = pm.fromScene(envScene, 0.04).texture;
  scene.environmentIntensity = 0.45;
  pm.dispose();
}

// ---------------- Spielobjekte ----------------
const world = new World(scene, renderer, camera);
const input = new Input(canvas);
const hud = new Hud();
const inventar = new Inventar(hud);              // Ausrüstung (Taste I): Brille, Grappler, Sprungdüsen
inventar.onClose = () => { state.ui = false; input.edges.clear(); };
const scan = new Scan();
const pc = ATMO_MODE ? new AtmoCloud(scene, renderer, camera) : new PointCloud(scene, renderer, camera);
const atmo = ATMO_MODE ? new Atmosphere(renderer, pc) : null;
// Atmosphäre als fotorealistische Stadt: Flächen mit Cycles-Lightmaps (gebackene Kacheln) + übrige Sicht-Meshes (js/nahbereich.js); ?nonah = nur Punkte
const nah = atmo && !params.has('nonah') ? new Nahbereich(renderer, pc, atmo) : null;
if (atmo) atmo._camera = camera;
// Cycles-Punkte: gebackene Kacheln zusätzlich als dichte Punktwolke (js/nahpunkte.js), Farbe aus dem Atmo-Bild
const bakeP = nah && params.has('bakepunkte') ? new NahPunkte(renderer, nah, atmo) : null;
if (nah) { pc.noPoints = true; atmo.lock(15.5); }   // Weg A: Licht inkl. direkter Sonne gebacken -> Tageszeit fest 15:30 (= Bake-Zeit)   // Atmosphäre = nur Flächen + Splats, keine Punktwolke (Nutzerwunsch 2026-11-23)
const occMat = makeOccluderMaterial();
const grain = new Grain(renderer);   // Filmkorn über allem (letzter Durchgang, alle Darstellungen)
const post = new PostFX(renderer);   // Glühen + digitales Rauschen (nur Punktwolken-Ansicht)
let OCCLUDE = !params.has('noocc');
const sfx = new Sfx();
let player = null, carlos = null, rig = null, karte = null, gel = null, kiosk = null, grappler = null;
let brille = null;   // js/scanbrille.js
let drohnen = null;  // js/drohnen.js
const alarm = new Alarm();
let beute = null;    // js/beute.js
const auftrag = new Auftrag({ hud });
const fang = new Fang(scene);
addEventListener('drohnen-alarm', (e) => alarm.laerm(e.detail.erst ? AL.erfasst : AL.funk, null, 'drohne'));   // Position kennt die Drohne schon selbst
const state = { ready: false, playing: false, test: false, simPaused: false, ui: false };
let quality = 1, maxPR = Math.min(devicePixelRatio || 1, 1.5);

const statusEl = $('status'), statusText = statusEl.querySelector('span');
const setStatus = (t) => { statusText.textContent = t; };

function layout() {
  renderer.setPixelRatio(maxPR * quality);
  renderer.setSize(innerWidth, innerHeight, false);
  camera.aspect = innerWidth / innerHeight; camera.updateProjectionMatrix();
  // Oberfläche mitskalieren: ausgelegt für ~1400×850 CSS-px; in kleinen/gezoomten Fenstern alles proportional kleiner (2026-11-25)
  document.documentElement.style.setProperty('--uiz', Math.max(0.5, Math.min(1, innerWidth / 1400, innerHeight / 850)).toFixed(3));
}
addEventListener('resize', layout);
layout();

async function boot() {
  try {
    const carlosP = loadCarlos(scene);
    setStatus('Lade Stadt …');
    // Punktwolke zuerst prüfen: fehlt sie (z. B. frischer Klon ohne erzeugte Kacheln), Mesh-Ansicht mit allen Sicht-Meshes laden
    if (POINTS) {
      try { setStatus('Lade Punktwolke …'); await pc.init(); }
      catch (e) { console.warn(e); POINTS = false; hudNote = 'Punktwolke fehlt – Mesh-Ansicht (erzeugen: pipeline/pointcloud/run_headless.py)'; }
    }
    await world.load(setStatus, { simplify: LOW_POWER, base: params.get('city') || 'assets/city/', collisionOnly: POINTS && !nah });   // Atmosphäre: Sicht-Meshes als Flächen (js/nahbereich.js)
    if (POINTS) { pc.setOccluders(atmo && world.hf ? [...world.colliders, hfOccluder(world.hf)] : world.colliders, occMat); const s = world.meta.spawn || [0, 0, 0]; pc.prewarmScan(new THREE.Vector3(s[0], (s[1] || 0) + 1.5, s[2])); }
    applyLook();
    if (atmo) { atmo.apply(); atmo.syncLights(scene); }
    if (nah && POINTS) { nah.attachWorld(world); atmo.nah = nah; nah.load(new THREE.Vector3(...(world.meta.spawn || [0, 0, 0]))).catch((e) => console.warn('Nahbereich:', e)); nah.loadTrees().catch((e) => console.warn('Bäume:', e)); nah.loadSplats(scene).catch((e) => console.warn('Scan-Splats:', e)); }
    world.updateStreaming(new THREE.Vector3(...(world.meta.spawn || [0, 0, 0])));
    const scansP = loadScans(scene, params.get('city') || 'assets/city/');   // eigene Splat-Scans aus dem Manifest
    setStatus('Lade Carlos …');
    carlos = await carlosP;
    if (atmo) { atmo.setFigure(carlos, world, sun); atmo.syncLights(scene); }
    window.__scans = await scansP;
    player = new Player(world);
    player.vaultOk = !!carlos.vaultA;            // Übersteigen nur für Figuren mit Vault-Clip (z. B. Mech)
    player.flipOk = !!carlos.backflipA;          // Rückwärtssalto nur für Figuren mit Backflip-Clip
    if (!carlos.mechMats || !carlos.mechMats.Mech_Duesenglut) inventar.sperren('duesen');   // Sprungdüsen sind nur am Mech verbaut
    setStatus('Lade Karte …');
    try { karte = new Karte({ world, hud, base: params.get('city') || 'assets/city/' }); await karte.load(); setupKarte(); }
    catch (e) { console.warn('Karte fehlt', e); karte = null; }
    try { gel = new Gelaender({ world, scene, camera, hud, base: params.get('city') || 'assets/city/' }); await gel.load(); setupGelaender(); }
    catch (e) { console.warn('Geländer fehlen', e); gel = null; }
    kiosk = new Kiosk({ scene, pc: POINTS ? pc : null, base: params.get('city') || 'assets/city/' });   // Kiosk innen: Splats + Ego-Perspektive
    kiosk.load().catch((e) => { console.warn('Kiosk innen fehlt', e); kiosk = null; });
    beute = new Beute({ scene, world, hud }).load();
    if (atmo) { brille = new ScanBrille({ renderer, scene, camera, world, pcMain: pc, occMat, hud, atmo }); brille.attach(carlos); }   // Scan-Brille (Taste N)
    if (!params.has('keinedrohnen')) {
      const dr = new Drohnen({ scene, world, hud, sfx, renderer });
      dr.load().then(() => { drohnen = dr; if (grappler) grappler.drohnen = dr; }).catch((e) => console.warn('Drohnen fehlen', e));
    }
    initAdmin();
    rig = new CameraRig(camera, world);
    grappler = new Grappler({ world, scene, camera, hud, sfx }); player.grappler = grappler; grappler.fokus = fokus; if (drohnen) grappler.drohnen = drohnen;
    respawn();
    // Startort per URL: &ort=kiosk (Gottfrieds Feinkiosk innen) oder &spawn=x,z[,blickGrad]; Boden von 1 m abwärts gesucht (Innenräume)
    {
      const ORTE = { kiosk: [-439.4, 352.7, 210] };
      const sp = params.get('spawn') ? params.get('spawn').split(',').map(Number) : ORTE[params.get('ort')];
      if (sp && sp.length >= 2 && sp.every(Number.isFinite)) reiseAn(sp[0], sp[1], sp[2] ?? 0, 1);
    }
    carlos.onStep = (side, v) => {
      sfx.step(v, player.careful);
    };
    state.ready = true;
    statusEl.classList.add('done');
    setStatus(world.source === 'placeholder' ? 'Bereit – Testgelände (Stadtmodell fehlt noch)' : 'Bereit');
    const srcText = { manifest: `Stadtmodell: ${world.chunks.length} Dateien`, glb: 'Stadtmodell: hannover.glb', placeholder: 'Platzhalter-Gelände · kein Stadtmodell gefunden' }[world.source];
    $('source').textContent = `${srcText} · ${Math.round(world.triCount / 1000)}k Kollisionsdreiecke · BVH ${Math.round(world.bvhMs)} ms` + (world.hf ? ' · Höhenraster' : '');
    $('attrib').textContent = world.attribution || '';
    $('go').disabled = false;
    if (hudNote) setStatus(hudNote);
    if (params.has('debug')) hud.toggleDebug();
    if (params.has('autostart')) startTest();
  } catch (e) {
    console.error(e);
    statusEl.classList.add('error'); setStatus('Fehler beim Laden: ' + (e.message || e));
  }
}
const _v = new THREE.Vector3();

function respawn() {
  const m = world.meta, s = m.spawn || [0, 0, 6];
  // spawnYaw: Blickrichtung wie bei einer three.js-Kamera (rotation.y; 0 = Blick nach Norden/-Z)
  const yaw = (typeof m.spawnYaw === 'number' ? m.spawnYaw : 0) + Math.PI;
  player.spawn(s[0], s[1] ?? 0, s[2], yaw);
  rig.snap(player.pos, player.yaw);
  carlos.setTransform(player.pos.x, player.visualY, player.pos.z, player.yaw);
}

// ---------------- Look umschalten ----------------
function applyLook() {
  renderer.setClearColor(POINTS ? VOID : FOG, 1);
  sky.visible = !POINTS;
  pc.group.visible = POINTS;
  sun.castShadow = !POINTS;
}
addEventListener('keydown', (e) => {
  if (e.repeat || !state.ready) return;
  if (e.code === 'KeyP') toggleMeshView();
  if (e.code === 'KeyO' && POINTS) { OCCLUDE = !OCCLUDE; hud.toast(OCCLUDE ? 'VERDECKUNG AN' : 'VERDECKUNG AUS (DURCHSICHT)', 1.6); }
  if (e.code === 'KeyN') {
    if (!inventar.hat('brille')) hud.toast('SCAN-BRILLE NICHT ANGELEGT · I = AUSRÜSTUNG', 1.6);
    else if (brille) brille.toggle(); else hud.toast('SCAN-BRILLE NUR IN ATMOSPHÄRE / CYCLES-PUNKTE', 1.6);
  }
  if (e.code === 'KeyI' && state.playing) {
    if (inventar.offen) inventar.schliessen();
    else if (!state.ui) { state.ui = true; input.keys.clear(); if (document.pointerLockElement) document.exitPointerLock(); inventar.oeffnen(); }
  }
  if (e.code === 'Escape' && inventar.offen) inventar.schliessen();
  if (e.code === 'KeyB' && POINTS) { pc.u.uCull.value = 1 - pc.u.uCull.value; hud.toast(pc.u.uCull.value ? 'RÜCKSEITEN AUS' : 'RÜCKSEITEN AN', 1.6); }
});

// Mesh-Ansicht braucht die Sicht-Meshes, die im Punktmodus nicht geladen werden -> Seite mit/ohne ?mesh neu laden
function toggleMeshView() {     // zyklisch: Mesh -> Punktwolke -> Atmosphäre -> Cycles-Punkte -> Mesh
  const p = new URLSearchParams(location.search);
  if (p.has('mesh')) { p.delete('mesh'); p.delete('atmo'); p.delete('bakepunkte'); } else if (p.has('atmo') && !p.has('bakepunkte')) p.set('bakepunkte', '1');
  else if (p.has('atmo')) { p.delete('atmo'); p.delete('bakepunkte'); p.set('mesh', '1'); } else p.set('atmo', '1');
  location.search = p.toString();
}

// ---------------- Escape-Menü (Optionen) ----------------
const OPT_KEY = 'hannover.optionen';
let dupWunsch = PC.dup;                     // im Optionsmenü gewählte Verdichtung (Obergrenze für die Automatik)
const OPTS = [
  { id: 'opt-view', label: 'Sichtweite', min: 6, max: 20, step: 0.5, unit: ' m', def: PC.end,
    apply: (v) => { pc.u.uEnd.value = v; pc.u.uFar.value = pc.u.uNear.value = v * 0.65; } },
  { id: 'opt-dup', label: 'Punktdichte (Verdichtung)', min: 1, max: 4, step: 1, unit: '×', def: PC.dup, apply: (v) => { PC.dup = dupWunsch = v; } },
  { id: 'opt-size', label: 'Punktgröße', min: 1, max: 4, step: 0.5, unit: ' px', def: PC.maxPx, apply: (v) => { pc.u.uMaxPx.value = v; } },
  { id: 'opt-expo', label: 'Belichtung', min: 0.8, max: 2.8, step: 0.1, unit: '', def: 1.7, apply: (v) => { pc.u.uExpo.value = v; } },
  { id: 'opt-glow', label: 'Glühen', min: 0, max: 2.5, step: 0.1, unit: '', def: 1, apply: (v) => { post.comp.uniforms.uGlow.value = v; } },
  { id: 'opt-noise', label: 'Digitales Rauschen', min: 0, max: 2.5, step: 0.1, unit: '', def: 1, apply: (v) => { post.comp.uniforms.uNoise.value = v; } },
  { id: 'opt-streak', label: 'Lichtschlieren', min: 0, max: 2.5, step: 0.1, unit: '', def: 1, apply: (v) => { post.comp.uniforms.uStreak.value = v; } },
  { id: 'opt-res', label: 'Auflösung', min: 50, max: 100, step: 5, unit: ' %', def: 100,
    apply: (v) => { maxPR = Math.min(devicePixelRatio || 1, 1.5) * v / 100; layout(); } },
];
if (ATMO_MODE) OPTS.splice(0, OPTS.length,
  nah ? { id: 'atmo-time', label: 'Tageszeit (fest, gebackenes Licht)', min: 15.5, max: 15.5, step: 0.25, unit: '', def: 15.5, fmt: fmtTime, apply: () => {} }
      : { id: 'atmo-time', label: 'Tageszeit', min: 4, max: 23.5, step: 0.25, unit: '', def: 17.6, fmt: fmtTime, apply: (v) => atmo.set('time', v) },
  { id: 'atmo-weather', label: 'Wetter', min: 0, max: WEATHER.length - 1, step: 1, unit: '', def: 0, fmt: (v) => WEATHER[v].name, apply: (v) => { atmo.set('weather', v); atmo.syncLights(scene); } },
  { id: 'atmo-fog', label: 'Nebeldichte', min: 0, max: 3, step: 0.1, unit: '×', def: 1, apply: (v) => atmo.set('fog', v) },
  { id: 'atmo-ev', label: 'Belichtung', min: -2, max: 2, step: 0.1, unit: ' EV', def: 0, apply: (v) => atmo.set('ev', v) },
  { id: 'atmo-con', label: 'Kontrast', min: 0.8, max: 1.5, step: 0.02, unit: '×', def: GRADE.con, apply: (v) => { atmo.mComp.uniforms.uCon.value = v; } },
  { id: 'atmo-clar', label: 'Lokalkontrast', min: 0, max: 0.6, step: 0.02, unit: '', def: GRADE.clar, apply: (v) => { atmo.mComp.uniforms.uClar.value = v; } },
  { id: 'atmo-dust', label: 'Staub in der Luft', min: 0, max: 2, step: 0.1, unit: '', def: 1, apply: (v) => atmo.set('dust', v) },
  { id: 'atmo-view', label: 'Sichtweite', min: 300, max: 2000, step: 50, unit: ' m', def: 1500, apply: (v) => { pc.au.uEnd.value = v; pc._dirty = true; } },
  { id: 'atmo-kpx3', label: 'Punktabstand fern', min: 2, max: 9, step: 0.25, unit: ' px', def: ATMO.kpx, apply: (v) => { pc.au.uKpx.value = v; pc._dirty = true; } },
  { id: 'atmo-size3', label: 'Punktgröße', min: 0.7, max: 2.6, step: 0.05, unit: '×', def: ATMO.sizeK, apply: (v) => { pc.au.uSizeK.value = v; } },
  OPTS.find((o) => o.id === 'opt-dup'), OPTS.find((o) => o.id === 'opt-res'));
OPTS.push({ id: 'opt-grain', label: 'Filmkorn', min: 0, max: 0.2, step: 0.01, unit: '', def: 0.07, apply: (v) => { grain.amount = v; } });
function loadOpts() { try { return JSON.parse(localStorage.getItem(OPT_KEY) || '{}'); } catch { return {}; } }
function saveOpts(o) { try { localStorage.setItem(OPT_KEY, JSON.stringify(o)); } catch { /* ohne Speicher weiter */ } }
function setupMenu() {
  const box = $('opts'), saved = loadOpts();
  for (const o of OPTS) {
    const v = saved[o.id] ?? o.def;
    const row = document.createElement('label'); row.className = 'opt';
    const name = document.createElement('span'); name.textContent = o.label;
    const inp = document.createElement('input'); Object.assign(inp, { type: 'range', id: o.id, min: o.min, max: o.max, step: o.step, value: v });
    const out = document.createElement('output'); const fmt = (x) => (o.fmt ? o.fmt(x) : x + o.unit); out.textContent = fmt(+v);
    row.append(name, inp, out); box.appendChild(row);
    inp.addEventListener('input', () => { const x = +inp.value; out.textContent = fmt(x); o.apply(x); const s = loadOpts(); s[o.id] = x; saveOpts(s); });
    o.apply(+v);
  }
  $('opt-admin').addEventListener('change', (e) => setAdmin(e.target.checked));
  $('opt-brille').addEventListener('change', (e) => { if (brille && brille.on !== e.target.checked) brille.toggle(); else if (!brille) e.target.checked = false; });
  const hintBox = $('opt-hint');
  hintBox.checked = !$('hint').classList.contains('off');
  hintBox.addEventListener('change', () => { if (hintBox.checked === $('hint').classList.contains('off')) hud.toggleHint(); });
  $('opt-mesh').textContent = params.has('mesh') ? 'Punktwolken-Ansicht (lädt neu)' : ATMO_MODE ? (bakeP || !nah ? 'Mesh-Ansicht (lädt neu)' : 'Cycles-Punkte-Ansicht (lädt neu)') : 'Atmosphäre-Ansicht (lädt neu)';
  if (atmo) for (const [k, id] of [['zeit', 'atmo-time'], ['wetter', 'atmo-weather'], ['nebel', 'atmo-fog']]) if (params.has(k)) { const i = $(id); i.value = params.get(k); i.dispatchEvent(new Event('input')); }
  $('opt-mesh').addEventListener('click', toggleMeshView);
  $('opt-reset').addEventListener('click', () => { saveOpts({}); for (const o of OPTS) { const i = $(o.id); i.value = o.def; i.dispatchEvent(new Event('input')); } });
  $('to-start').addEventListener('click', () => { location.href = 'startbildschirm/'; });
}

// ---------------- Karte (Tab), Reisen mit der Bahn ----------------
function karteAuf(modus, zone) {
  if (!karte || !karte.ready || karte.offen) return;
  state.ui = true; karte.zoneBeimOeffnen = zone || null;
  input.keys.clear(); if (document.pointerLockElement) document.exitPointerLock();
  karte.oeffnen(modus, zone ? zone.station : null);
}
function reiseAn(x, z, yawDeg, yVon = 500) {        // yVon: Boden von dieser Höhe abwärts suchen (unterirdische Ankunft)
  const y = (world.groundAt(x, z, yVon, yVon > 100 ? 2000 : 8) || { y: 0 }).y;
  player.spawn(x, y, z, THREE.MathUtils.degToRad(yawDeg));
  rig.snap(player.pos, player.yaw); carlos.setTransform(player.pos.x, player.visualY, player.pos.z, player.yaw);
  world.updateStreaming(player.pos);
}
function setupKarte() {
  karte.onTravel = (st) => { const a = st.ankunft; reiseAn(a.x, a.z, a.yaw); karte.sperre = 4; hud.toast(st.name.toUpperCase(), 2.4); };
  karte.onClose = (grund, modus) => {
    state.ui = false; input.edges.clear();
    const z = karte.zoneBeimOeffnen; karte.zoneBeimOeffnen = null;
    if (grund !== 'reise' && modus === 'reise' && z) {          // abgebrochen: zurück nach oben bzw. ein Stück zurück
      if (z.art === 'eingang') { const e = z.e; reiseAn(e.top[0] - e.dir[0] * 2.2, e.top[1] - e.dir[1] * 2.2, Math.atan2(-e.dir[0], -e.dir[1]) * 180 / Math.PI); }
      else { const P = karte.stat.passerelle, s = P.s_ende - 15; reiseAn(P.origin[0] + P.axis[0] * s, P.origin[1] + P.axis[1] * s, Math.atan2(-P.axis[0], -P.axis[1]) * 180 / Math.PI); }
      karte.sperre = 2;
    }
    if (state.playing && !state.test) enter();
  };
  addEventListener('keydown', (e) => {
    if (!state.playing || !karte) return;
    if (karte.offen && (e.code === 'Escape' || (e.code === 'KeyM' && karte.modus === 'karte'))) { e.preventDefault(); karte.schliessen(); return; }
  });
}

// ---------------- Geländer-Rutschen (Passerelle-Treppen) ----------------
let gelZiel = null, rutschVorher = false;
function setupGelaender() {
  canvas.addEventListener('mousedown', (e) => {
    if (e.button !== 0 || !state.playing || state.ui || !gel || gel.aktiv) return;
    if (gelZiel && gel.starten(gelZiel, player.pos)) { player.cover = null; player.slideT = -1; hud.toast('GELÄNDER!', 1.0); sfx.thud(0.3); }
  });
}
// Rückgabe true = Figur wird vom Rutschen gesteuert (normale Bewegung aussetzen)
function rutschen(dt) {
  if (!gel) return false;
  const r = gel.update(dt, T);
  if (!r) {
    if (rutschVorher) { rutschVorher = false; carlos.sitz = 0; }
    gelZiel = state.ui ? null : gel.zielen(player); gel.hervorheben(gelZiel);
    hud.setPrompt && hud.setPrompt(gelZiel ? 'KLICK · GELÄNDER RUNTERRUTSCHEN' : (grappler && grappler.abseilHinweis && inventar.hat('grappler') ? 'R · ABSEILEN' : ''));
    return false;
  }
  hud.setPrompt && hud.setPrompt('');
  rutschVorher = true;
  if (r.ende) {                                   // unten: Absprung mit Schwung nach vorn, Landung federt über die normale Landung ab
    player.pos.copy(r.pos); player.prev.copy(r.pos); player.visualY = r.pos.y; player.yaw = r.yaw;
    player.grounded = false; player.vy = 1.9; player.airTime = 0; player.speed = 0;
    player.slide.set(r.dir.x * Math.min(4.5, r.v * 0.8 + 0.8), 0, r.dir.z * Math.min(4.5, r.v * 0.8 + 0.8));
    carlos.sitz = 0; carlos.sitzGriff = 0; sfx.thud(0.3);
    return false;
  }
  player.pos.copy(r.pos); player.prev.copy(r.pos); player.visualY = r.pos.y; player.yaw = r.yaw; player.speed = 0; player.vy = 0;
  carlos.sitz = r.sitz; carlos.sitzWack = r.wack || 0; carlos.sitzSeite = r.seite || 1; carlos.sitzGriff = r.griff || 0;
  return true;
}

// ---------------- Start / Pause ----------------
function enter() {
  if (!state.ready) return;
  sfx.init();
  input.lock();
  // falls der Browser den Pointer Lock verweigert: trotzdem spielen, Maus bewegt die Kamera direkt
  clearTimeout(enter.t);
  enter.t = setTimeout(() => { if (!input.locked) startFree(); }, 600);
}
function startFree() {
  input.free = true; state.playing = true;
  $('start').classList.add('off'); $('pause').classList.add('off'); hud.show(true);
  hud.toast('KAMERA: MAUS ODER ← →', 3);
}
document.addEventListener('pointerlockerror', () => { if (state.ready && !input.locked) startFree(); });
addEventListener('keydown', (e) => {
  if (e.code === 'Escape' && input.free && state.playing && !state.test && !state.ui) { input.free = false; input.keys.clear(); $('pause').classList.remove('off'); }
});
$('go').addEventListener('click', enter);
$('resume').addEventListener('click', enter);
setupMenu();
document.addEventListener('pointerlockchange', () => {
  const locked = document.pointerLockElement === canvas;
  if (locked) { input.free = false; state.playing = true; $('start').classList.add('off'); $('pause').classList.add('off'); hud.show(true); }
  else if (state.playing && !state.test && !state.ui) { $('pause').classList.remove('off'); }
});
function startTest() {                           // Testmodus: ohne Pointer Lock spielbar (Skript-Eingabe)
  state.test = true; state.playing = true; input.script.__enabled = true;
  $('start').classList.add('off'); $('pause').classList.add('off'); hud.show(true);
}

// ---------------- Admin-Modus (Taste M): keine Ausdauer, kein Stolpern, sehr schnell ----------------
function setAdmin(on, quiet = false) {
  if (!player) return;
  player.admin = !!on;
  document.body.classList.toggle('admin', player.admin);
  const ab = $('opt-admin'); if (ab) ab.checked = player.admin;
  try { localStorage.setItem('hannover.admin', player.admin ? '1' : '0'); } catch { /* ohne Speicher weiter */ }
  if (!quiet) hud.toast(player.admin ? 'ADMIN-MODUS AN' : 'ADMIN-MODUS AUS', 2.2);
}
function initAdmin() {
  let on = params.has('admin');
  try { if (!on) on = localStorage.getItem('hannover.admin') === '1'; } catch { /* egal */ }
  setAdmin(on, true);
}

// ---------------- Simulation ----------------
let T = 0;
const NO_INPUT = Object.freeze({ forward: false, back: false, left: false, right: false, run: false, careful: false, balL: false, balR: false, jump: false, flip: false, schub: false, scan: false, swap: false, help: false, debug: false, crouchTap: false, cover: false });
// Zeit bis zum Aufsetzen (s) im freien Fall, für das Einrollen kurz vor der Landung; 9 = nicht absehbar
const _bz = {};
function bodenZeit() {
  if (player.grounded || player.vy > -3 || player.mode === 'grapple') return 9;
  const g = world.groundAt(player.pos.x + player.vel.x * 0.1, player.pos.z + player.vel.z * 0.1, player.pos.y + 0.2, 6, _bz);
  return g ? Math.max(0, (player.pos.y - g.y) / -player.vy) : 9;
}
function hoeheUeberBoden() { const g = world.groundAt(player.pos.x, player.pos.z, player.pos.y + 0.2, 40, _bz); return g ? player.pos.y - g.y : 99; }
// Druckwelle des Stampfers: zwei flache Ringe am Boden, die sich in ~0,6 s bis zum Wirkradius ausbreiten
const wellen = [];
function druckwelle(pos, radius) {
  for (const [verz, hell] of [[0, 1], [0.09, 0.55]]) {
    const m = new THREE.Mesh(new THREE.RingGeometry(0.86, 1, 96), new THREE.MeshBasicMaterial({ color: new THREE.Color(0.7, 1.5, 2.6).multiplyScalar(hell), transparent: true, opacity: 0, depthWrite: false, side: THREE.DoubleSide, fog: false, blending: THREE.AdditiveBlending, toneMapped: false }));
    m.rotation.x = -Math.PI / 2; m.position.set(pos.x, pos.y + 0.06, pos.z); m.frustumCulled = false; m.renderOrder = 6; scene.add(m);
    wellen.push({ m, t: -verz, r: radius });
  }
}
function wellenUpdate(dt) {
  for (let i = wellen.length - 1; i >= 0; i--) {
    const wv = wellen[i]; wv.t += dt; if (wv.t < 0) continue;
    const f = wv.t / 0.6, e = 1 - (1 - f) * (1 - f);
    wv.m.scale.setScalar(0.3 + e * wv.r); wv.m.material.opacity = Math.max(0, 1 - f) * 0.9;
    if (f >= 1) { scene.remove(wv.m); wv.m.geometry.dispose(); wv.m.material.dispose(); wellen.splice(i, 1); }
  }
}
// Fokus: Zeitlupe, solange man in der Luft zielt (Ketten-Schwung mit dem Grappler). Akku reicht ~2,6 s echte Zeit, lädt am Boden
// schnell und gibt bei jedem Kettenglied etwas zurück. Kamera und Maus laufen in Echtzeit weiter, nur die Welt wird langsam.
const fokus = { k: 1, akku: 1, leer: false, an: false };
const FOKUS = { tempo: 0.28, dauer: 2.6 };
function tick(real) {
  const active = state.playing && (input.active || state.test);
  let inp = active ? input.state() : NO_INPUT;
  if ((inp.aim || inp.fire) && !inventar.hat('grappler')) {        // Grappler abgelegt -> Zielen/Schießen aus
    inp = { ...inp, aim: false, fire: false };
    if ((tick.grHinweis || 0) < T) { tick.grHinweis = T + 4; hud.toast('GRAPPLER NICHT ANGELEGT · I = AUSRÜSTUNG', 1.6); }
  }
  if (alarm.faenger) inp = { ...NO_INPUT, aim: inp.aim, fire: inp.fire };     // festgehalten: nur der Grappler geht noch
  if (beute && beute.nah && inp.balR) inp = { ...inp, balR: false };   // E hebt auf, wenn etwas in Reichweite liegt
  player.duesen = inventar.hat('duesen');
  {
    const gs = grappler.state, imFlug = !player.grounded && gs !== 'ledge' && (player.mode === 'grapple' || gs === 'release' || gs === 'fire' || (player.airTime > 0.4 && inp.aim && hoeheUeberBoden() > 1.4));   // nicht beim kleinen Hüpfer
    if (fokus.leer && (player.grounded || fokus.akku > 0.3)) fokus.leer = false;
    fokus.an = !!inp.aim && imFlug && !fokus.leer && !state.ui;
    if (fokus.an) { fokus.akku = Math.max(0, fokus.akku - real / FOKUS.dauer); if (fokus.akku <= 0) fokus.leer = true; }
    else fokus.akku = Math.min(1, fokus.akku + real * (player.grounded ? 0.7 : 0.06));
    fokus.k += ((fokus.an ? FOKUS.tempo : 1) - fokus.k) * (1 - Math.exp(-(fokus.an ? 14 : 6) * real));
  }
  const dt = real * fokus.k;
  T += dt;
  if (!active) input.edges.clear();
  const look = input.consumeLook(real, rig.sens);
  if (!active) { look.dx = look.dy = look.wheel = 0; }
  if (inp.help) hud.toggleHint();
  if (inp.debug) hud.toggleDebug();
  if (inp.swap) rig.side *= -1;
  if (inp.admin) setAdmin(!player.admin);
  if (inp.karte && karte && !state.ui) karteAuf('karte');

  const wasStumbling = player.stumbling;
  const gleitet = rutschen(dt);
  if (gleitet && grappler.state) grappler.reset();
  if (!gleitet) grappler.pre(dt, inp, player);       // Grappler: zielen, Haken abschießen/fliegen, lösen
  if (!gleitet) player.update(dt, inp, rig.yaw);
  grappler.publish(player, inp);                      // -> player.grapple (Schnittstelle zur Figur)
  for (const e of grappler.events) {
    if (e.type === 'fire') sfx.thud(0.08);
    if (e.type === 'hook') { sfx.thud(0.18); rig.shake = Math.max(rig.shake, 0.08); }
    if (e.type === 'jerk') rig.shake = Math.max(rig.shake, 0.25 * e.k);
    if (e.type === 'miss') hud.toast('KEIN HALT', 0.9);
    if (e.type === 'keinziel') hud.toast('KEIN ZIEL · SEIL BLEIBT', 0.8);
    if (e.type === 'kette') { fokus.akku = Math.min(1, fokus.akku + 0.35); fokus.leer = false; hud.toast('KETTE ×' + e.n, 0.9); }
    if (e.type === 'blocked') hud.toast('SEIL BLOCKIERT', 1.0);
    if (e.type === 'ledge') sfx.thud(0.15);
    if (e.type === 'mantle') sfx.thud(0.14);
    if (e.type === 'abseil') { sfx.thud(0.2); hud.toast('ABSEILEN · C NACHLASSEN · UMSCHALT HOCH · LEERTASTE ABSTOSSEN', 2.6); }
    if (e.type === 'unten') { sfx.thud(0.12); hud.toast('UNTEN · SEIL GELÖST', 1.2); }
    if (e.type === 'drohne_haken' && alarm.faenger) {
      // festgehalten und getroffen: die Drohne stürzt sofort ab (kein Hochziehen nötig)
      const d = grappler.drohne; grappler.reset(); if (d && drohnen) drohnen.absturz(d, 0, -2.5, 0);
      sfx.thud(0.6); rig.shake = Math.max(rig.shake, 0.35);
    } else if (e.type === 'drohne_haken') { sfx.thud(0.25); hud.toast(player.grounded ? 'DROHNE AM HAKEN · UMSCHALT: HERUNTERREISSEN' : 'DROHNE AM HAKEN', 1.8); }
    if (e.type === 'drohne_runter') { alarm.laerm(AL.drohneRunter, player.pos, 'drohne'); sfx.thud(0.5); rig.shake = Math.max(rig.shake, 0.3); hud.toast('DROHNE HERUNTERGERISSEN', 1.4); }
    if (e.type === 'drohne_tritt') { sfx.thud(0.4); if (carlos.duese) carlos.duese(); rig.shake = Math.max(rig.shake, 0.25); hud.toast('VON DER DROHNE ABGESTOSSEN', 1.2); }
    if (e.type === 'wandsprung') { sfx.thud(0.3); if (carlos.duese) carlos.duese(); rig.shake = Math.max(rig.shake, 0.16); }
  }
  grappler.events.length = 0;
  for (const e of player.events) {
    // Lärm für den Alarm
    if (e.type === 'duese' || e.type === 'schub' || e.type === 'flip' || e.type === 'wandsprung') alarm.laerm(AL.duese, player.pos, 'duese');
    if (e.type === 'stampf') alarm.laerm(AL.stampf, player.pos, 'stampf');
    if (e.type === 'stumble') alarm.laerm(AL.stolpern, player.pos, 'stolpern');
    if (e.type === 'stumble') { hud.toast(e.reason === 'fall' ? 'HARTE LANDUNG' : 'GESTOLPERT'); rig.shake = 1; sfx.thud(1); }
    if (e.type === 'land' && e.impact > 2.5) { rig.shake = Math.max(rig.shake, Math.min(1, e.impact / 8)); sfx.thud(e.impact / 8); }
    if (e.type === 'respawn') { respawn(); hud.toast('ZURÜCKGESETZT'); }
    if (e.type === 'slide') { sfx.thud(0.25); rig.shake = Math.max(rig.shake, 0.2); }
    if (e.type === 'vault') { sfx.thud(0.2); rig.shake = Math.max(rig.shake, 0.12); }
    if (e.type === 'flip') { sfx.thud(0.22); if (carlos.duese) carlos.duese(); rig.shake = Math.max(rig.shake, 0.1); }
    if (e.type === 'duese') { sfx.thud(0.18); if (carlos.duese) carlos.duese(); rig.shake = Math.max(rig.shake, 0.1); }
    if (e.type === 'hop') sfx.thud(0.12);
    if (e.type === 'schmal' && !player.admin) hud.toast('BALANCIEREN · Q / E HALTEN GEGEN · BEIDE: RUHIG', 2.4);
    if (e.type === 'abgerutscht') hud.toast('ABGERUTSCHT', 1.0);
    if (e.type === 'wandlauf') { sfx.thud(0.15); if (carlos.duese) carlos.duese(); }
    if (e.type === 'wandsprung') { sfx.thud(0.3); if (carlos.duese) carlos.duese(); rig.shake = Math.max(rig.shake, 0.14); }
    if (e.type === 'weitsprung') { sfx.thud(0.2); rig.shake = Math.max(rig.shake, 0.08); }
    if (e.type === 'stampf_start') { sfx.thud(0.25); if (carlos.duese) carlos.duese(); }
    if (e.type === 'stampf') {
      // Einschlag: Druckwelle (Ring am Boden), Kamera-Stoß, Drohnen im Umkreis von 14 m werden blind
      carlos.einschlag(); if (carlos.duese) carlos.duese(); sfx.thud(1); rig.shake = 1;
      druckwelle(player.pos, 14);
      const n = drohnen ? drohnen.stoss(_v.set(player.pos.x, player.pos.y + 1, player.pos.z), 14) : 0;
      hud.toast(n ? (n > 1 ? n + ' DROHNEN GESTÖRT' : 'DROHNE GESTÖRT') : 'EINSCHLAG', 1.2);
    }
    if (e.type === 'mantle') sfx.thud(0.14);
    if (e.type === 'rolle') { carlos.rolle(); sfx.thud(0.3); hud.toast('ABGEROLLT', 0.8); }
    if (e.type === 'schub') { sfx.thud(0.2); if (carlos.duese) carlos.duese(); rig.shake = Math.max(rig.shake, 0.1); }
    if (e.type === 'cover_an') { hud.toast(e.low ? 'DECKUNG (GEDUCKT)' : 'DECKUNG', 1.0); sfx.thud(0.2); }
    if (e.type === 'cover_nix') hud.toast('KEINE WAND IN DER NÄHE', 0.9);
  }
  player.events.length = 0;
  if (!player.admin && inp.run && player.exhausted && !wasStumbling && T - (tick.lastExh || -9) > 4) { hud.toast('ERSCHÖPFT', 1.4); tick.lastExh = T; }

  if (inp.scan) {
    if (POINTS && pc.ready) { if (!pc.scanning || pc.scanT > 1.5) { pc.scan(_v.set(player.pos.x, player.pos.y + 1.55, player.pos.z)); if (brille) brille.scan(_v); if (karte) karte.scan(_v); if (gel) gel.gescannt(_v.clone(), T); hud.scanFlash(); sfx.scan(); carlos.augeBlitz(); alarm.laerm(AL.scan, player.pos, 'scan'); hud.toast('SCAN · ' + SCAN_HOLD + ' S IM GEDÄCHTNIS', 1.6); } }
    else if (!scan.active) { scan.trigger(player.pos); hud.scanFlash(); sfx.scan(); carlos.augeBlitz(); alarm.laerm(AL.scan, player.pos, 'scan'); }
  }

  if (karte && !state.ui) {
    const z = karte.update(dt, player, rig.yaw);
    if (z) {
      hud.toast(z.art === 'passerelle' ? 'HAUPTBAHNHOF' : z.station.toUpperCase(), 1.4);
      if (auftrag.fertig) auftrag.abgeben(beute, alarm.stufe >= 3);   // nach dem Auftrag: Beute am Abgang abgeben (solange er läuft, gehört sie auf den Tresen)
      karteAuf('reise', z);
    }
  }
  carlos.setTransform(player.pos.x, player.visualY, player.pos.z, player.yaw);
  carlos.update(dt, {
    speed: player.actualSpeed, careful: player.careful, running: player.running, stumbling: player.stumbling,
    idleTime: player.idleTime, grounded: player.grounded || !!player.wandlauf, bal: player.bal, yawRate: player.yawRate,   // Wandlauf: Lauf-Zyklus wie am Boden
    wandlauf: player.wandlauf ? player.wandlauf.seite : 0, schmal: player.schmal || 0,
    bodenT: bodenZeit(), rollVor: !player.grounded && (player.rollWunsch > 0 || inp.lower),
    longAccel: player.longAccel, grade: player.grade, stabilize: player.stabilize,
    hocke: player.hocke, sliding: player.slideT >= 0, prep: player.jumpPrep >= 0 ? Math.min(1, player.jumpPrep / 0.09) : 0,
    vy: player.vy, landDip: player.landDip, landT: player.landT, peek: player.cover ? player.cover.peek : 0, peekSeite: player.cover ? player.cover.dir : 1,
    grapple: player.grapple, vault: player.vault ? player.vault.p : -1, flip: player.flip ? player.flip.p : (player.flipPending && player.jumpPrep >= 0 ? 0 : -1), stamina: player.stamina,
    schub: player.schub, flipArt: player.flip ? player.flip.art : (player.flipPending ? player.flipArt : null), stampf: !!player.stampf,
  });
  if (kiosk) rig.firstPerson = kiosk.update(player);
  if (brille) brille.update(dt, player);
  wellenUpdate(dt);
  if (tick.fangBlick > 0 && alarm.faenger) {
    tick.fangBlick -= real;
    const d = _v.copy(alarm.faenger.g.position).sub(camera.position).normalize(), k = Math.min(1, real * 9);
    const zy = Math.atan2(-d.x, -d.z), zp = -Math.asin(THREE.MathUtils.clamp(d.y, -1, 1));
    rig.yaw += Math.atan2(Math.sin(zy - rig.yaw), Math.cos(zy - rig.yaw)) * k; rig.pitch += (zp - rig.pitch) * k;
  }
  rig.update(real, look, player);                    // Kamera in Echtzeit (auch in der Zeitlupe direkt steuerbar)
  if (drohnen) drohnen.update(dt, player, camera);
  alarm.update(dt, player, drohnen);
  for (const e of alarm.events) {
    if (e.type === 'stufe' && !alarm.faenger) {          // beim Fang keine Meldung über dem Countdown
      if (e.stufe > e.von) { sfx.thud(0.3 + 0.2 * e.stufe); hud.toast(['', 'AUFMERKSAM · EINE DROHNE KOMMT NACHSEHEN', 'GESUCHT · LEISE BLEIBEN', 'RÄUMUNG · NICHT IM KEGEL BLEIBEN'][e.stufe], 2.6); }
      else hud.toast(e.stufe === 0 ? 'ALLES RUHIG' : 'ALARM SINKT · ' + STUFEN[e.stufe], 1.8);
    }
    if (e.type === 'fang') {
      player.speed = 0; player.slide.set(0, 0, 0); sfx.thud(0.9); rig.shake = Math.max(rig.shake, 0.5);
      tick.fangBlick = 0.7;                                  // die Kamera dreht kurz von selbst zur Drohne, damit man sie anvisieren kann
      hud.toastT = Math.min(hud.toastT || 0, 0.01);          // laufende Meldung weg, sie läge über dem Countdown
    }
    if (e.type === 'befreit') {
      if (e.abgeschossen) { sfx.erfolg(); hud.plus('BEFREIT'); alarm.pegel = Math.max(0, alarm.pegel - 0.5); }
      else hud.toast('ENTKOMMEN', 1.2);
    }
    if (e.type === 'geraeumt') {
      // erwischt: kein Tod – man wird "geräumt" und wacht am Startpunkt wieder auf
      const verloren = beute ? beute.allesAblegen(player) : 0;      // der Rucksack bleibt dort liegen, wo man erwischt wurde
      hud.blende(verloren ? 'GERÄUMT · RUCKSACK VERLOREN' : 'GERÄUMT'); sfx.thud(1); grappler.reset(); respawn(); rig.snap(player.pos, player.yaw);
      alarm.reset(); if (drohnen) { drohnen.stufe = 0; drohnen.beruhigen(); }
    }
  }
  alarm.events.length = 0;
  hud.alarm(alarm.anzeige);
  fang.update(dt, player, alarm.faenger, alarm.anzeige.fang);
  if (alarm.faenger && Math.ceil(alarm.anzeige.rest) !== tick.fangSek) { tick.fangSek = Math.ceil(alarm.anzeige.rest); sfx.ping(6 - tick.fangSek * 2); }
  if (!alarm.faenger) tick.fangSek = 0;
  if (beute) {
    if (inp.nimm && !state.ui) beute.nimm();
    if (inp.ablegen && !state.ui) {
      if (beute.amTresen && beute.rucksack.length) { const art = beute.aufDenTresen(); if (art) auftrag.zaehle(art); }      // im Kreis auf dem Tresen abgeben
      else if (!beute.ablegen(player)) hud.toast('RUCKSACK LEER', 0.9);
    }
    beute.update(dt, player, camera);
    player.last = beute.last;
    for (const e of beute.events) {
      const A = ARTEN[e.art];
      if (e.type === 'genommen') { sfx.thud(0.15); hud.toast('+ ' + A.name + ' · ' + fmtKg(beute.kg) + ' VON ' + fmtKg(20), 1.4); }
      if (e.type === 'abgelegt') { sfx.thud(0.12); hud.toast('− ' + A.name + ' ABGELEGT', 1.0); }
      if (e.type === 'voll') hud.toast('RUCKSACK VOLL · B = ABLEGEN', 1.6);
      if (e.type === 'tresen') { sfx.ping(e.n); sfx.thud(0.12); hud.plus('+ ' + A.name); }
    }
    beute.events.length = 0;
  }
  auftrag.update(dt, player, beute, karte, rig.yaw);
  for (const e of auftrag.events) {
    if (e.type === 'abgegeben') { sfx.thud(0.3); hud.toast(e.gezaehlt ? e.n + ' ABGEGEBEN · INS DORF GESCHICKT' : e.n + ' ABGEGEBEN · VORRAT', 2.4); }
    if (e.type === 'gesperrt') hud.toast('ABGANG GESPERRT · ERST DIE DROHNEN ABSCHÜTTELN', 2.4);
    if (e.type === 'erfuellt') { sfx.erfolg(); if (beute) beute.feier(); rig.shake = Math.max(rig.shake, 0.12); hud.erfolg('AUFTRAG ERFÜLLT', e.titel + ' · DAS DORF HAT SAATGUT UND KONSERVEN'); }
  }
  auftrag.events.length = 0;
  grappler.draw(dt, player, carlos.gripWorld);       // Seil von der tatsächlichen Hand (carlos.gripWorld) bis zum Haken
  carlos.root.visible = rig.fpS < 0.5;   // Ego-Perspektive: Figur (Splats, Füll-Mesh, Schatten) ausblenden
  scan.update(dt, camera);
  if (POINTS) pc.update(dt, player.pos, camera, renderer);
  sfx.setWind(player.actualSpeed);
  followShadow();
  if ((tick.stream = (tick.stream || 0) - dt) <= 0) { tick.stream = 0.5; world.updateStreaming(player.pos); }
  sky.position.copy(camera.position);
  world.updateSpecial(T);

  hud.update(real, {
    camYaw: rig.yaw, bal: player.bal, stamina: player.stamina, exhausted: player.exhausted, mode: player.mode, admin: player.admin, speed: player.actualSpeed,
    stabilize: player.stabilize, inp, place: world.labelAt(player.pos.x, player.pos.z), debugText: debugText(), stream: world.stream,
  });
}

// Schattenkamera folgt dem Spieler, auf Texel gerastert (kein Flimmern)
// Sonnenrichtung ist fest -> Lichtmatrix einmal berechnen; in der Punktwolken-Ansicht gibt es keine Schatten
const _lm = new THREE.Matrix4().lookAt(new THREE.Vector3(), SUN_DIR.clone().negate(), new THREE.Vector3(0, 1, 0));
const _li = _lm.clone().invert(), _c = new THREE.Vector3();
function followShadow() {
  if (POINTS) return;
  _c.copy(player.pos).applyMatrix4(_li);
  const texel = (2 * SH) / sun.shadow.mapSize.x;
  _c.x = Math.round(_c.x / texel) * texel; _c.y = Math.round(_c.y / texel) * texel;
  _c.applyMatrix4(_lm);
  sun.target.position.copy(_c);
  sun.position.copy(_c).addScaledVector(SUN_DIR, 100);
  sun.target.updateMatrixWorld(); sun.updateMatrixWorld();
}

// ---------------- Rendern ----------------
// Durchgang 1: Stadt + Füll-Mesh (schreibt Tiefe, ~3 cm nach hinten versetzt) + Schatten.
// Durchgang 2: Splats mit Tiefentest gegen Durchgang 1 (kein clearDepth) -> Gebäude verdecken Carlos korrekt.
// Schattenkarte nur jedes zweite Bild neu (statische Stadt; nur Carlos' Schatten hinkt max. ein Bild nach)
let frameNo = 0;
const SHADOW60 = params.has('shadow60');      // Mesh-Ansicht: Schattenkarte jedes Bild statt jedes zweite
renderer.shadowMap.autoUpdate = false;
function renderPoints() {
  renderer.info.reset();
  if (atmo) atmo.begin(); else if (post.enabled) post.begin(); else renderer.clear();
  camera.updateMatrixWorld();
  if (atmo) atmo.drawSky(camera, T);
  // 1) unsichtbare Stadt-Meshes nur als Tiefe (leicht nach hinten versetzt) -> Punkte hinter Wänden verdeckt
  if (OCCLUDE) renderer.render(pc.occScene, camera);
  if (atmo && atmo.nah) atmo.nah.draw(camera);   // Kröpcke-Nahbereich: echte Flächen (vor den Punkten, deren Tiefe verwirft Punkte darauf)
  if (bakeP) bakeP.draw(camera);                 // Cycles-Punkte über den Flächen (js/nahpunkte.js)
  // 2) Punktwolke
  camera.layers.set(3); pc.render(renderer, scene, camera);
  if (atmo) atmo.drawParticles(camera, T);
  // 3) Figur (Füll-Mesh / Mesh-Figur), Staub – ohne Stadt-Meshes
  if (atmo && atmo.fig) renderer.shadowMap.needsUpdate = atmo.pc.au.uFigOn.value > 0;   // Eigenschatten der Figur (nur sie wirft hier)
  world.root.visible = false; camera.layers.set(0); renderer.render(scene, camera); world.root.visible = true;
  // 4) Splats
  camera.layers.set(1); renderer.render(scene, camera);
  camera.layers.set(0);
  if (atmo) { world.root.visible = false; atmo.figureLightPass(scene, camera); world.root.visible = true; }
  if (atmo) atmo.end(camera, T); else if (post.enabled) post.end(performance.now() / 1000);
  if (brille) brille.draw(camera, T, rig ? rig.fpS : 0);   // Scan-Overlay über dem fertigen Bild (inkl. Figur)
  grain.draw(performance.now() / 1000);
}
function render() {
  if (POINTS) return renderPoints();
  if ((frameNo++ & 1) === 0 || SHADOW60) renderer.shadowMap.needsUpdate = true;
  renderer.info.reset();
  renderer.clear();
  camera.layers.set(0); renderer.render(scene, camera);
  renderer.shadowMap.needsUpdate = false;
  camera.layers.set(1); renderer.render(scene, camera);
  camera.layers.set(0);
  grain.draw(performance.now() / 1000);
}
renderer.info.autoReset = false;

// ---------------- Leistung ----------------
const perf = { acc: 0, n: 0, fps: 0, ms: 0, fAcc: 0, fN: 0, lastT: performance.now() };
function adapt(rawDt) {
  if (rawDt > 0.25 || params.has('fixedq')) return;
  perf.acc += rawDt; perf.n++;
  if (perf.acc < 2) return;
  const avg = perf.acc / perf.n; perf.acc = perf.n = 0;
  // Punktwolke ist auf schwachen GPUs durch die Punktzahl begrenzt (nicht die Auflösung): zuerst Verdichtungs-Durchgänge sparen
  if (avg > 0.021) {
    if (POINTS && PC.dup > Math.min(2, dupWunsch)) PC.dup--;
    else if (quality > 0.6) { quality = Math.max(0.6, quality - 0.1); layout(); }
  } else if (avg < 0.0145) {
    if (quality < 1) { quality = Math.min(1, quality + 0.05); layout(); }
    else if (POINTS && PC.dup < dupWunsch) PC.dup++;
  }
}
function debugText() {
  if (!hud.debug) return '';
  const i = renderer.info, p = player;
  return `${perf.fps.toFixed(0)} fps  ${perf.ms.toFixed(1)} ms  q ${quality.toFixed(2)} pr ${renderer.getPixelRatio().toFixed(2)}\n`
    + `draw ${i.render.calls}  tris ${(i.render.triangles / 1000).toFixed(0)}k  splats ${carlos.numSplats}\n`
    + (POINTS ? `punkte ${(pc.drawnPts / 1e6).toFixed(2)}M gez. / ${(pc.loadedPts / 1e6).toFixed(1)}M geladen  occ ${OCCLUDE ? 'an' : 'aus'}\n` : '')
    + `pos ${p.pos.x.toFixed(1)} ${p.pos.y.toFixed(2)} ${p.pos.z.toFixed(1)}  v ${p.actualSpeed.toFixed(2)}  ${p.mode}\n`
    + `bal ${p.bal.x.toFixed(2)} ${p.bal.y.toFixed(2)}  grade ${p.grade.toFixed(2)}  rough ${p.rough.toFixed(3)}`;
}

const clock = new THREE.Timer();
function frame(t) {
  requestAnimationFrame(frame);
  clock.update(t);
  const raw = clock.getDelta();
  if (state.ready) {
    adapt(raw);
    const now = performance.now(); perf.fAcc += now - perf.lastT; perf.fN++; perf.lastT = now;
    if (perf.fAcc > 500) { perf.ms = perf.fAcc / perf.fN; perf.fps = 1000 / perf.ms; perf.fAcc = perf.fN = 0; }
    if (!state.simPaused) {
      let dt = Math.min(raw, 0.1);
      const maxStep = player && player.admin ? 1 / 60 : 1 / 30;            // Admin-Tempo: kleinere Schritte gegen Durchtunneln
      while (dt > 1e-6) { const s = Math.min(dt, maxStep); tick(s); dt -= s; }   // große Hänger in Teilschritten
    }
    render();
  } else {
    renderer.clear();
  }
}
requestAnimationFrame(frame);
boot();

// ---------------- Test-Schnittstelle ----------------
window.__game = {
  get world() { return world; },
  get inventar() { return inventar; }, fokus,
  get ready() { return state.ready; },
  setAdmin(on) { setAdmin(on); return player && player.admin; },
  start: startTest,
  setInput(o) { if (!state.test) startTest(); Object.assign(input.script, o); },
  clearInput() { input.script = { __enabled: true }; },
  teleport(x, z, yawDeg) {
    const y = (world.groundAt(x, z, 500, 2000) || { y: 0 }).y;
    player.spawn(x, y, z, yawDeg === undefined ? player.yaw : THREE.MathUtils.degToRad(yawDeg));
    rig.snap(player.pos, player.yaw); carlos.setTransform(player.pos.x, player.visualY, player.pos.z, player.yaw);
  },
  // deterministisch simulieren (Echtzeit pausiert), danach einmal rendern
  step(seconds, dt = 1 / 60) {
    if (!state.test) startTest();
    state.simPaused = true;
    const n = Math.max(1, Math.round(seconds / dt));
    for (let i = 0; i < n; i++) tick(dt);
    render();
    return this.state();
  },
  pause(b = true) { state.simPaused = b; },
  render() { render(); },
  // Kamera frei setzen (nur Tests): Simulation pausiert, ein Bild rendern
  lookFrom(px, py, pz, tx, ty, tz) { state.simPaused = true; camera.position.set(px, py, pz); camera.lookAt(tx, ty, tz); camera.updateMatrixWorld(); render(); },
  state() {
    const p = player, c = carlos;
    return {
      pos: [+p.pos.x.toFixed(3), +p.pos.y.toFixed(3), +p.pos.z.toFixed(3)], yawDeg: +THREE.MathUtils.radToDeg(p.yaw).toFixed(1),
      speed: +p.actualSpeed.toFixed(3), cmdSpeed: +p.speed.toFixed(3), mode: p.mode, grounded: p.grounded, sliding: !!p.sliding,
      stamina: +p.stamina.toFixed(3), exhausted: p.exhausted, bal: { x: +p.bal.x.toFixed(3), y: +p.bal.y.toFixed(3) },
      stumbles: p.stumbles, stumbling: p.stumbling, grade: +p.grade.toFixed(3), rough: +p.rough.toFixed(4),
      anim: Object.fromEntries(Object.entries(c.w).map(([k, v]) => [k, +v.toFixed(3)])), phase: +c.phase.toFixed(3),
      cam: { pos: camera.position.toArray().map((v) => +v.toFixed(2)), dist: +rig.cur.toFixed(2), yawDeg: +THREE.MathUtils.radToDeg(rig.yaw).toFixed(1) },
      place: world.labelAt(p.pos.x, p.pos.z)?.name || null, source: world.source,
    };
  },
  scan() { input.script.scan = true; },
  stumble() { player.triggerStumble('test'); },
  setCamera({ yaw, pitch, dist } = {}) {
    if (yaw !== undefined) rig.yaw = THREE.MathUtils.degToRad(yaw);
    if (pitch !== undefined) rig.pitch = THREE.MathUtils.degToRad(pitch);
    if (dist !== undefined) { rig.dist = dist; rig.cur = dist; }
  },
  setQuality(q) { quality = q; layout(); },
  // Grappler-Testzugang (feste Zustände für Screenshots); Eingaben per setInput({ aim, fire, reel, lower, jump, forward … })
  grapple: {
    get g() { return grappler; }, GR,
    info() {
      const g = player.grapple, r = (v) => v ? v.toArray().map((x) => +x.toFixed(2)) : null;
      return g ? { state: g.state, t: +g.t.toFixed(2), aimValid: g.aimValid, target: r(g.target), anchor: r(g.anchor), hook: r(g.hook), grip: r(g.grip), bodyUp: r(g.bodyUp), speed: +g.speed.toFixed(2), taut: +g.taut.toFixed(2), reel: +g.reel.toFixed(2), swing: +g.swing.toFixed(2), ledge: g.ledge ? { k: +g.ledge.k.toFixed(2) } : null, wall: g.wall, ropeLen: +g.ropeLen.toFixed(2), pos: r(player.pos), grounded: player.grounded, why: grappler.aim.why }
        : { state: null, pos: r(player.pos), grounded: player.grounded, hookMode: grappler.hookMode };
    },
    // Kamera so drehen, dass die Bildmitte auf (x,y,z) zeigt (für Ziel-Tests)
    aimAt(x, y, z) {
      const t = new THREE.Vector3(x, y, z), p = camera.position;
      for (let i = 0; i < 4; i++) {     // Kamera-Pivot verschiebt sich mit der Drehung -> ein paar Runden
        const d = t.clone().sub(p).normalize();
        rig.yaw = Math.atan2(-d.x, -d.z); rig.pitch = -Math.asin(THREE.MathUtils.clamp(d.y, -1, 1));
        rig.update(0, { dx: 0, dy: 0, wheel: 0 }, player);
      }
    },
    // am festen Anker hängen: Körper im Abstand len unter dem Anker, um angDeg zur Senkrechten ausgelenkt (Richtung yawDeg)
    hangAt(ax, ay, az, len = 8, angDeg = 0, yawDeg = 0, { vel = [0, 0, 0], nrm = null } = {}) {
      if (!state.test) startTest();
      const a = new THREE.Vector3(ax, ay, az), an = THREE.MathUtils.degToRad(angDeg), yw = THREE.MathUtils.degToRad(yawDeg);
      const Lc = len + GR.gripH - GR.comH;
      const C = a.clone().add(new THREE.Vector3(Math.sin(an) * Math.sin(yw), -Math.cos(an), Math.sin(an) * Math.cos(yw)).multiplyScalar(Lc));
      grappler.reset(); player.grounded = false; player.vel.fromArray(vel);
      player.pos.copy(C).y -= GR.comH;
      grappler.attach(player, a, nrm ? new THREE.Vector3(...nrm) : new THREE.Vector3(0, 0, 1), null);
      grappler.owned = true; grappler.C.copy(C); grappler.v.fromArray(vel); grappler.Lc = Lc;
      grappler.u.copy(a).sub(C).normalize(); player.pos.copy(C).addScaledVector(grappler.u, -GR.comH);
      grappler.publish(player, {}); grappler.ringT = 9;
      return this.info();
    },
    shoot() { input.script.fire = true; },
    release() { input.script.jump = true; },
  },
  perf: () => ({ fps: perf.fps, ms: perf.ms, quality, calls: renderer.info.render.calls, tris: renderer.info.render.triangles }),
  get player() { return player; }, get carlos() { return carlos; }, get rig() { return rig; }, get karte() { return karte; }, get gel() { return gel; }, get kiosk() { return kiosk; },
  karteAuf, reiseAn,
  world, scene, camera, renderer, spark, P, fillerPush, scanUniforms, hud, input, pc, PC, post,
  get atmo() { return atmo; }, get brille() { return brille; }, get drohnen() { return drohnen; }, alarm, auftrag, fang, get grappler() { return grappler; }, get beute() { return beute; }, get nah() { return nah; }, get bakeP() { return bakeP; },
  setLook(p) { POINTS = !!p; applyLook(); }, setOcclude(o) { OCCLUDE = !!o; },
};
