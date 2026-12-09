// Carlos: geriggte Füll-Mesh + fotoreale Gaussian Splats (Spark), gemeinsam per Skelett animiert.
// Übernommen/angepasst aus startbildschirm_demo/main.js (loadFigure, updateSplatSkin, SplatSkinning-Setup).
// Unterschied hier: die Füllung schreibt Tiefe, aber ~3 cm entlang des Sehstrahls nach hinten versetzt, damit
// Gebäude Carlos korrekt verdecken, seine eigene Füllung aber nie seine Splats verdeckt.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { SplatMesh, SplatSkinning } from '@sparkjsdev/spark';

// Spielfigur aus ?figur= (vom Startbildschirm); Standard Carlos. handsInPockets: Arme bleiben ruhig (keine Balance-Arme).
// mesh: texturiertes Mesh ohne Splats (nur <id>.glb)
const FIGS = {   // ältere Testfiguren (person1, mohammad, daunenjacke, trainingsjacke, jackemesh) liegen in archiv/figuren_alt/
  bv9: { base: 'assets/bv9/', sh: 3 }, bv10: { base: 'assets/bv10/', sh: 3 }, bv11: { base: 'assets/bv11/', sh: 3 }, bv12: { base: 'assets/bv12/', sh: 3 },
  andis: { base: 'assets/andis/', sh: 3, pushHead: 0.10 },
  // mech = Roboter aus festen Panzerteilen auf dem LUCA-1-Skelett (figuren/mech/bau_mech.py), eigene PBR-Materialien mit Szenenlicht
  // rutschPhasen [Einstieg-Ende, Gleitschleifen-Ende, Clip-Ende] in s: Slide-Clip mit Einstieg -> Gleitschleife -> Aufstehen (figuren/mech/rutschen_mech.py)
  mech: { base: 'assets/mech/', mesh: true, pbr: true, lockereArme: true, rutschPhasen: [0.25, 0.75, 1.25] } };   // andis = SplatKing-LiDAR-Scan 23.11.2026, Spirula-Splat, figur_finger.py wie LUCA 1 (figuren/andis/BAU.md)   // bv12 = Carlos (Mantel + Schal mit Stoff-Knochen)   // Bothfeld-Vahrenheide 9-11: Skelett mit Fingern (figur_finger.py)
const wanted = new URLSearchParams(location.search).get('figur');
const ID = FIGS[wanted] ? wanted : 'bv9', BASE = FIGS[ID].base;              // Standard: Luca 1
export const FIGURE = { id: ID, ...FIGS[ID] };
// Füll-Mesh-Tiefe so weit nach hinten versetzt, dass es die Splats nicht verdeckt. Standard 3 cm; Andis' Füll-Mesh liegt an
// Gesicht/Kapuze bis ~4 cm vor den deckenden Splats (sonst verwaschenes Gesicht aus Mesh-Eckfarben) -> 10 cm, aber NUR an Kopf/Hals
// (pushHead, über die Skin-Gewichte): am ganzen Körper verdeckte das 10 cm zurückgesetzte Mesh von hinten die Hände nicht mehr,
// sie schimmerten durch die halbtransparente Jacke (Fleck am Gesäß) – 2026-11-26.
export const fillerPush = { value: FIGURE.push ?? 0.03 };
const fillerPushHead = { value: FIGURE.pushHead ?? FIGURE.push ?? 0.03 };
const fillerHeadBones = { value: new THREE.Vector4(-1, -1, -1, -1) };   // Knochen-Indizes Kopf/Hals im Skelett
// Figuren im Spiel etwas dunkler (passt zum dunklen Punktwolken-Raum)
export const FIG_DARK = 0.66;
const BASE_TINT = new THREE.Color(FIG_DARK, FIG_DARK, FIG_DARK);   // Splats (und Füll-Mesh-Grundfarbe) abgedunkelt

const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const smooth = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
const damp = (a, b, k, dt) => a + (b - a) * (1 - Math.exp(-k * dt));
const lerp = THREE.MathUtils.lerp;
// Grappler (grappler_posen.py): Faust in Hang/Reel bei (0, GRIP_H, 0) im Figurrahmen, Dachkante im Ledge-Clip bei LEDGE_EDGE
const GRIP_H = 2.05;
const LEDGE_EDGE = new THREE.Vector3(0, 1.98, 0.20);
const _gv = Array.from({ length: 10 }, () => new THREE.Vector3());
const _gq = [new THREE.Quaternion(), new THREE.Quaternion(), new THREE.Quaternion()];
const UP = new THREE.Vector3(0, 1, 0), ZF = new THREE.Vector3(0, 0, 1);

function fillerMaterial() {
  // beidseitig: in gebeugten Posen (Knie, Ellbogen) und an Stellen mit umgedrehten Dreiecken war das Füll-Mesh von außen
  // durchlöchert (Rückseiten weggeschnitten) -> man sah durch die Figur (2026-11-26)
  const m = new THREE.MeshBasicMaterial({ vertexColors: true, toneMapped: false, side: THREE.DoubleSide });
  m.color.copy(BASE_TINT);
  m.onBeforeCompile = (sh) => {
    sh.uniforms.uPush = fillerPush; sh.uniforms.uPushHead = fillerPushHead; sh.uniforms.uHeadB = fillerHeadBones;
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', '#include <common>\nuniform float uPush, uPushHead;\nuniform vec4 uHeadB;')
      .replace('#include <project_vertex>', `#include <project_vertex>
	float pushK = uPush;
	#ifdef USE_SKINNING
	{ float hw = 0.0; vec4 si = vec4(skinIndex);
	  for (int k = 0; k < 4; k++) hw += skinWeight[k] * (any(equal(vec4(si[k]), uHeadB)) ? 1.0 : 0.0);
	  pushK = mix(uPush, uPushHead, smoothstep(0.25, 0.75, hw)); }
	#endif
	mvPosition.xyz += normalize(mvPosition.xyz) * pushK;
	gl_Position = projectionMatrix * mvPosition;`);
  };
  m.customProgramCacheKey = () => 'carlos-filler-push';
  return m;
}

export async function loadCarlos(scene) {
  const loader = new GLTFLoader();
  const [gltf, skinBuf, splat] = await Promise.all([
    loader.loadAsync(BASE + ID + '.glb'),
    FIGURE.mesh ? null : fetch(BASE + ID + '_skin.bin').then((r) => { if (!r.ok) throw new Error('skin.bin ' + r.status); return r.arrayBuffer(); }),
    FIGURE.mesh ? null : (async () => { const s = new SplatMesh({ url: BASE + ID + '_splats.ply' }); await s.initialized; s.maxSh = FIGURE.sh || 1; if (s.recolor && s.recolor.setScalar) s.recolor.setScalar(FIG_DARK); else s.recolor = new THREE.Color(FIG_DARK, FIG_DARK, FIG_DARK); return s; })(),
  ]);
  return new Character(scene, gltf, skinBuf, splat);
}

class Character {
  constructor(scene, gltf, skinBuf, splat) {
    this.root = new THREE.Group(); this.root.name = 'Carlos';
    this.tilt = new THREE.Group(); this.root.add(this.tilt);
    this.model = gltf.scene; this.tilt.add(this.model);
    let skinned = null;
    this.mechMats = {};                          // PBR-Figur: Materialien nach Namen (Mech_Auge, Mech_Leuchten, Mech_Duesenglut …) für Mechaniken
    this.model.traverse((o) => {
      if (!o.isMesh) return;
      o.castShadow = true; o.receiveShadow = false; o.frustumCulled = false;
      if (FIGURE.pbr) {                          // eigene Materialien aus der GLB behalten, Szenenlicht (Sonne + Himmel) wirkt
        this.mechMats[o.material.name] = o.material;
        if (o.isSkinnedMesh && (!skinned || o.material.name === 'Mech_Panzer')) skinned = o;   // Panzer-Teil enthält den Helm (Scan-Brille sucht Kopf-Vertices)
        return;
      }
      o.material = FIGURE.mesh ? new THREE.MeshBasicMaterial({ map: o.material.map, color: new THREE.Color(FIG_DARK, FIG_DARK, FIG_DARK), toneMapped: false }) : fillerMaterial();   // Mesh-Figur: Scan-Textur, Licht eingebacken
      if (o.isSkinnedMesh) skinned = o;
    });
    this.skinned = skinned; this.meshMat = skinned.material;
    { const hb = skinned.skeleton.bones.map((b, i) => (/head|neck|spine\.?00[56]$/i.test(b.name) ? i : -1)).filter((i) => i >= 0).slice(0, 4);
      fillerHeadBones.value.set(hb[0] ?? -1, hb[1] ?? -1, hb[2] ?? -1, hb[3] ?? -1); this.headBones = hb.map((i) => skinned.skeleton.bones[i].name); }
    scene.add(this.root);

    this.splat = null; this.skin = null; this.numSplats = 0;
    if (!FIGURE.mesh) {
      // Splats als Geschwister des SkinnedMesh -> gleicher lokaler Frame wie die Mesh-Vertices
      skinned.parent.add(splat);
      splat.position.copy(skinned.position); splat.quaternion.copy(skinned.quaternion); splat.scale.copy(skinned.scale);
      const n = splat.numSplats, bones = skinned.skeleton.bones;
      const skin = new SplatSkinning({ mesh: splat, numSplats: n, numBones: bones.length });
      const raw = new Uint8Array(skinBuf);
      if (raw.length !== n * 8) console.warn('Carlos: skin/splat count mismatch', raw.length / 8, n);
      for (let i = 0; i < n; i++) {
        const o = i * 8, d = i * 4;
        for (let k = 0; k < 4; k++) skin.skinData[d + k] = raw[o + 4 + k] + (raw[o + k] << 8);
      }
      skin.skinTexture.needsUpdate = true;
      const I = new THREE.Quaternion(), Z0 = new THREE.Vector3();
      for (let b = 0; b < bones.length; b++) skin.setRestQuatPos(b, I, Z0);
      splat.skinning = skin;
      splat.updateGenerator();
      splat.recolor = BASE_TINT.clone();
      splat.layers.set(1);                       // eigener Render-Durchgang (Spark prüft die Layer der SplatMeshes)
      this.splat = splat; this.skin = skin; this.numSplats = n;
    }

    this.bones = {};
    this.model.traverse((o) => { if (o.isBone) this.bones[o.name.replace(/\./g, '')] = o; });

    // ---------- Animation: alle Clips laufen, Zeiten und Gewichte setzen wir selbst ----------
    this.mixer = new THREE.AnimationMixer(this.model);
    const clip = (s) => gltf.animations.find((a) => a.name === `${ID}_${s}`);
    const mk = (c) => { if (!c) return null; const a = this.mixer.clipAction(c); a.setLoop(THREE.LoopRepeat, Infinity); a.play(); a.setEffectiveWeight(0); a.timeScale = 0; return a; };
    this.idle = mk(clip('Idle_Breathing') || gltf.animations[0]);
    this.walk = mk(clip('Walk')); this.run = mk(clip('Run')); this.stumbleA = mk(clip('Stumble'));
    this.fidgets = ['Pockets', 'HeadTilt_L', 'HeadTilt_R'].map(clip).filter(Boolean).map(mk);
    // Bewegungs-Clips aus Blender (sprung_posen.py): Zeit wird aus dem Zustand gesetzt, nicht linear abgespielt
    this.jumpA = mk(clip('Jump'));
    this.railA = { 1: mk(clip('RailSit_R')), '-1': mk(clip('RailSit_L')) };
    this.hopA = { 1: mk(clip('RailHop_R')), '-1': mk(clip('RailHop_L')) };
    this.slideA = mk(clip('Slide'));
    this.vaultA = mk(clip('Vault'));             // Übersteigen (nur Figuren mit diesem Clip, z. B. Mech); Zeit = Bahn-Fortschritt
    this.backflipA = mk(clip('Backflip'));       // Rückwärtssalto (Mech); Zeit = Flug-Fortschritt
    // weitere Tricks rechnerisch aus dem Rückwärtssalto: gleiche Hock-Posen, andere Drehung der Wurzel (siehe trickClip)
    this.trickA = {};
    if (this.backflipA) {
      const bf = clip('Backflip'), X = new THREE.Vector3(1, 0, 0), Y = new THREE.Vector3(0, 1, 0), Z = new THREE.Vector3(0, 0, 1), qa = new THREE.Quaternion(), qb = new THREE.Quaternion();
      const sm = (a, b, x) => { const t = Math.max(0, Math.min(1, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
      const arten = {
        front: (th) => qa.setFromAxisAngle(X, -th),                                             // Vorwärtssalto: Drehung umgekehrt
        sideL: (th) => qa.setFromAxisAngle(Z, th),                                              // Seitwärtssalto nach links (Kopf geht nach links)
        sideR: (th) => qa.setFromAxisAngle(Z, -th),
        twist: (th, u) => qa.setFromAxisAngle(X, th).multiply(qb.setFromAxisAngle(Y, 2 * Math.PI * sm(0.18, 0.86, u))),   // Rückwärtssalto mit ganzer Schraube
      };
      for (const n in arten) { const c = this.trickClip(bf, n, arten[n]); if (c) this.trickA[n] = mk(c); }
    }
    this.sneakA = mk(clip('Sneak'));
    this.crouchA = mk(clip('Crouch'));          // geduckt stehen (Schleichen ohne Tempo, niedrige Deckung)
    // Grappler-Clips (grappler_posen.py, pipeline/grappler/BEWEGUNG.md). Aim/Fire nur Oberkörper-Spuren (überlagern Stehen/Gehen),
    // alle anderen ganzkörperig; Zeiten kommen aus player.grapple (Zustand, Pendelphase, Einholen, Kanten-Fortschritt).
    const oben = (c) => {
      if (!c) return null;
      const keep = (n) => /^(spine00[3-6]|shoulder|upper_arm|forearm|hand|palm|thumb|f_)/.test(n);
      return new THREE.AnimationClip(c.name + '_oben', c.duration, c.tracks.filter((t) => keep(t.name.split('.')[0])));
    };
    this.gr = { aim: mk(oben(clip('GrappleAim'))), fire: mk(oben(clip('GrappleFire'))), hang: mk(clip('GrappleHang')), reel: mk(clip('GrappleReel')),
      rel: mk(clip('GrappleRelease')), flip: mk(clip('GrappleFlip')), ledge: mk(clip('GrappleLedge')), land: mk(clip('GrappleLand')), roll: mk(clip('GrappleRoll')) };
    this.grActs = new Set(Object.values(this.gr).filter(Boolean));
    // Hüft-Spur des Ledge-Clips: deren Wurzelbewegung wird in applyGrapple mit genau dem Clip-Gewicht abgezogen
    const lTr = this.gr.ledge && this.gr.ledge.getClip().tracks.find((t) => t.name === this.bones?.spine?.name + '.position');
    this._ledgePelv = lTr ? lTr.createInterpolant() : null;
    this.G = { w: { aim: 0, fire: 0, hang: 0, reel: 0, rel: 0, flip: 0, ledge: 0, land: 0, roll: 0 }, s: 0, relT: 0, flug: false, flip: false,
      landT: -1, landRoll: false, vyAir: 0, prevUp: new THREE.Vector3(0, 1, 0), om: 0, lag: 0, lagV: 0, last: null, tq: new THREE.Quaternion(), tp: new THREE.Vector3(), aktiv: 0 };
    this.model.updateMatrixWorld(true);
    this._spineRestL = this.bones.spine.position.clone();                    // Hüftknochen lokal in Ruhe
    this._pelvRest = new THREE.Vector3().setFromMatrixPosition(new THREE.Matrix4().copy(this.model.matrixWorld).invert().multiply(this.bones.spine.matrixWorld));   // Becken in Ruhe (Modellraum)
    this.gripWorld = null;                      // tatsächliche Position der Seilhand (Faust), solange der Grappler benutzt wird
    this.gripH = GRIP_H;                         // Faust über dem Fußpunkt in den Hänge-Clips (Mechanik: grip = pos + bodyUp * gripH)
    this.grapple = null;                         // Testzugang (Konsole: __carlos.grapple = {...}), falls st.grapple nicht übergeben wird
    window.__carlos = this;
    this.spr = { w: 0, t: 0 }; this.gel = { w: 0, t: 0, hop: 0 }; this.rut = { w: 0, t: 0 };
    this.loco = { walk: this.analyze(this.walk), run: this.analyze(this.run), sneak: this.analyze(this.sneakA) };
    this.hockW = 0;
    this.phase = 0; this.idleT = 0;
    this.stumbleT = -1;
    this.fidget = null; this.fidgetT = 0; this.fidgetW = 0; this.nextFidget = 6;
    this.w = { idle: 1, walk: 0, run: 0, stumble: 0, fidget: 0 };
    this.lean = { x: 0, y: 0, arms: 0, bank: 0, pitch: 0 };
    this.onStep = null;
    this._q = new THREE.Quaternion(); this._pq = new THREE.Quaternion(); this._ax = new THREE.Vector3();
    this._fwd = new THREE.Vector3(); this._left = new THREE.Vector3(); this._tq = new THREE.Quaternion();
    this._m = new THREE.Matrix4(); this._inv = new THREE.Matrix4(); this._p = new THREE.Vector3(); this._s = new THREE.Vector3(); this._qq = new THREE.Quaternion();
  }

  // Lauf-Clip vermessen: Bodengeschwindigkeit des Standfußes (-> Strecke pro Zyklus) und Phase "linker Fuß vorn"
  analyze(action) {
    if (!action) return null;
    const clip = action.getClip(), dur = clip.duration, N = 60;
    const fl = this.bones.footL, fr = this.bones.footR, hips = this.bones.spine;
    for (const a of this.mixer._actions) a.setEffectiveWeight(0);
    action.setEffectiveWeight(1);
    const L = [], R = [], H = [];
    const v = new THREE.Vector3();
    this.root.updateMatrixWorld(true);
    const inv = new THREE.Matrix4().copy(this.model.matrixWorld).invert();
    for (let i = 0; i <= N; i++) {
      action.time = Math.min(dur - 1e-4, (i / N) * dur);
      this.mixer.update(0);
      this.model.updateMatrixWorld(true);
      L.push(v.setFromMatrixPosition(fl.matrixWorld).applyMatrix4(inv).clone());
      R.push(v.setFromMatrixPosition(fr.matrixWorld).applyMatrix4(inv).clone());
      H.push(v.setFromMatrixPosition(hips.matrixWorld).applyMatrix4(inv).clone());
    }
    const speeds = [];
    let best = -Infinity, bestI = 0, minY = Infinity;
    for (let i = 0; i <= N; i++) minY = Math.min(minY, L[i].y, R[i].y);
    for (let i = 0; i < N; i++) {
      const dt = dur / N;
      for (const F of [L, R]) {
        if (F[i].y < minY + 0.035 && F[i + 1].y < minY + 0.035) speeds.push((F[i].z - F[i + 1].z) / dt);   // Standfuß gleitet nach hinten
      }
      const d = L[i].z - R[i].z; if (d > best) { best = d; bestI = i; }
    }
    speeds.sort((a, b) => a - b);
    const med = speeds.length ? speeds[speeds.length >> 1] : 0;
    const rootMotion = H[N].z - H[0].z;
    action.setEffectiveWeight(0); action.time = 0;
    const res = { dur, speed: med, cycle: Math.max(0.3, med * dur), offset: bestI / N, rootMotion, stride: best };
    return res;
  }

  // st: { speed, mode, careful, running, stumbling, idleTime, grounded, bal:{x,y}, yawRate, longAccel, grade, stabilize }
  // Sprungdüsen gezündet (Doppelsprung): Glut in Rücken-/Wadendüsen hell aufleuchten lassen, klingt in update ab
  duese() { this.glut = 1; }
  // Trick-Clip aus dem Rückwärtssalto: je Schlüsselbild die Salto-Drehung der Wurzel (Winkel th um die Querachse X, 0 … −2π)
  // herausrechnen und durch dreh(th, u) ersetzen; die Hock-/Streck-Posen aller anderen Knochen bleiben. u = Fortschritt 0..1.
  trickClip(bf, name, dreh) {
    const wn = this.bones.spine && this.bones.spine.name, tr = bf && bf.tracks.find((t) => t.name === wn + '.quaternion');
    if (!tr) return null;
    const v = tr.values, n = v.length / 4, out = new Float32Array(v.length);
    const q0i = new THREE.Quaternion(v[0], v[1], v[2], v[3]), q0 = q0i.clone(); q0i.invert();
    const q = new THREE.Quaternion(), d = new THREE.Quaternion(), rx = new THREE.Quaternion(), X = new THREE.Vector3(1, 0, 0), prev = new THREE.Quaternion();
    let thP = 0;
    for (let k = 0; k < n; k++) {
      q.set(v[k * 4], v[k * 4 + 1], v[k * 4 + 2], v[k * 4 + 3]);
      d.copy(q).multiply(q0i);                                                   // Drehung gegenüber dem Start (Elternraum)
      let th = 2 * Math.atan2(d.x, d.w);
      while (th - thP > Math.PI) th -= 2 * Math.PI; while (th - thP < -Math.PI) th += 2 * Math.PI; thP = th;
      const rest = rx.setFromAxisAngle(X, -th).multiply(d);                      // was neben dem Salto übrig bleibt (Pose der Wurzel)
      q.copy(dreh(th, k / (n - 1))).multiply(rest).multiply(q0);
      if (k > 0 && q.dot(prev) < 0) q.set(-q.x, -q.y, -q.z, -q.w);               // Vorzeichen stetig (volle Drehungen)
      prev.copy(q); out[k * 4] = q.x; out[k * 4 + 1] = q.y; out[k * 4 + 2] = q.z; out[k * 4 + 3] = q.w;
    }
    const tracks = bf.tracks.map((t) => t === tr ? new THREE.QuaternionKeyframeTrack(tr.name, tr.times, out) : t);
    return new THREE.AnimationClip(bf.name + '_' + name, bf.duration, tracks);
  }
  // Abrollen auf Knopfdruck (player-Ereignis 'rolle'): Roll-Clip ab der nächsten Aktualisierung, egal ob vorher am Seil
  rolle() { this.G.rollZwang = true; }
  // Stampfer-Einschlag: tiefe Landehocke (GrappleLand) erzwingen
  einschlag() { this.G.landZwang = true; }
  // Stampfer in der Luft: Körper gestreckt nach unten, Knie leicht angezogen, Arme hoch – klare Silhouette beim Sturz
  stampfPose(dt, st) {
    const G = this.G, b = this.bones, wS = G.stW = damp(G.stW || 0, st.stampf ? 1 : 0, st.stampf ? 16 : 9, dt);
    if (wS < 1e-3) return;
    const [fwd, left] = this.achsen();
    this.rotWorld(b.spine, left, 0.12 * wS);
    this.root.updateMatrixWorld(true);
    for (const [sd, sg] of [['R', -1], ['L', 1]]) {
      if (b['upper_arm' + sd]) this.rotWorld(b['upper_arm' + sd], fwd, sg * 2.25 * wS);          // Arme aus dem Hängen nach außen-oben
      this.rotWorld(b['thigh' + sd], left, (sd === 'L' ? -0.55 : -0.15) * wS);                    // ein Knie höher
      this.rotWorld(b['shin' + sd], left, (sd === 'L' ? 0.95 : 0.35) * wS);
    }
    this.root.updateMatrixWorld(true);
  }
  // Scan (F): Scanner-Auge blitzt hell auf
  augeBlitz() { this.blitz = 1; }

  // Mech-Leuchtteile an die Mechanik koppeln: Düsenglut (Doppelsprung), Auge (Scan-Blitz + Ruhe-Puls),
  // Leuchtstreifen = Ausdauer-Anzeige (dunkler bei leerem Konto, Flackern kurz vor Erschöpfung)
  mechLicht(dt, st) {
    const MM = this.mechMats; if (!MM) return;
    const t = (this._mlT = (this._mlT || 0) + dt);
    const basis = (m) => { if (m.userData.basisEI === undefined) m.userData.basisEI = m.emissiveIntensity ?? 1; return m.userData.basisEI; };
    const glut = MM.Mech_Duesenglut;
    if (glut) { this.glut = Math.max(0, (this.glut || 0) - dt * 2.4); glut.emissiveIntensity = basis(glut) * (1 + this.glut * 5); }
    const auge = MM.Mech_Auge;
    if (auge) {
      this.blitz = Math.max(0, (this.blitz || 0) - dt * 1.7);
      const puls = st.speed < 0.3 ? 0.14 * Math.sin(t * 1.8) : 0;
      auge.emissiveIntensity = basis(auge) * (1 + puls + this.blitz * 2.4);
    }
    const str = MM.Mech_Leuchten;
    if (str && st.stamina !== undefined) {
      const flacker = st.stamina < 0.25 ? 0.3 * (0.5 + 0.5 * Math.sin(t * 13)) : 0;   // fast leer: nervöses Flackern
      str.emissiveIntensity = basis(str) * (0.25 + 0.75 * st.stamina + flacker);
    }
  }

  update(dt, st) {
    this.mechLicht(dt, st);
    const v = st.speed;
    const W = this.loco.walk, R = this.loco.run;
    const walkRef = W ? W.speed : 1.4, runRef = R ? R.speed : 4.0;

    // --- Fortbewegungs-Mischung nach Tempo ---
    let wI, wW, wR, u = 0, t = 0;
    const vWalkFull = Math.min(walkRef, 1.25);
    if (v <= vWalkFull) { t = smooth(0.02, vWalkFull, v); wI = 1 - t; wW = t; wR = 0; }
    else { u = smooth(Math.max(vWalkFull, 1.6), Math.max(runRef * 0.92, 3.3), v); wI = 0; wW = 1 - u; wR = u; }
    if (!st.grounded) { wI *= 0.5; }

    // gemeinsame Phase (Walk/Run synchron), Schrittlänge bei langsamem Tempo kürzer
    const strideK = v < walkRef ? lerp(0.55, 1, clamp(v / walkRef, 0, 1)) * (st.careful ? 0.85 : 1) : 1;
    const fast = v > runRef * 1.15 ? Math.pow(v / (runRef * 1.15), 0.62) : 1;   // Admin-Tempo: laengere Schritte statt Zappeln
    const cycle = lerp(W ? W.cycle : 1.6, R ? R.cycle : 3.0, u) * strideK * fast;
    const prevPhase = this.phase;
    if (st.grounded) this.phase = (this.phase + (v * dt) / cycle) % 1;
    // Fußkontakte bei Phase 0 (links) und 0.5 (rechts)
    if (this.onStep && v > 0.3 && st.grounded) {
      if (prevPhase > this.phase) this.onStep('L', v);
      else if (prevPhase < 0.5 && this.phase >= 0.5) this.onStep('R', v);
    }
    if (this.walk) this.walk.time = ((this.phase + W.offset) % 1) * W.dur;
    if (this.run) this.run.time = ((this.phase + R.offset) % 1) * R.dur;
    this.idleT = (this.idleT + dt) % this.idle.getClip().duration;
    this.idle.time = this.idleT;

    // --- Stolpern (einmalig) ---
    if (st.stumbling && this.stumbleT < 0 && this.stumbleA) this.stumbleT = 0;
    let wS = 0;
    if (this.stumbleT >= 0) {
      const d = this.stumbleA.getClip().duration;
      this.stumbleT += dt;
      wS = smooth(0, 0.12, this.stumbleT) * (1 - smooth(d - 0.38, d, this.stumbleT));
      this.stumbleA.time = Math.min(this.stumbleT, d - 1e-3);
      if (this.stumbleT >= d) this.stumbleT = -1;
    }

    // --- Idle-Gesten nach längerem Stehen ---
    if (this.fidget) {
      const d = this.fidget.getClip().duration;
      this.fidgetT += dt;
      const target = st.idleTime > 0.05 && !st.stumbling ? 1 - smooth(d - 0.5, d, this.fidgetT) : 0;
      this.fidgetW = damp(this.fidgetW, target, target > this.fidgetW ? 6 : 9, dt);
      this.fidget.time = Math.min(this.fidgetT, d - 1e-3);
      if (this.fidgetT >= d || (target === 0 && this.fidgetW < 0.01)) { this.fidget.setEffectiveWeight(0); this.fidget = null; this.fidgetW = 0; this.nextFidget = 7 + Math.random() * 7; }
    } else if (st.idleTime > this.nextFidget && this.fidgets.length && !st.stumbling) {
      const pool = this.fidgets.flatMap((a) => (a.getClip().name.endsWith('Pockets') ? [a, a] : [a]));
      this.fidget = pool[Math.floor(Math.random() * pool.length)];
      this.fidgetT = 0; this.fidgetW = 0;
    }
    if (st.idleTime === 0 && !this.fidget) this.nextFidget = Math.max(this.nextFidget, 6);
    const wF = this.fidget ? this.fidgetW * (1 - this.hockW) : 0;   // keine Kopf-Gesten aus dem Stand heraus, solange geduckt

    // --- Grappler: Zustand -> Clip-Gewichte/-Zeiten (ganzkörperige Grappler-Clips verdrängen alle anderen Ebenen) ---
    const gOv = this.grappleZustand(dt, st);

    // --- Sprung-Clip: Ausholen 0..0.2, Flug 0.2..0.72 (aus vy), Landung 0.72..1 ---
    const SP = this.spr; let zielJ = 0;
    if (this.jumpA && gOv < 0.02 && !this.G.flug) {
      const v0 = 3.9;
      if ((st.prep || 0) > 0) { zielJ = 1; SP.t = 0.2 * st.prep; }
      else if (!st.grounded) { zielJ = 1; SP.t = 0.2 + 0.52 * clamp((v0 - (st.vy || 0)) / (2 * v0), 0, 1); }
      else if ((st.landT ?? 9) < 0.32 && SP.w > 0.05) { zielJ = 1; SP.t = 0.72 + 0.28 * clamp(st.landT / 0.32, 0, 1); }
      SP.w = damp(SP.w, zielJ, zielJ ? 22 : 7, dt);
      const d = this.jumpA.getClip().duration; this.jumpA.time = Math.min(d - 1e-3, SP.t * d);
    }
    // --- Geländer-Clips: Aufspringen (RailHop) und Sitzen/Rutschen (RailSit), Seite = Treppe rechts (+1) / links (-1) ---
    const GL = this.gel, seite = (this.sitzSeite || 1) > 0 ? 1 : -1, sitz = this.sitz || 0, griff = this.sitzGriff || 0;
    let zielG = 0;
    if (this.railA[seite] && (sitz > 0.001 || griff > 0.001)) {
      zielG = 1;
      const rd = this.railA[seite].getClip().duration; GL.t = (GL.t + dt) % rd; this.railA[seite].time = GL.t;
      const hd = this.hopA[seite] ? this.hopA[seite].getClip().duration : 1;
      GL.hop = sitz >= 0.999 ? 0 : 1;
      if (this.hopA[seite]) this.hopA[seite].time = Math.min(hd - 1e-3, (sitz > 0 ? 0.35 + 0.65 * sitz : 0.35 * griff) * hd);
    }
    GL.w = damp(GL.w, zielG, zielG ? 25 : 9, dt);
    // --- Boden-Rutschen (Slide-Clip, Schleife) ---
    const RU = this.rut;
    if (this.slideA) {
      const an = st.sliding && st.grounded, ph = FIGURE.rutschPhasen;
      if (ph) {
        // Drei Phasen: Einstieg 0..a einmal, Gleiten a..b als Schleife, Aufstehen b..ende einmal (läuft nach dem Rutschen zu Ende)
        const [a, b, ende] = ph;
        if (an && !RU.an) RU.t = 0;
        if (an) { RU.t += dt; if (RU.t >= b) RU.t = a + ((RU.t - a) % (b - a)); }
        else if (RU.t > 0) { if (RU.t < b) RU.t = b; RU.t = Math.min(ende, RU.t + dt); }
        RU.an = an;
        const steht_auf = !an && RU.t > 0 && RU.t < ende - 1e-3;
        RU.w = damp(RU.w, an || steht_auf ? 1 : 0, an || steht_auf ? 20 : 10, dt);
        if (!an && !steht_auf && RU.w < 0.02) { RU.t = 0; RU.w = 0; }   // erst zurückspulen, wenn ausgeblendet (Endpose = Laufpose)
        this.slideA.time = Math.min(RU.t, this.slideA.getClip().duration - 1e-3);
      } else {
        RU.w = damp(RU.w, an ? 1 : 0, an ? 16 : 8, dt);
        const sd = this.slideA.getClip().duration; RU.t = (RU.t + dt) % sd; this.slideA.time = RU.t;
      }
    }
    // --- Übersteigen (Vault): Clip-Zeit folgt dem Bahn-Fortschritt aus player.updateVault ---
    const VA = this.va || (this.va = { w: 0, p: 0 });
    if (this.vaultA) {
      const an = st.vault !== undefined && st.vault !== null && st.vault >= 0;
      if (an) VA.p = st.vault;
      VA.w = damp(VA.w, an ? 1 : 0, an ? 30 : 12, dt);
      const vd = this.vaultA.getClip().duration;
      this.vaultA.time = Math.min(vd - 1e-3, VA.p * vd);
    }
    // --- Rückwärtssalto: Clip-Zeit folgt dem Flug-Fortschritt aus player.update (S + Leertaste) ---
    const BF = this.bf || (this.bf = { w: 0, p: 0, a: null });
    if (this.backflipA) {
      const an = st.flip !== undefined && st.flip !== null && st.flip >= 0;
      if (an) { BF.p = st.flip; BF.a = (st.flipArt && this.trickA[st.flipArt]) || this.backflipA; }   // welcher Trick (back/front/sideL/sideR/twist)
      // Der Salto-Clip blendet schon im Einfedern ein (main.js meldet flip = 0, sobald der Salto ansteht) und verdrängt den
      // Sprung-Clip: vorher gewann der Sprung-Clip noch 4–5 Bilder und der Salto sprang mit schon 60–70° Drehung hinein.
      if (an) SP.w = 0;
      else if (BF.p > 0 && BF.p < 1) BF.p = Math.min(1, BF.p + dt * 5);                              // früh gelandet: Rest der Drehung zügig zu Ende
      BF.w = damp(BF.w, an ? 1 : 0, an ? 35 : 10, dt);
      const fa = BF.a || this.backflipA, bd = fa.getClip().duration;
      fa.time = Math.min(bd - 1e-3, BF.p * bd);
    }
    // Bewegungs-Clips überlagern die Fortbewegung mit zusammen höchstens Gewicht 1 (der Salto verdrängt den Sprung-Clip, siehe oben)
    const ov = Math.min(1, Math.max(SP.w, GL.w, RU.w, VA.w, BF.w));
    // Überblenden statt Umschalten: Anteile nach dem Quadrat der Gewichte (der stärkste dominiert klar, aber der Wechsel
    // z. B. Rutschen -> Sprung läuft über ein paar Bilder; hartes Umschalten ließ die Hüfte bis 50 cm in einem Bild springen).
    const qB = this.backflipA ? BF.w * BF.w : 0, qJ = this.jumpA ? SP.w * SP.w : 0, qG = GL.w * GL.w, qS = this.slideA ? RU.w * RU.w : 0, qV = this.vaultA ? VA.w * VA.w : 0;
    const qSum = qB + qJ + qG + qS + qV, qk = qSum > 1e-8 ? ov / qSum : 0;
    const wB = qB * qk, wJ = qJ * qk, wG = qG * qk, wSl = qS * qk, wV = qV * qk;
    this.clipOv = Math.max(ov, gOv);

    // --- Gewichte normiert setzen (Summe 1 -> keine Bindpose-Beimischung) ---
    const rest = (1 - wS) * (1 - ov);
    const w = this.w;
    w.stumble = wS * (1 - ov); w.fidget = wF * rest;
    w.idle = wI * rest * (1 - wF); w.walk = wW * rest * (1 - wF); w.run = wR * rest * (1 - wF);
    // Schleichen: geduckter Gang-Clip (gleiche Phase wie Gehen) ersetzt Gehen/Laufen, die Stand-Hocke (Crouch) ersetzt das Stehen –
    // Gewicht folgt der Hocke (stehende Deckung hat hocke 0.15 -> aufrecht; vorher sprang jede Hocke > 0.05 voll in den Schleich-Clip)
    if (this.sneakA) {
      const S = this.loco.sneak;
      this.hockW = damp(this.hockW, st.grounded && !st.sliding ? smooth(0.12, 0.7, st.hocke || 0) : 0, 9, dt);
      const hw = this.hockW, gang = w.walk + w.run, stand = w.idle;
      this.sneakA.time = ((this.phase + (S ? S.offset : 0)) % 1) * this.sneakA.getClip().duration;
      if (this.crouchA) {
        this.crouchT = ((this.crouchT || 0) + dt) % this.crouchA.getClip().duration; this.crouchA.time = this.crouchT;
        this.crouchA.setEffectiveWeight(stand * hw);
        this.sneakA.setEffectiveWeight(gang * hw);
      } else this.sneakA.setEffectiveWeight((stand + gang) * hw);
      w.idle *= 1 - hw; w.walk *= 1 - hw; w.run *= 1 - hw;
    }
    this.idle.setEffectiveWeight(w.idle);
    if (this.walk) this.walk.setEffectiveWeight(w.walk);
    if (this.run) this.run.setEffectiveWeight(w.run);
    if (this.stumbleA) this.stumbleA.setEffectiveWeight(w.stumble);
    for (const f of this.fidgets) f.setEffectiveWeight(f === this.fidget ? w.fidget : 0);
    if (this.jumpA) this.jumpA.setEffectiveWeight(wJ);
    if (this.slideA) this.slideA.setEffectiveWeight(wSl);
    if (this.vaultA) this.vaultA.setEffectiveWeight(wV);
    if (this.backflipA) {
      const fa = (this.bf && this.bf.a) || this.backflipA;
      this.backflipA.setEffectiveWeight(fa === this.backflipA ? wB : 0);
      for (const n in this.trickA) this.trickA[n].setEffectiveWeight(fa === this.trickA[n] ? wB : 0);
    }
    for (const sd of [1, -1]) {
      const an = sd === seite;
      if (this.railA[sd]) this.railA[sd].setEffectiveWeight(an ? wG * (1 - GL.hop) : 0);
      if (this.hopA[sd]) this.hopA[sd].setEffectiveWeight(an ? wG * GL.hop : 0);
    }
    this.grappleGewichte(gOv);
    this.mixer.update(dt);                       // timeScale 0: wertet nur unsere gesetzten Zeiten aus
    if (FIGURE.lockereArme) this.lockereArme(dt, st);

    // --- prozedurale Ebene: Gleichgewicht (Oberkörper kippt, Arme gehen raus), Kurvenlage ---
    const L = this.lean, k = (1 - wS) * (1 - (this.clipOv || 0));
    const bx = st.bal.x, by = st.bal.y, bm = Math.max(Math.abs(bx), Math.abs(by));
    L.x = damp(L.x, bx * 0.34 * k, 14, dt);
    L.y = damp(L.y, (by * 0.26 + (st.careful ? 0.07 : 0)) * k, 14, dt);
    const armTarget = (smooth(0.18, 0.85, bm) * 0.85 + (st.careful ? 0.04 : 0) + (st.stabilize ? 0.12 : 0) + (st.schmal || 0) * 0.42) * k;   // auf dem Steg: Arme zur Balance raus
    L.arms = damp(L.arms, Math.min(0.95, armTarget), 8, dt);
    L.bank = damp(L.bank, clamp(-v * st.yawRate * 0.035, -0.22, 0.22) * k * (st.grounded ? 1 : 0), 6, dt);
    L.pitch = damp(L.pitch, st.grounded ? clamp(st.grade * 0.18 + st.longAccel * 0.012, -0.12, 0.16) * k : 0, 5, dt);
    // Düsen-Schub: Körper legt sich kurz in die Stoßrichtung (Glocke über ~0,38 s)
    const sb = st.schub, sk = sb ? Math.sin(Math.PI * clamp(sb.t / 0.38, 0, 1)) : 0;
    L.sbP = damp(L.sbP || 0, sb ? sb.lz * 0.34 * sk : 0, 22, dt); L.sbB = damp(L.sbB || 0, sb ? -sb.lx * 0.40 * sk : 0, 22, dt);
    // Wandlauf: Körper rollt von der Wand weg (Füße zur Wand, ~30°) und rückt an sie heran; seite +1 = Wand links
    L.wl = damp(L.wl || 0, st.wandlauf || 0, st.wandlauf ? 12 : 8, dt);
    this.tilt.rotation.set(L.pitch + L.sbP, 0, L.bank + L.sbB + L.wl * 0.52);
    this.tilt.position.x = L.wl * 0.30;
    this.applyLean();
    this.applyBewegung(dt, st);
    // Düsen-Schub am Boden: kurz in die Knie (tiefer Schwerpunkt), statt steif wie ein Brett zu kippen
    if (sk > 1e-3 && st.grounded) { const tief = 0.17 * sk; this.tilt.position.y -= tief; this.root.updateMatrixWorld(true); this.beugen(tief); }
    if (this.sitz > 0.001 && !this.railA[1]) this.applySitz(this.sitz, this.sitzWack || 0, this.sitzSeite || 1, this.sitzGriff || 0);   // alte Pose nur ohne Clips
    this.stampfPose(dt, st);
    this.applyGrapple(dt, st);
    this.updateSplatSkin();
  }

  // ================= Grappler =================
  // st.grapple (player.grapple, Schnittstelle in pipeline/grappler/BEWEGUNG.md) -> Zielgewichte der Clips und deren Zeiten.
  // Rückgabe: Anteil der ganzkörperigen Grappler-Clips (0..1).
  grappleZustand(dt, st) {
    const G = this.G, A = this.gr, g = this.grapple || st.grapple || null;          // this.grapple: Testzugang (Konsole) hat Vorrang
    this._g = g || null;
    const zs = g ? g.state : null;
    const ziel = { aim: 0, fire: 0, hang: 0, reel: 0, rel: 0, flip: 0, ledge: 0, land: 0, roll: 0 };
    const spd = g && g.vel ? g.vel.length() : (st.speed || 0);
    if (!st.grounded) G.vyAir = g && g.vel ? g.vel.y : (st.vy || 0);
    // Lösen -> Flug (Sternpose / Salto bei hohem Tempo) bis zur Landung; die Mechanik darf danach schon null liefern
    if (zs === 'release') {
      if (G.last !== 'release') { G.relT = 0; G.flip = !!A.flip && spd > 13 && (g.vel ? g.vel.y > -2 : true); }
      G.flug = true;
    } else if (zs) G.flug = false;
    if (G.flug && (st.grounded || zs === 'land')) {                     // Aufsetzen nach dem Flug
      G.flug = false; G.landT = 0; G.landK = 1;
      G.landRoll = !!A.roll && (G.vyAir < -11 || (G.vyAir < -8 && spd > 7));
      if (!G.landRoll && G.vyAir > -5.5) G.landT = -1;                    // weich: normale Fortbewegung fängt ab
    }
    if (G.rollZwang) { G.rollZwang = false; if (A.roll) { G.flug = false; G.landT = 0; G.landRoll = true; G.landK = 1; } }
    if (G.landZwang) { G.landZwang = false; if (A.land) { G.flug = false; G.landT = 0; G.landRoll = false; G.landK = 1; G.vyAir = -14; } }
    if (zs === 'land' && g.t !== undefined && G.landT >= 0) G.landT = g.t;
    G.last = zs;
    if (G.flug) {
      G.relT += dt;
      if (G.flip && G.relT >= A.flip.getClip().duration) G.flip = false;
      ziel[G.flip ? 'flip' : 'rel'] = 1;
    }
    if (G.landT >= 0) {
      const d = (G.landRoll ? A.roll : A.land).getClip().duration;
      if (G.landT < dt * 1.5) G.federtAus = false;
      G.landT += zs === 'land' ? 0 : dt;
      const p = G.landT / d;
      ziel[G.landRoll ? 'roll' : 'land'] = (1 - smooth(0.6, 1.0, p)) * (G.landK ?? 1);   // Aufrichten weich in die Fortbewegung; landK: Tiefe der Hocke
      if (p >= 0.62 && !G.federtAus) { G.federtAus = true; G.bounceT = 0; }
      this.clipT(G.landRoll ? A.roll : A.land, p);
      if (p >= 1) G.landT = -1;
    }
    // Rolle ankündigen: ~0,14 s vor dem Boden beginnt die Figur sich einzurollen (auf Knopfdruck oder bei schnellem Seil-Flug),
    // statt erst im Aufprall-Bild in die Rollhaltung zu schnappen
    if (A.roll && !st.grounded && (st.bodenT ?? 9) < 0.14 && G.landT < 0 && (st.rollVor || (G.flug && (G.vyAir < -11 || (G.vyAir < -8 && spd > 7))))) { ziel.roll = Math.max(ziel.roll, 0.7); this.clipT(A.roll, 0); }
    if (zs === 'aim') ziel.aim = 1;
    if (zs === 'fire') { ziel.fire = 1; ziel.aim = 1; this.clipT(A.fire, (g.t || 0) / 0.33); }
    // Haken sitzt, Füße noch am Boden: normal stehen/gehen, nur der Arm hält das Seil (Oberkörper-Clip + Arm zum Anker).
    // Vorher lief hier schon die Hängepose -> Figur sackte ein und „ging“ mit angezogenen Knien.
    G.amBoden = zs === 'swing' && !!st.grounded;
    if (zs === 'swing') { if (G.amBoden) ziel.aim = 1; else ziel.hang = 1; }
    if (zs === 'reel') ziel.reel = 1;
    if (zs === 'ledge' && g.ledge) {
      // Mechanik (grappler.js stepLedge): A Seilzug die Wand hoch (Zugpose am Seil + Wand-Tritte, applyGrapple), B Vault-Bogen über
      // Kante/Attika (0,55 s) -> Ledge-Clip Stütz -> Knie/Hocke drüber (0,50..0,80), danach Landung (GrappleLand) auf dem Dach.
      const B_ = g.ledge.phase === 'B', sB = B_ ? g.ledge.s : 0;
      // Hände greifen schon gegen Ende des Seilzugs (Phase A) zur Kante -> kein Umspringen der Pose beim Start des Vaults
      const vor = B_ ? 1 : smooth(0.55, 1.0, g.ledge.s);
      ziel.ledge = vor; ziel.reel = 1 - vor; G.reelP = damp(G.reelP || 0, 1, 7, dt);   // Zugpose weich zu Ende führen (vorher Sprung auf 1)
      G.ledgeP = B_ ? 0.50 + 0.30 * sB : 0.50;
      // Hochziehen ohne Seil: Clip bis zum Aufrichten durchspielen (0,8..1,0 während die Füße nach vorn aufs Dach gehen),
      // die Figur steht beim Aufsetzen schon fast -> nur noch leichtes Nachfedern statt Landehocke
      G.ledgeFrei = !!g.ledge.frei;
      if (B_ && G.ledgeFrei) G.ledgeP = sB < 0.6 ? 0.50 + 0.30 * (sB / 0.6) : 0.80 + 0.20 * smooth(0.6, 1.0, sB);
      G.ledgeVault = sB; G.ledgeAktiv = true;
    } else if (G.ledgeAktiv) {                                            // Ende des Vaults: Landung in die Hocke mit Gewicht
      G.ledgeAktiv = false; G.ledgeP = 0; G.landT = 0.12 * A.land.getClip().duration; G.landRoll = false; G.vyAir = -6; G.landK = G.ledgeFrei ? 0.22 : 0.55;   // nach dem Vault nur halbe Hocke (Füße setzen langsam auf)
    }
    // Pendelphase gedämpft (kein Springen der Pose), Einholen: Zugpose, nahe am Anker Beine voraus
    if (g && (zs === 'swing' || zs === 'reel')) {
      G.s = damp(G.s, clamp(g.swing || 0, -1, 1), 9, dt);
      this.clipT(A.hang, (G.s + 1) / 2);
      const anc = g.anchor || g.hook, gr = g.grip;
      const nah = anc && gr ? 1 - smooth(1.2, 4.5, anc.distanceTo(gr)) : 0;
      G.reelP = damp(G.reelP || 0, zs === 'reel' ? 0.55 * smooth(0, 0.35, g.t || 0) + 0.45 * nah : 0, 6, dt);
      this.clipT(A.reel, G.reelP);
    }
    if (zs === 'ledge' && g.ledge) { this.clipT(A.ledge, G.ledgeP); this.clipT(A.reel, G.reelP); this.clipT(A.hang, 0.5); }
    if (A.aim) { G.aimT = ((G.aimT || 0) + dt) % A.aim.getClip().duration; A.aim.time = G.aimT; }
    if (G.flug) {
      if (G.flip) this.clipT(A.flip, G.relT / A.flip.getClip().duration);
      else {
        const t0 = 0.36, p = G.relT < t0 ? 0.3 * G.relT / t0 : 0.3 + 0.7 * (0.5 - 0.5 * Math.cos((G.relT - t0) * 1.3));
        this.clipT(A.rel, p);
      }
    }
    // Gewichte dämpfen (rein schnell, raus etwas langsamer); Ledge/Flip/Landung schneller (feste Kontakte)
    let sum = 0;
    for (const n in G.w) {
      if (!A[n]) { G.w[n] = 0; continue; }
      const schnell = n === 'ledge' || n === 'flip' || n === 'land' || n === 'roll' || n === 'fire';
      const raus = n === 'land' || n === 'roll' ? 6 : (schnell ? 14 : 7);
      G.w[n] = damp(G.w[n], ziel[n], ziel[n] > G.w[n] ? (n === 'roll' ? 15 : schnell ? 22 : 12) : raus, dt);
      if (n !== 'aim' && n !== 'fire') sum += G.w[n];
    }
    if (sum > 1) for (const n in G.w) if (n !== 'aim' && n !== 'fire') G.w[n] /= sum;
    G.aktiv = Math.max(sum, G.w.aim);
    return Math.min(1, sum);
  }

  clipT(a, p) { if (a) a.time = clamp(p, 0, 1) * (a.getClip().duration - 1e-3); }

  // Gewichte setzen: übrige Clips mit (1 - gOv) skalieren; Aim/Fire (nur Oberkörper) über die normierte Mischung von three.js:
  // Anteil f einer Spur mit Gewicht A gegen Summe 1 ist A/(1+A) -> A = f/(1-f).
  grappleGewichte(gOv) {
    const G = this.G, A = this.gr;
    if (gOv > 1e-4) for (const a of this.mixer._actions) if (!this.grActs.has(a)) a.setEffectiveWeight(a.getEffectiveWeight() * (1 - gOv));
    for (const n of ['hang', 'reel', 'rel', 'flip', 'ledge', 'land', 'roll']) if (A[n]) A[n].setEffectiveWeight(G.w[n]);
    const fF = Math.min(0.97, G.w.fire), fA = Math.min(0.97, G.w.aim * (1 - fF)) ;
    if (A.fire) A.fire.setEffectiveWeight(fF / (1 - fF));
    if (A.aim) A.aim.setEffectiveWeight(fA / (1 - fA) * (1 - gOv * 0.9));
  }

  // Faust (Griffpunkt) in Welt: 85 % vom Handgelenk zum Mittelfinger-Grundgelenk (wie grappler_posen.faust_pos)
  faustWelt(out) {
    const b = this.bones, h = b.handR.getWorldPosition(_gv[8]);
    const m = (b.f_middle01R || b.handR).getWorldPosition(_gv[9]);
    if (!b.f_middle01R) m.sub(h).multiplyScalar(2).add(h);
    return out.copy(h).lerp(m, 0.85);
  }

  // Knochen so drehen, dass seine Welt-Richtung "von" zu "nach" wird (kürzeste Drehung, kein Drall dazu)
  dreheZu(bone, von, nach, w = 1) {
    _gq[0].setFromUnitVectors(von, nach);
    if (w < 1) _gq[0].slerp(_gq[1].identity(), 1 - w);
    bone.parent.getWorldQuaternion(this._pq);
    this._tq.copy(this._pq).invert().multiply(_gq[0]).multiply(this._pq);
    bone.quaternion.premultiply(this._tq);
  }

  // Zwei-Knochen-IK (analytisch): Handgelenk auf T, Ellbogen bleibt in der Ebene des Clip-Ellbogens (außen/hinten), nie überstreckt
  ik2(ua, fa, ha, T) {
    this.root.updateMatrixWorld(true);
    const A = ua.getWorldPosition(_gv[0]), B = fa.getWorldPosition(_gv[1]), C = ha.getWorldPosition(_gv[2]);
    const la = A.distanceTo(B), lb = B.distanceTo(C);
    const u = _gv[3].subVectors(T, A); const d = clamp(u.length(), Math.abs(la - lb) + 1e-3, (la + lb) * 0.998); u.normalize();
    const pol = _gv[4].subVectors(B, A); pol.addScaledVector(u, -pol.dot(u));
    if (pol.lengthSq() < 1e-8) pol.set(0, -1, 0).addScaledVector(u, -u.y);
    pol.normalize();
    const a = (la * la - lb * lb + d * d) / (2 * d), h = Math.sqrt(Math.max(0, la * la - a * a));
    const Bn = _gv[5].copy(A).addScaledVector(u, a).addScaledVector(pol, h);
    const Cn = _gv[6].copy(A).addScaledVector(u, d);
    this.dreheZu(ua, _gv[7].subVectors(B, A).normalize(), Bn.clone().sub(A).normalize());
    this.root.updateMatrixWorld(true);
    const B2 = fa.getWorldPosition(_gv[1]), C2 = ha.getWorldPosition(_gv[2]);
    this.dreheZu(fa, _gv[7].subVectors(C2, B2).normalize(), Cn.sub(Bn).normalize());
    this.root.updateMatrixWorld(true);
  }

  // ---------- Lockerheit: Sekundärbewegung als Laufzeit-Schicht über den Clips ----------
  // Je Glied eine Drehfeder (Drehvektor in Welt): Ziel = Trägheit gegen die gemessene Beschleunigung des Beckens (Glied bleibt zurück:
  // d x -a) + sehr langsames Rauschen (0,3-0,9 Hz, links/rechts verschieden). Rumpf steif, Unterarme/Unterschenkel weich, zeta ~ 0,3-0,45.
  federInit() {
    const E = (n, c, k, g, r, f, ph, z = 0.35, max = 0.45) => ({ n, c, k, g, r, f, ph, z, max, th: new THREE.Vector3(), om: new THREE.Vector3() });
    return { init: false, t: 0, pp: new THREE.Vector3(), v: new THREE.Vector3(), a: new THREE.Vector3(), tp: new THREE.Vector3(), tv: new THREE.Vector3(),
      ta: new THREE.Vector3(), td: new THREE.Vector3(), tb: new THREE.Vector3(), tc: new THREE.Vector3(), ax: new THREE.Vector3(), z: new THREE.Vector3(),
      liste: [   // Reihenfolge Eltern -> Kinder; linke/rechte Seite bewusst verschieden (Asymmetrie)
        E('spine', 'spine001', 140, 0.0035, 0.006, 0.31, 0.0, 0.45, 0.12), E('spine001', 'spine002', 110, 0.005, 0.008, 0.37, 1.1, 0.40, 0.15),
        E('spine002', 'spine003', 100, 0.005, 0.008, 0.43, 2.3, 0.40, 0.15), E('spine003', 'spine004', 95, 0.005, 0.006, 0.29, 0.7, 0.40, 0.15),
        E('spine004', 'spine005', 80, 0.007, 0.010, 0.53, 1.9, 0.35, 0.2), E('shoulderL', 'upper_armL', 120, 0.004, 0.006, 0.41, 0.4, 0.4, 0.12),
        E('shoulderR', 'upper_armR', 135, 0.003, 0.005, 0.47, 2.9, 0.4, 0.1), E('upper_armL', 'forearmL', 45, 0.016, 0.03, 0.61, 1.3, 0.32, 0.5),
        E('forearmL', 'handL', 32, 0.022, 0.035, 0.83, 2.2, 0.30, 0.6), E('thighL', 'shinL', 50, 0.013, 0.022, 0.37, 0.2, 0.33, 0.45),
        E('thighR', 'shinR', 58, 0.011, 0.020, 0.44, 1.7, 0.36, 0.45), E('shinL', 'footL', 34, 0.019, 0.03, 0.71, 2.6, 0.30, 0.55),
        E('shinR', 'footR', 40, 0.017, 0.028, 0.89, 0.9, 0.32, 0.55)] };
  }
  federn(dt) {
    const G = this.G, b = this.bones, w = G.w;
    const ws = Math.min(1, w.hang + w.reel + w.rel + w.flip + w.ledge + w.land + w.roll + 0.3 * Math.max(w.aim, w.fire));
    const F = G.feder || (G.feder = this.federInit());
    this.root.updateMatrixWorld(true);
    const p = b.spine.getWorldPosition(F.tp);
    if (!F.init || dt <= 0 || ws < 1e-3) {
      F.pp.copy(p); F.v.set(0, 0, 0); F.a.set(0, 0, 0); F.init = true;
      if (ws < 1e-3) for (const e of F.liste) { e.th.set(0, 0, 0); e.om.set(0, 0, 0); }
      return;
    }
    const h = Math.max(dt, 1e-3), v = F.tv.subVectors(p, F.pp).divideScalar(h); F.pp.copy(p);
    const a = F.ta.subVectors(v, F.v).divideScalar(h).clampLength(0, 40); F.v.copy(v);
    F.a.lerp(a, 1 - Math.exp(-14 * dt)); F.t += dt;
    const rausch = Math.min(1, w.hang + w.reel + w.rel + w.flip);           // Rauschen nur in Hänge-/Flugposen (gegen "eingefroren")
    const n = Math.max(1, Math.ceil(dt / 0.008)), hh = dt / n;              // Unterschritte: Federn stabil auch bei 0,1-s-Schritten
    for (const e of F.liste) {
      const bo = b[e.n], ch = b[e.c]; if (!bo || !ch) continue;
      const d = F.td.subVectors(ch.getWorldPosition(F.tc), bo.getWorldPosition(F.tb)).normalize();
      const z = F.z.crossVectors(d, F.a).multiplyScalar(-e.g);
      const T = F.t * 6.2832 * e.f;
      z.x += rausch * e.r * Math.sin(T + e.ph); z.y += rausch * e.r * 0.6 * Math.sin(T * 0.77 + e.ph * 1.7); z.z += rausch * e.r * Math.sin(T * 1.31 + e.ph * 0.6);
      const c = 2 * e.z * Math.sqrt(e.k);
      for (let i = 0; i < n; i++) {
        e.om.x += (e.k * (z.x - e.th.x) - c * e.om.x) * hh; e.om.y += (e.k * (z.y - e.th.y) - c * e.om.y) * hh; e.om.z += (e.k * (z.z - e.th.z) - c * e.om.z) * hh;
        e.th.addScaledVector(e.om, hh);
      }
      e.th.clampLength(0, e.max);
      const ang = e.th.length() * ws;
      if (ang > 1e-4) { this.rotWorld(bo, F.ax.copy(e.th).normalize(), ang); this.root.updateMatrixWorld(true); }
    }
  }
  // Kopf schaut aktiv (verzögert, max. ~45°): am Seil zum Anker, im Flug in Flugrichtung/zum Landeplatz, bei der Landung zum Boden vorn
  blick(dt, g) {
    const G = this.G, b = this.bones, w = G.w;
    if (!b.spine006 || !b.spine005 || !b.spine003) return;
    const [fwd, , up] = this.achsen();
    const F = G.feder;
    let ziel = null, ww = 0;
    if (g && (g.state === 'swing' || g.state === 'reel') && (g.anchor || g.hook) && g.grip) { ziel = _gv[6].subVectors(g.anchor || g.hook, g.grip).normalize().lerp(fwd, 0.45); ww = 0.8; }
    else if (G.flug && F && F.v.lengthSq() > 1) { ziel = _gv[6].copy(F.v).normalize(); ziel.y -= 0.45; ww = 0.7; }
    else if (w.land + w.roll > 0.05) { ziel = _gv[6].copy(fwd).addScaledVector(up, -0.8); ww = 0.6 * Math.min(1, w.land + w.roll); }
    const L = G.blickDir || (G.blickDir = new THREE.Vector3().copy(fwd));
    if (!ziel || ziel.lengthSq() < 1e-6) { L.lerp(fwd, 1 - Math.exp(-4 * dt)).normalize(); G.blickW = damp(G.blickW || 0, 0, 4, dt); }
    else { L.lerp(ziel.normalize(), 1 - Math.exp(-4.5 * dt)).normalize(); G.blickW = damp(G.blickW || 0, ww, 5, dt); }
    if ((G.blickW || 0) < 1e-3) return;
    // Gesicht = Vorwärtsrichtung des Rumpfs, mit der aktuellen Kopfdrehung relativ zur Brust mitgedreht
    const face = () => {
      this.root.updateMatrixWorld(true);
      const q = _gq[2].copy(b.spine006.getWorldQuaternion(_gq[0])).multiply(b.spine003.getWorldQuaternion(_gq[1]).invert());
      return _gv[7].copy(fwd).applyQuaternion(q).normalize();
    };
    let f0 = face(); const zielB = _gv[8].copy(L); const ang = f0.angleTo(zielB), lim = 0.8;
    if (ang > lim) zielB.copy(f0).lerp(L, lim / ang).normalize();
    this.dreheZu(b.spine005, f0.clone(), zielB.clone(), 0.4 * G.blickW);
    f0 = face();
    this.dreheZu(b.spine006, f0.clone(), zielB.clone(), 0.55 * G.blickW);
    this.root.updateMatrixWorld(true);
  }
  // Nachfedern nach der Landung (~0,3 s): Becken federt gedämpft nach, Knie geben nach (Füße bleiben am Boden)
  nachfedern(dt, st) {
    const G = this.G;
    if (G.bounceT === undefined || G.bounceT > 0.45) return;
    G.bounceT += dt;
    if (!st.grounded) return;
    const t = G.bounceT, tief = 0.075 * Math.exp(-7 * t) * Math.max(0, Math.cos(9 * t - 0.4));
    if (tief > 2e-3) { this.tilt.position.y -= tief; this.root.updateMatrixWorld(true); this.beugen(tief); }
  }

  // Hochziehen: Wand-Tritte im Seilzug (Füße setzen abwechselnd AUF die Wand), Hände stützen beim Vault auf der Kante, und keine
  // Durchdringung: Füße/Zehen/Hände unterhalb der Kante bleiben >= 4 cm vor der Wandebene, über der Attika >= 4 cm darüber.
  wandKontakt(dt, g) {
    const b = this.bones, L = g.ledge, P = L.point, n = L.normal.clone().setY(0).normalize();   // n: aus der Wand heraus (eigene Vektoren: ik2 nutzt _gv)
    const top = (L.top !== undefined ? L.top : P.y), ABST = 0.045;
    const dW = (v) => (v.x - P.x) * n.x + (v.z - P.z) * n.z;                 // Abstand zur Wandebene (+ = davor)
    const lat = n.clone().set(-n.z, 0, n.x);                                  // entlang der Wand
    this.root.updateMatrixWorld(true);
    const hip = b.spine.getWorldPosition(_gv[2]).clone();
    const M = this.G.messung || (this.G.messung = { minWand: 9, minAttika: 9 });
    // --- A: Wand-Tritte ---
    if (L.phase === 'A') {
      const wr = 1 - smooth(0.55, 1.1, dW(hip));
      if (wr > 1e-3) {
        const klettern = this.root.position.y - (L.p0y || this.root.position.y);
        for (const [s, ph] of [['L', 0], ['R', Math.PI]]) {
          const sg = s === 'L' ? 1 : -1, foot = b['foot' + s], C = foot.getWorldPosition(_gv[3]).clone();
          const phi = klettern / 0.85 * Math.PI + ph, lift = Math.max(0, Math.sin(phi));
          const T = hip.clone().addScaledVector(lat, sg * 0.12);
          T.y = hip.y - 0.74 + 0.26 * lift;                                     // Schwungfuß höher, Standfuß unten auf der Wand (Bein fast gestreckt)
          const t0 = T.clone(); t0.addScaledVector(n, -dW(t0) + ABST + 0.10 + 0.12 * lift);   // Knöchel ~10 cm vor der Wand (Zehen berühren)
          this.ik2(b['thigh' + s], b['shin' + s], foot, C.lerp(t0, wr));
        }
      }
    }
    // --- B: Vault – Hände stützen auf der Kante, solange der Körper noch davor/darüber ist ---
    if (L.phase === 'B') {
      const wH = 1 - smooth(0.45, 0.75, L.s);
      if (wH > 1e-3) for (const [s, sg] of [['R', -1], ['L', 1]]) {
        const hand = b['hand' + s], C = hand.getWorldPosition(_gv[3]).clone();
        const T = _gv[4].copy(P).addScaledVector(lat, sg * 0.22).addScaledVector(n, -0.10); T.y = top + 0.06;
        if (b['upper_arm' + s].getWorldPosition(_gv[5]).distanceTo(T) < 0.66) this.ik2(b['upper_arm' + s], b['forearm' + s], hand, C.lerp(T, wH));
      }
    }
    // --- keine Durchdringung (Füße, Zehen, Hände) ---
    this.root.updateMatrixWorld(true);
    const vorn = dW(b.spine.getWorldPosition(_gv[6])) > 0.05;
    const korr = (ketten) => {
      for (const [o, u, e, spitze] of ketten) {
        if (!o || !u || !e) continue;
        const C = e.getWorldPosition(_gv[3]).clone(), S = spitze ? spitze.getWorldPosition(_gv[4]).clone() : C.clone();
        let push = 0, up = 0;
        for (const Q of [C, S]) {
          const d = dW(Q);
          if (d >= ABST || d <= -0.3) continue;                                          // weit vor der Wand bzw. schon über dem Dach
          if (Q.y < top - 0.02 && vorn) push = Math.max(push, ABST - d);                 // Körper vor der Wand: Glied vor die Wandebene
          else if (Q.y < top + ABST) up = Math.max(up, top + ABST - Q.y);                // sonst über die Attika-Oberkante heben
        }
        // Knie/Ellbogen: zeigt das Gelenk in die Wand, Glied strecken (Ziel tiefer + etwas weg von der Wand)
        const J = u.getWorldPosition(_gv[5]), dj = dW(J);
        if (vorn && J.y < top - 0.02 && dj < ABST && dj > -0.3) { const k_ = ABST - dj; C.y -= 1.6 * k_; C.addScaledVector(n, 0.6 * k_); push = Math.max(push, 1e-3); }
        if (push > 1e-3 || up > 1e-3) { C.addScaledVector(n, push); C.y += up; this.ik2(o, u, e, C); }
      }
    };
    korr([[b.thighL, b.shinL, b.footL, b.toeL], [b.thighR, b.shinR, b.footR, b.toeR], [b.upper_armL, b.forearmL, b.handL, b.f_middle03L], [b.upper_armR, b.forearmR, b.handR, b.f_middle03R]]);
    // Messung (für den Bericht): kleinster Abstand Fuß/Zeh/Knie/Hand zur Wandebene unterhalb der Kante bzw. über der Attika
    this.root.updateMatrixWorld(true);
    for (const nm of ['footL', 'footR', 'toeL', 'toeR', 'shinL', 'shinR', 'handL', 'handR']) {
      const bo = b[nm]; if (!bo) continue; const Q = bo.getWorldPosition(_gv[3]), d = dW(Q);
      if (d <= -0.3 || d >= 0.5) continue;
      if (Q.y < top - 0.02 && vorn) { if (d < M.minWand) M.wo = nm; M.minWand = Math.min(M.minWand, d); } else if (d < ABST) M.minAttika = Math.min(M.minAttika, Q.y - top);
    }
  }

  // Am Seil vor einer Wand (ohne Dachkante): Füße stützen sich an der Fassade ab. Mechanik liefert g.wand (Trefferpunkte je Bein,
  // Normale, Abstand). Füße stehen fest auf der Wand und setzen erst um, wenn der Körper zu weit gewandert ist (links früher als
  // rechts -> Schritte statt Hüpfer, z. B. beim Einholen die Wand hoch). Zehen zeigen zur Wand, Fersen nach außen.
  wandStuetze(dt, g, amSeil) {
    const G = this.G, b = this.bones, W = g && g.wand;
    const S = G.stz || (G.stz = { w: 0, L: new THREE.Vector3(), R: new THREE.Vector3(), zL: new THREE.Vector3(), zR: new THREE.Vector3(),
      gehtL: false, gehtR: false, hat: false, n: new THREE.Vector3(1, 0, 0), P: new THREE.Vector3() });
    let ziel = 0;
    if (amSeil && W && g.state !== 'ledge' && b.thighL && b.shinL && b.footL) {
      S.n.copy(W.n).setY(0).normalize(); S.P.copy(W.L).add(W.R).multiplyScalar(0.5);
      ziel = (1 - smooth(0.6, 0.95, W.dist)) * (1 - smooth(3.5, 6.5, g.speed || 0));
    }
    S.w = damp(S.w, ziel, ziel > S.w ? 9 : 7, dt);
    if (S.w < 1e-3) { S.hat = false; S.w = 0; return; }
    const n = S.n, [, left] = this.achsen();
    const lat = _gv[8].copy(left).addScaledVector(n, -left.dot(n)); lat.y = 0;
    if (lat.lengthSq() < 0.04) lat.set(-n.z, 0, n.x); lat.normalize();
    this.root.updateMatrixWorld(true);
    const hip = b.spine.getWorldPosition(_gv[9]).clone();
    for (const [s, sg, tief, weit] of [['L', 1, 0.34, 0.22], ['R', -1, 0.48, 0.34]]) {
      const Z = S['z' + s].copy(hip).addScaledVector(lat, sg * 0.16); Z.y = hip.y - tief;
      Z.addScaledVector(n, -((Z.x - S.P.x) * n.x + (Z.z - S.P.z) * n.z) + 0.15);          // Knöchel 15 cm vor der Wand (Zehen berühren)
      const F = S[s];
      if (!S.hat) F.copy(Z);
      else {
        if (F.distanceTo(Z) > weit) S['geht' + s] = true;
        if (S['geht' + s]) { F.lerp(Z, 1 - Math.exp(-15 * dt)); if (F.distanceTo(Z) < 0.04) S['geht' + s] = false; }
        F.addScaledVector(n, -((F.x - S.P.x) * n.x + (F.z - S.P.z) * n.z) + 0.15);          // auf der Wand halten
      }
      const foot = b['foot' + s], C = foot.getWorldPosition(_gv[3]).clone();
      const T = _gv[4].copy(F); if (S['geht' + s]) T.addScaledVector(n, 0.05);            // im Schritt leicht von der Wand abheben
      this.ik2(b['thigh' + s], b['shin' + s], foot, C.lerp(T, S.w));
      const toe = b['toe' + s];
      if (toe) {                                                                           // Zehen zur Wand, Ferse außen
        const cur = toe.getWorldPosition(_gv[4]).sub(foot.getWorldPosition(_gv[3]));
        if (cur.lengthSq() > 1e-6) this.dreheZu(foot, cur.normalize(), _gv[5].copy(n).multiplyScalar(-0.8).setY(-0.6).normalize(), S.w);
      }
      this.root.updateMatrixWorld(true);
    }
    S.hat = true;
  }

  // Wurzel kippen (Hochachse = bodyUp, Faust auf grip), Pendel-Trägheit der Beine, Seilhand-IK, Zielen, gripWorld
  applyGrapple(dt, st) {
    const G = this.G, g = this._g, b = this.bones, w = G.w;
    const wSeil = (w.hang || 0) + (w.reel || 0), wK = w.ledge || 0;
    if (!g && G.aktiv < 0.005) { this.gripWorld = null; G.tq.identity(); G.tp.set(0, 0, 0); if (G.stz) { G.stz.w = 0; G.stz.hat = false; } return; }
    this.root.updateMatrixWorld(true);
    const rootQ = this.root.getWorldQuaternion(_gq[2]);
    // --- Ziel-Lage des Kipp-Knotens (lokal zur Wurzel) ---
    const zq = _gq[0].identity(), zp = _gv[0].set(0, this.tilt.position.y, 0);
    const amSeil = !!g && (g.state === 'swing' || g.state === 'reel' || g.state === 'ledge') && !G.amBoden;
    if (g && g.grip && g.bodyUp && wSeil > 1e-3) {
      const rootInv = _gq[1].copy(rootQ).invert();
      const upW = _gv[1].copy(g.bodyUp);
      if (G.stz && G.stz.w > 1e-3) upW.addScaledVector(G.stz.n, -0.13 * G.stz.w);   // an der Wand abgestützt: Hüfte drückt von der Wand weg, Schulter bleibt am Seil
      const upL = upW.normalize().applyQuaternion(rootInv);
      // Blickrichtung am Seil: beim Einholen zum Anker, beim Pendeln entlang der Schwungebene (ohne Umdrehen beim Rückschwung).
      // Vorher blieb der Blick auf player.yaw -> Figur hing seitlich/verdreht am Seil, wenn der Anker nicht vorn lag.
      const anc = g.anchor || g.hook, F = G.face || (G.face = new THREE.Vector3()), hv = G.hv || (G.hv = new THREE.Vector3());
      if (!G.amSeil) { F.set(anc.x - g.grip.x, 0, anc.z - g.grip.z); if (F.lengthSq() < 0.04) F.set(0, 0, 1).applyQuaternion(rootQ).setY(0); F.normalize(); G.amSeil = true; }
      hv.set(g.vel ? g.vel.x : 0, 0, g.vel ? g.vel.z : 0);
      if (g.state === 'reel') { hv.set(anc.x - g.grip.x, 0, anc.z - g.grip.z); if (hv.lengthSq() > 0.09) F.lerp(hv.normalize(), 1 - Math.exp(-5 * dt)).normalize(); }
      else if (hv.length() > 2.5 && hv.normalize().dot(F) > -0.2) F.lerp(hv, 1 - Math.exp(-2.5 * dt)).normalize();
      const fL = (G.fL || (G.fL = new THREE.Vector3())).copy(F).applyQuaternion(rootInv);
      fL.addScaledVector(upL, -fL.dot(upL));
      const qs = _gq[1];
      if (fL.lengthSq() > 1e-4) { fL.normalize(); const lf = (G.lf || (G.lf = new THREE.Vector3())).crossVectors(upL, fL); qs.setFromRotationMatrix(this._m.makeBasis(lf, upL, fL)); }
      else qs.setFromUnitVectors(UP, upL);
      zq.slerp(qs, Math.min(1, wSeil));
      // Lage am Griffpunkt ausrichten nur, solange die Hand wirklich am Seil ist. Nach dem Lösen liegt grip an der Schulter:
      // die noch ausblendende Hängepose daran auszurichten ließ den Körper im Löse-Bild ~40 cm absacken.
      if (amSeil) {
        const gl = this.root.worldToLocal(_gv[2].copy(g.grip));
        const pS = _gv[3].set(0, GRIP_H, 0).applyQuaternion(qs); pS.subVectors(gl, pS);
        zp.lerp(pS, Math.min(1, wSeil));
      }
      // Trägheit: Winkelbeschleunigung der Körperachse um die Querachse -> Beine schleppen nach / schwingen nach (Feder)
      const om0 = Math.atan2(_gv[5].crossVectors(G.prevUp, g.bodyUp).dot(_gv[6].set(1, 0, 0).applyQuaternion(rootQ)), G.prevUp.dot(g.bodyUp)) / Math.max(dt, 1e-3);
      const om = damp(G.om, om0, 10, dt), al = clamp((om - G.om) / Math.max(dt, 1e-3), -12, 12); G.om = om; G.prevUp.copy(g.bodyUp);
      G.lagV += (-50 * G.lag - 7 * G.lagV + al * 9) * dt; G.lag = clamp(G.lag + G.lagV * dt, -0.3, 0.3);   // Feder: leicht unterdämpft
    } else {
      G.lag = damp(G.lag, 0, 6, dt); G.lagV = 0; if (g && g.bodyUp) G.prevUp.copy(g.bodyUp); G.om = 0; G.amSeil = false;
      if (G.flug && G.face && g && g.vel && Math.hypot(g.vel.x, g.vel.z) > 2.5) {   // dreht weich in Flugrichtung (Wand-Absprung: weg von der Wand)
        const a0 = Math.atan2(G.face.x, G.face.z), d0 = Math.atan2(g.vel.x, g.vel.z) - a0, dd = Math.atan2(Math.sin(d0), Math.cos(d0));
        const a1 = a0 + clamp(dd, -7 * dt, 7 * dt); G.face.set(Math.sin(a1), 0, Math.cos(a1));
      }
      if (G.flug && G.face) {                                            // Flug nach dem Lösen: Blick bleibt in Schwungrichtung
        const fL = _gv[2].copy(G.face).applyQuaternion(_gq[1].copy(rootQ).invert()); fL.y = 0;
        if (fL.lengthSq() > 1e-4) zq.setFromUnitVectors(ZF, fL.normalize());
      }
    }
    // Kanten-Normale merken: der Ledge-Clip blendet nach dem Vault noch aus, wenn die Mechanik schon null liefert -> Ausgleich
    // (Blick + abgezogene Wurzelbewegung) bis zum Schluss weiterführen, sonst springt die Hüfte im Übergabebild ~35 cm hoch
    if (g && g.ledge) (G.ledgeN || (G.ledgeN = new THREE.Vector3())).copy(g.ledge.normal);
    if (G.ledgeN && wK > 1e-3) {
      // Kante (Vault): Blick in die Wand (−normal), Figur folgt dem Fußpunkt der Mechanik (Parabel), Wurzelbewegung des Clips abgezogen
      const n = _gv[1].copy(G.ledgeN); n.y = 0;
      if (n.lengthSq() > 1e-6) {
        n.normalize().negate();
        const qL = _gq[1].setFromUnitVectors(ZF, n).premultiply(_gq[2].copy(rootQ).invert());
        if (g && g.ledge && g.ledge.abseil) qL.identity();          // Abseil-Einstieg: die Wurzel dreht selbst weich zur Wand (pl.yaw), kein Umspringen
        // Wurzelbewegung NUR des Ledge-Clips (aus seiner Spur), nicht der gemischten Pose: die Mischung enthält sie mit Gewicht wK,
        // der Ausgleich unten auch -> exakt aufgehoben. Vorher (gemischte Pose × wK) blieb wK·(1−wK)·Hub übrig -> Hüfte zuckte beim Ein-/Ausblenden.
        let d;
        if (this._ledgePelv) {
          const pv = this._ledgePelv.evaluate(this.gr.ledge.time);
          d = _gv[4].set(pv[0], pv[1], pv[2]).sub(this._spineRestL);
          this._m.copy(this.model.matrixWorld).invert().multiply(b.spine.parent.matrixWorld);
          d.applyMatrix3((this._m3 || (this._m3 = new THREE.Matrix3())).setFromMatrix4(this._m));
        } else {
          this._m.copy(this.model.matrixWorld).invert().multiply(b.spine.matrixWorld);
          d = _gv[4].setFromMatrixPosition(this._m).sub(this._pelvRest);
        }
        d.x = 0;
        const pPos = d.applyQuaternion(qL).negate().add(_gv[5].set(0, zp.y, 0));
        zq.slerp(qL, wK); zp.lerp(pPos, wK);
        this.root.getWorldQuaternion(rootQ);
      }
    }
    // weich nachführen (Übergänge Stand <-> Seil, Lösen), am Seil fast direkt (Physik ist schon glatt)
    // solange der Ledge-Clip (auch nur anteilig) läuft, muss sein Höhenausgleich sofort mitgehen: mit Rate 8 hinkte er beim Ausblenden
    // hinterher und die Hüfte sackte nach dem Hochziehen ~0,75 m ab
    const kq = wK > 0.01 ? 140 : (amSeil && wSeil > 0.5 ? 40 : 8);
    G.tq.slerp(zq, 1 - Math.exp(-kq * dt)); G.tp.lerp(zp, 1 - Math.exp(-kq * dt));
    this.tilt.quaternion.copy(G.tq); this.tilt.position.copy(G.tp);
    this.root.updateMatrixWorld(true);
    // --- Beine: Pendel-Trägheit (nur am Seil) ---
    if (Math.abs(G.lag) > 1e-3 && wSeil > 1e-3) {
      const [, left] = this.achsen();
      for (const [s, f] of [['L', 1], ['R', 0.8]]) { this.rotWorld(b['thigh' + s], left, -G.lag * f * wSeil); }
      this.root.updateMatrixWorld(true);
      for (const [s, f] of [['L', 0.6], ['R', 0.7]]) this.rotWorld(b['shin' + s], left, Math.max(0, G.lag) * f * wSeil);
      this.root.updateMatrixWorld(true);
    }
    this.flugPose(dt, g);
    // --- Sekundärbewegung (Feder-Dämpfer aus der echten Beschleunigung), Blick, Nachfedern; Kontakte (IK) kommen danach hart darüber ---
    if (this.locker !== false) { this.federn(dt); this.blick(dt, g); this.nachfedern(dt, st); }
    // --- Zielen: Schulter->Faust auf aimDir, Rumpf dreht anteilig mit ---
    const wA = Math.max(w.aim, w.fire) * (1 - Math.min(1, wSeil + wK));
    if (g && g.aimDir && wA > 1e-3 && b.upper_armR) {
      const [fwd, , up] = this.achsen();
      const dir = _gv[1].copy(g.aimDir).normalize();
      if (G.amBoden && g.anchor) dir.subVectors(g.anchor, b.upper_armR.getWorldPosition(_gv[3])).normalize();   // Arm entlang des Seils zum Anker
      const yaw = clamp(Math.atan2(_gv[2].crossVectors(fwd, dir).dot(up), fwd.dot(dir)), -0.7, 0.7);
      for (const n of ['spine002', 'spine003']) this.rotWorld(b[n], up, yaw * 0.22 * wA);
      this.root.updateMatrixWorld(true);
      const S = b.upper_armR.getWorldPosition(_gv[3]), F = this.faustWelt(_gv[4]);
      // Anker hinter dem Rücken (weggehen am Seil): Arm nicht nach hinten verdrehen, sondern locker lassen
      this.dreheZu(b.upper_armR, F.sub(S).normalize(), dir, wA * (G.amBoden ? smooth(-0.7, 0.1, fwd.dot(dir)) : 1));
      this.root.updateMatrixWorld(true);
    }
    // --- Seilhand-IK: Faust genau auf grip (Clip setzt sie schon fast dorthin; Rest + Übergänge per IK) ---
    if (g && g.grip && (wSeil > 1e-3 || wK > 1e-3) && b.upper_armR && b.forearmR && b.handR) {
      const wIK = amSeil ? Math.min(1, wSeil + (g.state === 'ledge' ? 0 : wK)) : 0;   // nur am Seil (sonst zöge die IK die Hand zur Schulter)
      for (let it = 0; it < 3 && wIK > 1e-3; it++) {
        const C = b.handR.getWorldPosition(_gv[7]).clone(), F = this.faustWelt(_gv[8]).clone();
        const T = C.clone().add(_gv[9].subVectors(g.grip, F)).lerp(C, 1 - wIK);
        this.ik2(b.upper_armR, b.forearmR, b.handR, T);
      }
    }
    this.root.updateMatrixWorld(true);
    this.wandStuetze(dt, g, amSeil);
    if (g && g.state === 'ledge' && g.ledge) this.wandKontakt(dt, g);
    this.gripWorld = this.faustWelt(this.gripWorld || new THREE.Vector3());
  }

  // Flug nach dem Lösen: der Release-Clip ist fast eine Standpose (beide Hände oben) und wirkte in der Luft starr. Darüber eine
  // Schicht aus der echten Bewegung: steigend -> Körper legt sich in den Flug, Beine im Laufschritt; fallend -> Arme breit zur
  // Balance, Füße kommen nach vorn (Landung vorbereiten). Vorzeichen: +Winkel um "left" kippt oben nach vorn / Bein nach hinten.
  flugPose(dt, g) {
    const G = this.G, b = this.bones, wF = G.w.rel || 0;
    if (wF < 1e-3) { G.fk = 0; G.fh = 0; return; }
    const hs = g && g.vel ? Math.hypot(g.vel.x, g.vel.z) : (G.fhs || 0); G.fhs = hs;
    const k = G.fk = damp(G.fk || 0, clamp(G.vyAir / 7, -1, 1), 5, dt);          // +1 steigt, −1 fällt
    const hN = G.fh = damp(G.fh || 0, clamp(hs / 11, 0, 1), 5, dt);
    const dn = smooth(0.05, 0.9, -k), t = G.relT || 0, wob = Math.sin(t * 5.2), wob2 = Math.sin(t * 5.2 + 1.9);
    const [fwd, left] = this.achsen();
    // Rumpf: in Flugrichtung gelegt, vor der Landung leicht zurück (Füße voraus)
    this.rotWorld(b.spine, left, (0.20 * hN * (1 - dn) - 0.13 * dn) * wF);
    this.root.updateMatrixWorld(true);
    // Arme: aus "oben" nach außen (Balance), im Fallen weiter runter und etwas nach vorn, leichtes gegenläufiges Rudern
    const aus = 0.55 + 0.50 * dn;
    for (const [sd, sg, wb] of [['R', 1, wob], ['L', -1, wob2]]) {
      const ua = b['upper_arm' + sd]; if (!ua) continue;
      this.rotWorld(ua, fwd, sg * (aus + 0.13 * wb) * wF);
      this.rotWorld(ua, left, (0.10 + 0.25 * dn + 0.10 * wb) * wF);
      if (b['forearm' + sd]) this.rotWorld(b['forearm' + sd], left, -0.25 * (1 - dn) * wF);
    }
    // Beine: Laufschritt in der Luft (ein Knie vor, ein Bein nach hinten), im Fallen beide Füße nach vorn-unten, Knie weich
    const schritt = 0.42 * (1 - dn) * (0.6 + 0.4 * hN);
    for (const [sd, sg] of [['L', 1], ['R', -1]]) {
      this.rotWorld(b['thigh' + sd], left, (-sg * schritt - 0.42 * dn + 0.06 * wob * sg) * wF);
      this.rotWorld(b['shin' + sd], left, ((sg > 0 ? 0.55 : 0.25) * (1 - dn) + 0.38 * dn) * wF);
    }
    this.root.updateMatrixWorld(true);
  }

  // Drehung um eine Welt-Achse auf einen Knochen anwenden: q_local' = P^-1 · R · P · q_local
  rotWorld(bone, axis, angle) {
    if (!bone || Math.abs(angle) < 1e-5) return;
    bone.parent.getWorldQuaternion(this._pq);
    this._q.setFromAxisAngle(axis, angle);
    this._tq.copy(this._pq).invert().multiply(this._q).multiply(this._pq);
    bone.quaternion.premultiply(this._tq);
  }

  // Achsen des (gekippten) Körpers in Weltkoordinaten
  achsen() {
    this.root.updateMatrixWorld(true);
    this.tilt.getWorldQuaternion(this._qq);
    return [this._fwd.set(0, 0, 1).applyQuaternion(this._qq), this._left.set(1, 0, 0).applyQuaternion(this._qq), this._ax.set(0, 1, 0).applyQuaternion(this._qq)];
  }
  // Beine beugen, damit die Hüfte um "tief" (m) sinkt und die Füße am Boden bleiben (Oberschenkel vor, Knie zurück, Füße flach)
  beugen(tief, links = 1, rechts = 1) {
    if (tief < 1e-3) return;
    const b = this.bones, [, left] = this.achsen(), Lb = 0.44;
    const a = Math.acos(clamp(1 - tief / (2 * Lb), -1, 1));
    for (const [s, k] of [['L', links], ['R', rechts]]) {
      this.rotWorld(b['thigh' + s], left, -a * k); this.root.updateMatrixWorld(true);
      this.rotWorld(b['shin' + s], left, 2 * a * k); this.root.updateMatrixWorld(true);
      this.rotWorld(b['foot' + s], left, -a * k);
    }
  }

  // Bewegungs-Posen über der Lauf-Animation: Schleichen (geduckt), Boden-Rutschen, Sprung (Einfedern, Luft, Landung), Deckung/Herausschauen
  applyBewegung(dt, st) {
    const b = this.bones, B = this.bew || (this.bew = { hocke: 0, slide: 0, prep: 0, luft: 0, land: 0, peek: 0 });
    B.hocke = damp(B.hocke, st.hocke || 0, 10, dt);
    B.slide = damp(B.slide, st.sliding ? 1 : 0, st.sliding ? 14 : 6, dt);
    B.prep = damp(B.prep, st.prep || 0, 30, dt);
    B.luft = damp(B.luft, st.grounded ? 0 : 1, st.grounded ? 18 : 10, dt);
    B.land = st.landDip || 0;
    if (this.jumpA) { B.prep = 0; B.land = 0; B.luft = 0; }      // Sprung kommt aus dem Clip (Ausholen, Flug, Landung)
    if (this.slideA) B.slide = 0;                                  // Rutschen kommt aus dem Clip (Becken schon abgesenkt)
    if (this.sneakA) B.hocke = 0;                                  // Schleichen kommt aus dem Clip
    B.peek = damp(B.peek, st.peek || 0, 8, dt);
    const sl = B.slide * (1 - B.luft), h = B.hocke * (1 - sl) * (1 - B.luft);
    let tief = 0.33 * h + 0.17 * B.prep + 0.30 * B.land;
    this.tilt.position.y = -(tief + 0.58 * sl);
    if (!(tief > 1e-3 || sl > 1e-3 || B.luft > 1e-3 || B.peek > 1e-3)) return;
    const [fwd, left, up] = this.achsen();
    // --- geduckt / einfedern / abfedern ---
    if (tief > 1e-3) {
      this.beugen(tief);
      for (const n of ['spine001', 'spine002']) this.rotWorld(b[n], left, (0.16 * h + 0.10 * B.prep + 0.12 * B.land));
      this.rotWorld(b.spine004, left, -0.12 * h);                                    // Blick bleibt vorn
      this.rotWorld(b.upper_armL, left, 0.35 * h + 0.3 * B.land - 0.55 * B.prep); this.rotWorld(b.upper_armR, left, 0.35 * h + 0.3 * B.land - 0.55 * B.prep);
      this.rotWorld(b.forearmL, left, 0.5 * h); this.rotWorld(b.forearmR, left, 0.5 * h);
    }
    // --- Rutschen über den Boden: vorderes Bein lang, hinteres untergeschlagen, Oberkörper zurück, Hand stützt ---
    if (sl > 1e-3) {
      this.rotWorld(b.thighL, left, -1.25 * sl); this.root.updateMatrixWorld(true); this.rotWorld(b.shinL, left, 0.2 * sl);
      this.rotWorld(b.thighR, left, -0.25 * sl); this.root.updateMatrixWorld(true); this.rotWorld(b.shinR, left, 1.95 * sl);
      this.rotWorld(b.thighR, fwd, -0.25 * sl);
      for (const n of ['spine001', 'spine002', 'spine003']) this.rotWorld(b[n], left, -0.2 * sl);
      this.rotWorld(b.spine004, left, 0.35 * sl);
      this.rotWorld(b.upper_armL, left, 0.9 * sl); this.rotWorld(b.upper_armL, fwd, 0.35 * sl);
      this.rotWorld(b.upper_armR, fwd, -0.55 * sl); this.rotWorld(b.upper_armR, left, -0.45 * sl);
    }
    // --- in der Luft: aufwärts Knie anziehen + Arme hoch, abwärts Beine strecken + Arme raus ---
    if (B.luft > 1e-3) {
      const vy = st.vy || 0, auf = clamp(vy / 3.5, 0, 1), ab = clamp(-vy / 5, 0, 1), k = B.luft;
      const tuck = (0.35 + 0.65 * auf) * (1 - 0.6 * ab) * k;
      this.rotWorld(b.thighL, left, -0.95 * tuck); this.rotWorld(b.thighR, left, -0.55 * tuck);
      this.root.updateMatrixWorld(true);
      this.rotWorld(b.shinL, left, 1.35 * tuck); this.rotWorld(b.shinR, left, 1.0 * tuck);
      this.rotWorld(b.upper_armL, left, (0.9 * auf + 0.2) * k); this.rotWorld(b.upper_armR, left, (0.6 * auf + 0.1) * k);
      this.rotWorld(b.upper_armL, fwd, 0.55 * ab * k); this.rotWorld(b.upper_armR, fwd, -0.55 * ab * k);
      this.rotWorld(b.spine002, left, 0.12 * auf * k - 0.08 * ab * k);
      // Rumpf in der Luft aufrichten (Laufbild + Neigung würden ihn sonst 35-50° nach vorn kippen): Ziel ~10°
      this.root.updateMatrixWorld(true);
      const hp = b.spine.getWorldPosition(this._p), nk = b.spine004.getWorldPosition(this._s), d = nk.sub(hp);
      const neig = Math.atan2(d.dot(fwd), d.dot(up));
      this.rotWorld(b.spine001, left, -(neig - 0.17) * k);
    }
    // --- Deckung: an der Kante herauslehnen, Kopf dreht mit ---
    if (B.peek > 1e-3) {
      for (const n of ['spine002', 'spine003']) this.rotWorld(b[n], left, 0.22 * B.peek);
      this.rotWorld(b.spine003, fwd, 0.15 * B.peek * (st.peekSeite || 1));
      this.rotWorld(b.upper_armL, left, 0.45 * B.peek); this.rotWorld(b.upper_armR, left, 0.45 * B.peek);
    }
    this.root.updateMatrixWorld(true);
  }

  // Sitzen auf dem Handlauf wie im Referenzvideo ("Sliding down the railing"): seitlich mit einer Hüfte auf dem Rohr, Oberkörper
  // schräg zur Treppe gedreht und zurückgelehnt, Beine lang nach vorn-unten, die hintere Hand stützt hinten am Rohr, die vordere hält
  // die Balance. s = 0..1 (Aufsitzen), w = Wackeln, seite = +1/-1 (Treppe links/rechts vom Rohr), griff = 0..1 (Hand greift beim Anlauf)
  applySitz(s, w, seite = 1, griff = 0) {
    const b = this.bones, [fwd, left, up] = this.achsen();
    if (griff > 1e-3) {                                                       // Anlauf: Hand greift nach dem Rohr
      const arm = seite > 0 ? 'R' : 'L';
      this.rotWorld(b['upper_arm' + arm], left, 0.7 * griff); this.rotWorld(b['upper_arm' + arm], fwd, -seite * 0.4 * griff);
      this.beugen(0.12 * griff);
    }
    if (s < 1e-3) { this.root.updateMatrixWorld(true); return; }
    this.rotWorld(b.thighL, left, -1.25 * s); this.rotWorld(b.thighR, left, -1.25 * s);
    this.root.updateMatrixWorld(true);
    this.rotWorld(b.shinL, left, 0.75 * s); this.rotWorld(b.shinR, left, 0.85 * s);    // Beine lang nach vorn-unten (nicht senkrecht)
    this.rotWorld(b.thighL, fwd, -0.1 * s); this.rotWorld(b.thighR, fwd, 0.1 * s);
    this.rotWorld(b.spine001, up, seite * 0.35 * s);                                 // Oberkörper zur Treppe gedreht
    for (const n of ['spine001', 'spine002']) this.rotWorld(b[n], left, (-0.2 + w) * s); // zurückgelehnt
    this.rotWorld(b.spine003, fwd, w * 1.5 * s);
    const hinten = seite > 0 ? 'L' : 'R', vorn = seite > 0 ? 'R' : 'L', sg = hinten === 'L' ? 1 : -1;
    this.rotWorld(b['upper_arm' + hinten], left, -0.55 * s); this.rotWorld(b['upper_arm' + hinten], fwd, sg * 0.35 * s);   // stützt hinten am Rohr
    this.rotWorld(b['upper_arm' + vorn], left, 0.45 * s); this.rotWorld(b['upper_arm' + vorn], fwd, -sg * 0.6 * s);        // Balance vorn/außen
    this.root.updateMatrixWorld(true);
  }

  // ---------- Lockere Arme beim Gehen/Rennen (FIGURE.lockereArme, z. B. Mech) ----------
  // Ersetzt die Arm-Spuren der Geh-/Lauf-Clips: Armschwung folgt gegengleich den echten Beinen (Oberschenkelwinkel), läuft aber
  // über gedämpfte Federn -> Arme hängen locker, schwingen leicht nach (Phasenverzug), Unterarm und Hand pendeln noch etwas später.
  // Gehen: fast gestreckt, kleiner Schwung. Rennen/Sprinten: Ellbogen ~85° gebeugt, großer Schwung, Unterarme leicht nach innen.
  lockereArme(dt, st) {
    const b = this.bones, w = this.w;
    const wA = clamp((w.walk + w.run) * (1 - (this.clipOv || 0)), 0, 1);
    const A = this.arme || (this.arme = { L: { s: 0, sv: 0, e: 0.2, ev: 0, h: 0, hv: 0 }, R: { s: 0, sv: 0, e: 0.2, ev: 0, h: 0, hv: 0 } });
    if (!b.upper_armL || !b.thighL) return;
    const [fwd, left, up] = this.achsen();
    // Gangsignal aus den Beinen: + = linkes Bein vorn
    const winkel = (th, sh) => { const d = _gv[0].subVectors(sh.getWorldPosition(_gv[1]), th.getWorldPosition(_gv[2])).normalize(); return Math.atan2(d.dot(fwd), -d.dot(up)); };
    const g = (winkel(b.thighL, b.shinL) - winkel(b.thighR, b.shinR)) / 2;
    const u = w.walk + w.run > 1e-3 ? w.run / (w.walk + w.run) : 0;                // 0 = Gehen, 1 = Rennen
    const tempo = clamp(st.speed / 1.4, 0, 1);
    const gain = lerp(0.8, 1.05, u), bias = lerp(0.04, 0.16, u) * tempo;          // Rennen: Arme insgesamt etwas vor dem Körper
    const ellbogen = lerp(0.2, 1.45, u), ellbogenVor = lerp(0.45, 0.25, u);        // Grundbeugung + Zusatzbeugung im Vorschwung
    const abd = lerp(0.2, 0.24, u);                                                // Abstand vom Körper (Hüftpanzer!)
    // Federn an die Schrittfrequenz koppeln (Eigenfrequenz ~1,8x Schrittfrequenz): gleicher lockerer Nachschwung bei Gehen und Sprint,
    // sonst kommen die Arme bei hoher Kadenz nicht mehr mit und der Schwung bricht ein
    const dp = dt > 0 ? ((this.phase - (A.phase ?? this.phase) + 1) % 1) / dt : 0; A.phase = this.phase;
    A.f = damp(A.f ?? 0.9, clamp(dp, 0.6, 3.5), 3, dt);
    const kA = Math.pow(6.2832 * A.f / 0.55, 2);
    const n = Math.max(1, Math.ceil(dt / 0.008)), hh = dt / n;
    const feder = (o, x, v, ziel, k, z) => { const c = 2 * z * Math.sqrt(k); for (let i = 0; i < n; i++) { o[v] += (k * (ziel - o[x]) - c * o[v]) * hh; o[x] += o[v] * hh; } };
    for (const [S, sg] of [['L', 1], ['R', -1]]) {
      const a = A[S], ua = b['upper_arm' + S], fa = b['forearm' + S], ha = b['hand' + S], fi = b['f_middle01' + S];
      // Arm gegengleich zum Bein derselben Seite: linker Arm vor, wenn das rechte Bein vorn ist
      const sZiel = clamp(-sg * gain * g + bias, -0.8, 1.0);
      feder(a, 's', 'sv', sZiel, kA, 0.4);                                          // Oberarm: weich, schwingt nach
      feder(a, 'e', 'ev', ellbogen + ellbogenVor * Math.max(0, a.s), kA * 0.75, 0.38);   // Ellbogen: noch etwas später
      feder(a, 'h', 'hv', -0.05 * a.sv * 0.9 / A.f, kA * 0.6, 0.35);                // Handgelenk: pendelt gegen die Schwungrichtung
      if (wA < 1e-3) continue;
      const out = _gv[3].copy(left).multiplyScalar(sg);                            // nach außen
      // Oberarm: hängt leicht abgespreizt, Schwung um die Seitenachse
      const d1 = _gv[4].copy(up).multiplyScalar(-Math.cos(abd)).addScaledVector(out, Math.sin(abd));
      const dU = _gv[5].copy(d1).multiplyScalar(Math.cos(a.s)).addScaledVector(fwd, Math.sin(a.s)).normalize();
      this.dreheZu(ua, _gv[6].subVectors(fa.getWorldPosition(_gv[7]), ua.getWorldPosition(_gv[8])).normalize(), dU, wA);
      this.root.updateMatrixWorld(true);
      // Unterarm: Ellbogen beugt nach vorn, beim Rennen leicht zur Körpermitte
      const nV = _gv[4].copy(fwd).addScaledVector(dU, -fwd.dot(dU)).addScaledVector(out, -0.25 * u).normalize();
      const dF = _gv[5].copy(dU).multiplyScalar(Math.cos(a.e)).addScaledVector(nV, Math.sin(a.e)).normalize();
      this.dreheZu(fa, _gv[6].subVectors(ha.getWorldPosition(_gv[7]), fa.getWorldPosition(_gv[8])).normalize(), dF, wA);
      this.root.updateMatrixWorld(true);
      // Hand: locker, leicht nach innen geknickt + Nachpendeln
      if (fi) {
        const nH = _gv[4].copy(out).multiplyScalar(-1).addScaledVector(dF, out.dot(dF)).normalize();
        const kn = 0.18 + a.h;
        const dH = _gv[5].copy(dF).multiplyScalar(Math.cos(kn)).addScaledVector(nH, Math.sin(kn)).normalize();
        this.dreheZu(ha, _gv[6].subVectors(fi.getWorldPosition(_gv[7]), ha.getWorldPosition(_gv[8])).normalize(), dH, wA);
        this.root.updateMatrixWorld(true);
      }
    }
  }

  applyLean() {
    const b = this.bones, L = this.lean;
    this.root.updateMatrixWorld(true);
    this.tilt.getWorldQuaternion(this._qq);
    const fwd = this._fwd.set(0, 0, 1).applyQuaternion(this._qq);    // Blickrichtung
    const left = this._left.set(1, 0, 0).applyQuaternion(this._qq);  // +X lokal = links
    for (const name of ['spine001', 'spine002', 'spine003']) {
      this.rotWorld(b[name], fwd, L.x / 3);                          // + um Vorwärtsachse = nach rechts kippen
      this.rotWorld(b[name], left, L.y / 3);                         // + um Links-Achse = nach vorn
    }
    this.rotWorld(b.spine004, fwd, -L.x * 0.55);                     // Kopf hält gegen
    if (!FIGURE.handsInPockets) {                                   // Hände in den Taschen: Arme nicht zum Balancieren rausnehmen
      this.rotWorld(b.upper_armL, fwd, L.arms + Math.max(0, -L.x) * 0.5);
      this.rotWorld(b.upper_armR, fwd, -(L.arms + Math.max(0, L.x) * 0.5));
      this.rotWorld(b.forearmL, fwd, L.arms * 0.25);
      this.rotWorld(b.forearmR, fwd, -L.arms * 0.25);
    }
    this.root.updateMatrixWorld(true);
  }

  // Knochen-Deltas für die Splats: D_k = M^-1 · Bone_k · BoneInverse_k · BindMatrix (wie three.js-Skinning)
  updateSplatSkin() {
    if (!this.skin) return;                    // Mesh-Figur: three.js skinnt selbst
    const sk = this.skinned.skeleton;
    this._inv.copy(this.skinned.matrixWorld).invert();
    for (let i = 0; i < sk.bones.length; i++) {
      this._m.multiplyMatrices(sk.bones[i].matrixWorld, sk.boneInverses[i]).premultiply(this._inv).multiply(this.skinned.bindMatrix);
      this._m.decompose(this._p, this._q, this._s);
      this.skin.setBoneQuatPos(i, this._q, this._p);
    }
    this.skin.updateBones();
  }

  setTransform(x, y, z, yaw) { this.root.position.set(x, y, z); this.root.rotation.set(0, yaw, 0); }
}
