// Scan-Brille (Taste N, nur in den Modi ?atmo und ?atmo&bakepunkte, 2026-11-26):
// legt den digitalen Punktwolken-Look (pointcloud.js + post.js: Glühen, Rauschen, F-Scan mit Gedächtnis) als Overlay über
// das realistische Bild. Die Overlay-Punkte haben ihre eigene Sichtweite (PC.near/end + Scan bis 150 m) und werden NICHT
// vom Atmo-Nebel gedämpft -> bei Nacht oder Nebel sieht man durch den Scan weiter.
// Die Spielfigur trägt dabei eine VR-Brille (assets/brille/vr_brille.glb am Kopf-Bone spine.006, Auf-/Absetz-Animation);
// in der Ego-Perspektive (Kiosk) deutet ein Brillenrahmen im Bild das Headset an.
//
// Einhängen in main.js (klein gehalten):  new ScanBrille({...}) nach world.load, .toggle() auf Taste N,
// .update(dt, player) in tick(), .scan(origin) beim F-Scan, .draw(camera, time, fpS) nach atmo.end().
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { PointCloud, PC } from './pointcloud.js';
import { PostFX } from './post.js';

export const BRILLE = {
  fadeIn: 0.55, fadeOut: 0.45,   // s: Overlay ein-/ausblenden
  aufsetzen: 0.5,                // s: Brille aufsetzen (Overlay startet erst, wenn sie sitzt)
  gain: 1.3,                     // Helligkeit der Overlay-Punkte (höher: Scan-Ring und Lampen überstrahlen)
  dim: 0.3, dimFog: 0.3,         // so stark wird das Realbild unter dem Overlay abgedunkelt (Visier); bei dichtem Nebel + dimFog
  dimPts: 0.5,                   // zusätzlich unter/um helle Punkte (dunkler Hof -> lesbar auch bei Tag und hellem Nebel)
  passes: 2,                     // Verdichtungsdurchgänge (Standardmodus: PC.dup = 4) – spart GPU, das Realbild läuft ja mit
  sizeK: 0.75, maxPx: 2.6, expo: 2.1,   // Punkte etwas größer/heller als im reinen Punktmodus: müssen sich gegen ein volles Bild durchsetzen
};

// Overlay-Komposition: statt das Bild zu ersetzen wird es mit (1 - a) abgedunkelt und das Punktbild addiert
const OVERLAY_TAIL = /* glsl */`
  vec3 o = max(c, 0.0) * uGain;
  o *= 1.0 / (1.0 + 0.6 * luma(o));                   // weiche Schulter: dichte Nahflächen/frischer Scan brennen nicht weiß aus
  o = mix(o, luma(o) * vec3(0.62, 1.0, 1.22), uTint);    // digitaler Cyan-Stich (stärker im Nebel: hebt sich vom Grau ab)
  float L = luma(o);
  float halo = luma(g1 * 0.55 + g2 * 0.75) * uGain;      // Glühen = weicher Bereich um die Punkte
  float a = uDim + uDimPts * smoothstep(0.02, 0.22, L) + 0.22 * smoothstep(0.02, 0.2, halo);
  o += vec3(0.004, 0.012, 0.018);                       // leichter Visier-Schimmer (blaugrün)
  // Ego-Perspektive (AR-Headset): oben das schwarze Stirnmodul, unten Mitte der Nasensteg, Visier-Unterkante als Glaskante,
  // dazu der Rand des Display-Bereichs (Wellenleiter) als feiner violetter Schimmer – das Visier selbst reicht seitlich aus dem Bild
  if (uFrame > 0.001) {
    vec2 p = (vUv - 0.5) * vec2(uRes.x / uRes.y, 1.0);
    float brow = smoothstep(0.405, 0.445, p.y + 0.06 * p.x * p.x);
    float nose = smoothstep(0.12, 0.05, abs(p.x)) * smoothstep(-0.24, -0.40, p.y - 0.25 * abs(p.x));
    float rim = max(brow, nose) * uFrame;
    o = mix(o, vec3(0.006, 0.007, 0.008) * (0.6 + 0.4 * h2(floor(vUv * uRes * 0.5))), rim);
    a = mix(a, 1.0, rim);
    float edge = exp(-pow((p.y - 0.10 * p.x * p.x + 0.44) / 0.006, 2.0)) * (1.0 - nose);      // Visier-Unterkante
    float wg = exp(-pow((max(abs(p.x) / 0.66, abs(p.y + 0.03) / 0.33) - 1.0) / 0.012, 2.0));   // Display-Rand
    o += (vec3(0.10, 0.12, 0.14) * edge + vec3(0.05, 0.02, 0.08) * wg) * uFrame * 0.35;
    a = max(a, (0.25 * edge) * uFrame);
  }
  gl_FragColor = vec4(o * uMix, clamp(a * uMix, 0.0, 1.0));
}`;

function makeOverlayPost(renderer) {
  const post = new PostFX(renderer);
  const m = post.comp;
  m.fragmentShader = m.fragmentShader
    .replace('uniform vec2 uRes;', 'uniform vec2 uRes; uniform float uMix, uGain, uDim, uDimPts, uFrame, uTint;')
    .replace(/gl_FragColor = vec4\(max\(c, 0\.0\), 1\.0\);\s*\}\s*$/, OVERLAY_TAIL);
  Object.assign(m.uniforms, { uMix: { value: 0 }, uGain: { value: BRILLE.gain }, uDim: { value: BRILLE.dim }, uDimPts: { value: BRILLE.dimPts }, uFrame: { value: 0 }, uTint: { value: 0.25 } });
  m.transparent = true;
  m.blending = THREE.CustomBlending;
  m.blendEquation = THREE.AddEquation; m.blendSrc = THREE.OneFactor; m.blendDst = THREE.OneMinusSrcAlphaFactor;
  m.blendEquationAlpha = THREE.AddEquation; m.blendSrcAlpha = THREE.ZeroFactor; m.blendDstAlpha = THREE.OneFactor;
  m.needsUpdate = true;
  return post;
}

const ease = (t) => t * t * (3 - 2 * t);

export class ScanBrille {
  constructor({ renderer, scene, camera, world, pcMain, occMat, hud, atmo }) {
    this.atmo = atmo; this.r = renderer; this.scene = scene; this.camera = camera; this.world = world; this.hud = hud;
    this.on = false; this.k = 0; this.put = 0; this.t = 0;     // k = Overlay 0..1, put = Brille auf dem Kopf 0..1
    // eigene, digitale Punktwolke (gleiche Kacheln wie der Standard-Punktmodus) – nicht in der Szene, wird separat gezeichnet
    this.pc = new PointCloud(scene, renderer, camera);
    scene.remove(this.pc.group);
    Object.assign(this.pc.u, { uSizeK: { value: BRILLE.sizeK }, uMaxPx: { value: BRILLE.maxPx }, uExpo: { value: BRILLE.expo } });   // eigene Uniforms (Optionsmenü wirkt auf die Hauptwolke)
    // Kiosk-Innenraum: dieselbe Ausblend-Box wie die Hauptwolke (kiosk.js setzt pcMain.u.uHideMin/Max)
    if (pcMain && pcMain.u) { this.pc.u.uHideMin = pcMain.u.uHideMin; this.pc.u.uHideMax = pcMain.u.uHideMax; }
    // Verdecker wie in atmo.js ohne Fenster/Öffnungen/Kleinteile: spart ~1,9 Mio. Dreiecke (~half der Tiefenpass-Zeit)
    this.pc.setOccluders(world.colliders.filter((c) => !/windows|openings|_win|kroepcke_uhr|opernhaus/i.test(c.name)), occMat);
    this.post = makeOverlayPost(renderer);
    this.ready = this.pc.init().then(() => true).catch((e) => { console.warn('Scan-Brille: Punktwolke fehlt', e); return false; });
    this.glasses = null; this._fig = null;
  }

  toggle() {
    this.on = !this.on;
    if (this.hud) this.hud.toast(this.on ? 'SCAN-BRILLE AUF' : 'SCAN-BRILLE AB', 1.2);
    const cb = typeof document !== 'undefined' && document.getElementById('opt-brille'); if (cb) cb.checked = this.on;   // Pause-Menü
    return this.on;
  }

  scan(origin) { if (this.on && this.pc.ready) this.pc.scan(origin); }

  // dt: Simulationsschritt; Brille zuerst aufsetzen, dann Overlay einblenden (beim Absetzen umgekehrt)
  update(dt, player) {
    this.t += dt;
    if (this.on) {
      this.put = Math.min(1, this.put + dt / BRILLE.aufsetzen);
      if (this.put >= 1 || !this.glasses) this.k = Math.min(1, this.k + dt / BRILLE.fadeIn);
    } else {
      this.k = Math.max(0, this.k - dt / BRILLE.fadeOut);
      if (this.k <= 0.35) this.put = Math.max(0, this.put - dt / BRILLE.aufsetzen);
    }
    if ((this.k > 0 || this.on) && this.pc.ready) this.pc.update(dt, player.pos, this.camera, this.r);
    this._poseGlasses();
  }

  // nach atmo.end(): Overlay-Punkte in eigenes Bild (Verdecker + Figur nur als Tiefe), dann über den Canvas legen
  draw(camera, time, fpS = 0) {
    const u = this.post.comp.uniforms;
    // Einschalten: kurzes digitales Flackern, bis das Bild steht
    const boot = this.on && this.k < 1 ? 0.75 + 0.25 * Math.sign(Math.sin(time * 61.0) + 0.3) : 1;
    u.uMix.value = ease(this.k) * boot;
    u.uFrame.value = THREE.MathUtils.smoothstep(fpS, 0.3, 0.9);
    const fogK = this.atmo ? THREE.MathUtils.smoothstep(this.atmo.pc.au.uFogD.value, 0.004, 0.03) : 0;   // Atmo-Nebeldichte (Klar 0,0024 … Nebel 0,036)
    u.uDim.value = BRILLE.dim + BRILLE.dimFog * fogK; u.uTint.value = 0.25 + 0.3 * fogK;
    if (u.uMix.value <= 0.002 || !this.pc.ready) return;
    const r = this.r;
    this.post.begin();
    camera.layers.set(0);
    r.render(this.pc.occScene, camera);                // Stadt-Meshes nur als Tiefe (leicht nach hinten versetzt)
    this._figureDepth(camera);                         // Figur verdeckt Punkte dahinter
    camera.layers.set(3);
    this.pc.render(r, this.pc.group, camera, Math.min(PC.dup, BRILLE.passes));
    camera.layers.set(0);
    this.post.end(time);                               // Glühen + Rauschen, Ergebnis mit Abdunkeln auf den Canvas
  }

  _figureDepth(camera) {
    const F = this._fig; if (!F || !F.root.visible) return;
    const r = this.r, sc = this.scene, ch = sc.children, vis = this._vis || (this._vis = []);
    vis.length = 0;
    // !! wichtig: o.isLight ist bei Nicht-Lichtern undefined, und three.js zeichnet visible===undefined (nur false blendet aus)
    for (const o of ch) { vis.push(o.visible); o.visible = !!(o.visible && (o === F.root || o.isLight)); }
    const cb = r.state.buffers.color, sm = r.shadowMap.autoUpdate, nu = r.shadowMap.needsUpdate;
    r.shadowMap.autoUpdate = false; r.shadowMap.needsUpdate = false;
    cb.setMask(false); cb.setLocked(true);
    r.render(sc, camera);
    cb.setLocked(false); cb.setMask(true);
    r.shadowMap.autoUpdate = sm; r.shadowMap.needsUpdate = nu;
    for (let i = 0; i < ch.length; i++) ch[i].visible = vis[i];
  }

  // ---------------- AR-Headset an der Figur (eigenes Modell, HoloLens-artig: Kopfring + Stirnmodul + getöntes Visier) ----------------
  async attach(carlos, url = 'assets/brille/ar_brille.glb') {
    this._fig = carlos;
    let gltf;
    try { const l = new GLTFLoader(); l.setMeshoptDecoder(MeshoptDecoder); gltf = await l.loadAsync(url); }
    catch (e) { console.warn('Scan-Brille: Modell fehlt', e); return; }
    const head = carlos.bones && (carlos.bones.spine006 || carlos.bones.head);
    const sk = carlos.skinned && carlos.skinned.skeleton;
    if (!head || !sk) { console.warn('Scan-Brille: Kopf-Bone fehlt'); return; }
    const key = (carlos.skinned.name || '').replace(/_mesh$/, '');
    const sitz = SITZ[key] || SITZ._;
    const fit = fitHead(carlos.skinned, head, sitz, SITZ_AT[key]);
    const g = gltf.scene;
    stretchBand(g, sitz[2], sitz[3], sitz[4]);        // Band über Haar/Kapuze legen (vor dem Skalieren, Brillen-Meter)
    g.traverse((o) => {
      if (!o.isMesh) return;
      o.castShadow = !o.material.transparent; o.receiveShadow = false; o.frustumCulled = false; o.layers.set(0);
      // Visier/Innenlinse: getöntes Glas. Schreibt Tiefe, damit die danach gezeichneten Gesichts-Splats (Ebene 1) es nicht
      // überdecken; das Gesicht dahinter bleibt über das zuvor gezeichnete Füll-Mesh sichtbar (durch die Tönung gedämpft)
      if (o.material.transparent) {
        o.material.depthWrite = true; o.renderOrder = 2; o.material.envMapIntensity = 1.6;
        if (/Glas/.test(o.name)) o.material.opacity = Math.max(o.material.opacity, 0.42);
      }
    });
    // Modell ist in echten Metern (Kopfring innen 0,16 m breit); nur leicht an die Kopfbreite im Augenband anpassen
    const s = THREE.MathUtils.clamp(fit.width / 0.16, 0.95, 1.03);   // alle Scan-Figuren -> 1,03 (Haar); Feinanpassung über SITZ-Dehnung
    this.glasses = new THREE.Group(); this.glasses.name = 'AR-Brille';
    this.glasses.add(g); g.scale.setScalar(s);
    this.glasses.visible = false;
    head.add(this.glasses);
    this._rest = fit.local;                           // Sitz am Kopf (Bone-lokal): Ursprung = zwischen den Augen, +Z = Blick, +Y = oben
    this._lift = fit.height;                          // Kopfhöhe (Bone-Einheiten) für die Absetz-Bahn
    this.glasses.matrixAutoUpdate = false;
    this._poseGlasses();
  }

  _poseGlasses() {
    const G = this.glasses; if (!G || !this._rest) return;
    const p = ease(this.put);
    G.visible = p > 0.01;
    if (!G.visible) return;
    // Bahn: von vorn oben über die Stirn herunter auf die Augen, dabei vom Hochgeklappten ins Gerade kippen
    const q = 1 - p, h = this._lift;
    const off = this._m1 || (this._m1 = new THREE.Matrix4()), rot = this._m2 || (this._m2 = new THREE.Matrix4());
    off.makeTranslation(0, h * 0.55 * q, h * 0.35 * q * (1 - 0.4 * q));
    rot.makeRotationX(-1.05 * q);                    // Visier zeigt beim Abnehmen schräg nach oben
    G.matrix.copy(this._rest).multiply(off).multiply(rot);
    G.matrixWorldNeedsUpdate = true;
  }
}

// Kopf-Sitz aus dem Füll-Mesh: Vertices mit überwiegendem Gewicht auf dem Kopf-Bone im Bindungsraum -> Augenpunkt, Breite;
// Ergebnis als Bone-lokale Matrix (Ursprung zwischen den Augen, Achsen: +X links->rechts quer, +Y oben, +Z Blickrichtung)
// Feinsitz je Figur [dy, dz] in Metern (Bindungsraum), im Spiel aus Seiten- und Frontansicht auf die Augen abgeglichen
// (26.11.): die Schätzung unten trifft wegen Haar/Kapuze meist die Stirn; Locken (LUCA 2) ziehen sie besonders hoch.
// Dazu Kopfring-Weite [quer, oben, hinten] wie ein per Stellrad verstellter Ring: im Live-Blender gegen die Kopf-Hülle
// gemessen (Ring liegt auf Haut/Haar/Kapuze, Haar darf ~1–1,5 cm eingedrückt werden), an der Lauf-Pose von allen Seiten geprüft.
const SITZ = {
  bv9:   [-0.040, -0.005, 1.26,  1.00, 1.08],   // LUCA 1 (volles Haar seitlich)
  bv10:  [-0.070, -0.030, 1.16,  1.00, 1.17],   // LUCA 2 (Locken)
  bv11:  [-0.035, -0.005, 1.075, 1.00, 1.00],   // MO (kurzes Haar)
  bv12:  [-0.026,  0.012, 1.20,  1.00, 1.13],   // Carlos
  andis: [-0.033,  0.010, 1.06,  1.00, 1.22],   // Andis (Ring über der Kapuze; 1,29 aus der Hülle stand im Spiel hinten ab)
  _:     [-0.035,  0.000, 1.15,  1.00, 1.10],   // neue Figuren: Mittelwert
};

// nur der Ring hinter dem Stirnmodul wird geweitet (Gelenke/Stirnmodul bleiben), Brillen-Achsen: +Z vorn, +Y oben
// quer ab den Schläfen (0–5 cm hinter dem Ursprung), nach hinten ab 4–12 cm – wie beim Blender-Abgleich
function stretchBand(g, sx = 1, sy = 1, sb = 1) {
  if (sx === 1 && sy === 1 && sb === 1) return;
  g.updateMatrixWorld(true);
  const gi = new THREE.Matrix4().copy(g.matrixWorld).invert(), A = new THREE.Matrix4(), Ai = new THREE.Matrix4(), p = new THREE.Vector3();
  g.traverse((o) => {
    if (!o.isMesh || !/Band/i.test(o.name)) return;
    o.geometry = o.geometry.clone();
    A.multiplyMatrices(gi, o.matrixWorld); Ai.copy(A).invert();
    // meshopt-quantisiert (normalisiert ±1): erst in Float32 umwandeln, sonst wird die Dehnung bei 1 abgeschnitten
    const Q = o.geometry.attributes.position, F = new Float32Array(Q.count * 3);
    for (let i = 0; i < Q.count; i++) { F[3 * i] = Q.getX(i); F[3 * i + 1] = Q.getY(i); F[3 * i + 2] = Q.getZ(i); }
    o.geometry.setAttribute('position', new THREE.BufferAttribute(F, 3));
    const P = o.geometry.attributes.position;
    for (let i = 0; i < P.count; i++) {
      p.fromBufferAttribute(P, i).applyMatrix4(A);
      const wx = THREE.MathUtils.smoothstep(-p.z, 0.0, 0.05), wb = THREE.MathUtils.smoothstep(-p.z, 0.04, 0.12);
      p.set(p.x * (1 + (sx - 1) * wx), p.y * (1 + (sy - 1) * wb), p.z * (1 + (sb - 1) * wb)).applyMatrix4(Ai);
      P.setXYZ(i, p.x, p.y, p.z);
    }
    P.needsUpdate = true; o.geometry.computeVertexNormals(); o.geometry.computeBoundingSphere();
  });
}

// Geprüfter Sitz absolut im Bindungsraum (glTF-Meter, +Y oben, +Z Blick) – Stand 26.11. ~13:45, im Spiel und im Live-Blender
// von allen Seiten kontrolliert. Hängt nicht von der Füll-Hülle ab (die wird in der Figuren-Pipeline öfter neu gebaut);
// nur wenn sich Splats/Kopfposition einer Figur ändern, hier neu einmessen. Figuren ohne Eintrag: Schätzung + SITZ-Offset.
const SITZ_AT = {
  bv9:   [ 0.00957, 1.65767, 0.17078],
  bv10:  [-0.04553, 1.64128, 0.19853],
  bv11:  [ 0.05875, 1.66339, 0.15259],
  bv12:  [-0.04146, 1.66976, 0.03069],
  andis: [ 0.01872, 1.65342, 0.12200],
};

function fitHead(skinned, head, [dy, dz] = [0, 0], at = null) {
  const sk = skinned.skeleton, bi = sk.bones.indexOf(head), geo = skinned.geometry;
  const P = geo.attributes.position, SI = geo.attributes.skinIndex, SW = geo.attributes.skinWeight;
  const v = new THREE.Vector3(), pts = [];
  for (let i = 0; i < P.count; i++) {
    let w = 0;
    for (let k = 0; k < 4; k++) if (SI.getComponent(i, k) === bi) w += SW.getComponent(i, k);
    if (w < 0.6) continue;
    v.fromBufferAttribute(P, i).applyMatrix4(skinned.bindMatrix);
    pts.push(v.clone());
  }
  // Blickrichtung im Bindungsraum: Figuren schauen in +Z (carlos.js achsen), quer = X, oben = Y
  const box = new THREE.Box3().setFromPoints(pts.length ? pts : [new THREE.Vector3(), new THREE.Vector3(0.15, 0.22, 0.2)]);
  const height = box.max.y - box.min.y;
  // Augenhöhe ~ 0,47 m-Kopf: Scheitel minus 0,52 × Kopfhöhe (Kopf-Bone reicht bis zum Kinn); Augen ~2,5 cm hinter der Nasenspitze
  const eyeY = box.max.y - 0.5 * height;
  // vordere Gesichtsfläche auf Augenhöhe (nicht die Nasenspitze): 90-%-Quantil der Z-Werte im Augenband
  const band = pts.filter((p) => Math.abs(p.y - eyeY) < height * 0.12).map((p) => p.z).sort((a, b) => a - b);
  const front = band.length ? band[Math.floor(band.length * 0.9)] : box.max.z;
  // Kopfbreite im Augenband (5–95-%-Quantil, ohne Haar-/Schulter-Ausreißer)
  const xs = pts.filter((p) => Math.abs(p.y - eyeY) < height * 0.12).map((p) => p.x).sort((a, b) => a - b);
  const bw = xs.length > 10 ? xs[Math.floor(xs.length * 0.95)] - xs[Math.floor(xs.length * 0.05)] : 0.15;
  const cx = xs.length > 10 ? (xs[Math.floor(xs.length * 0.95)] + xs[Math.floor(xs.length * 0.05)]) / 2 : (box.min.x + box.max.x) / 2;
  // Ursprung der Brille = hintere Polsterkante -> knapp hinter die Füll-Mesh-Gesichtsfläche (Polster drückt ins Splat-Gesicht);
  // 1,2 cm tiefer als die geschätzte Augenhöhe (am LUCA-1-Profil abgeglichen, Oberband liegt dann auf dem Haar)
  const bindM = at ? new THREE.Matrix4().makeTranslation(at[0], at[1], at[2])
    : new THREE.Matrix4().makeTranslation(cx, eyeY - 0.012 + dy, front - 0.01 + dz);
  const local = sk.boneInverses[bi].clone().multiply(bindM);
  return { local, width: bw, height };
}
