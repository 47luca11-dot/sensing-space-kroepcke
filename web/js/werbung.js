// Medienfassaden am Kröpcke (2026-12-15): großformatige, animierte Werbescreens eines fiktiven Konzerns (HALCYON),
// die in der schönen Ansicht eine Utopie verkaufen und in der Code-Ansicht (defekte Brille) ihren wahren Zweck zeigen.
//
// Aufbau
//   SCREENS     – wo welcher Screen hängt (Fassade aus dem LoD2-Modell, Größe, Höhe, Format, Kampagnen-Folge)
//   Kampagnen   – Bildinhalte als Canvas-2D-Zeichnungen in js/werbung_kampagnen.js (vr() + code() je Kampagne)
//   Shader      – mischt beide Canvas-Texturen; der Übergang zerlegt die Oberfläche in Kacheln (Fassade "bricht auf"),
//                 der Hero-Screen kann sich zu einem virtuellen Schaukasten mit echter Parallaxe öffnen
//   Produkt     – das echte 3D-Headset (assets/brille/ar_brille.glb) tritt beim Launch aus dem Hero-Screen heraus;
//                 in der Code-Ansicht wird es zum Drahtgitter mit Sensor-Kegeln, die auf den Spieler zielen
//   Übernahme   – alle TAKEOVER.periode s werden alle Screens synchronisiert (gemeinsamer Countdown + Launch)
//
// Einhängen in main.js: new Werbung({ scene, world, renderer }).load() nach world.load;
//   .update(dt, camera, player, code) in tick() (code = 0/1: soll die Code-Ebene sichtbar sein?)
// Test im Browser: __game.werbung.info(), .setCode(1), .takeover() (Übernahme sofort), .zeige('hero') (Kamera davor)
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { KAMPAGNEN, FORMATE, CI } from './werbung_kampagnen.js';

export const WB = {
  hell: 1.8,            // Grundhelligkeit der LEDs (linear; > 1 = leuchtet gegen das Tageslicht an, Glühen in Atmo)
  hellCode: 1.25,        // Code-Ebene etwas ruhiger
  uebergang: 1.15,       // s: Dauer des Aufbrechens/Wiederaufbaus je Screen
  welle: 0.022,          // s je Meter Abstand: der Wechsel läuft vom Spieler aus über den Platz
  kachel: 0.55,          // m: Kantenlänge der Bruchkacheln beim Übergang
  fpsNah: 30, fpsFern: 12, fpsAus: 2,   // Canvas-Neuzeichnen je Screen (sichtbar nah / fern / nicht im Bild)
  maxJeBild: 3,          // höchstens so viele Canvas-Zeichnungen pro Bild (Lastspitzen glätten)
  spill: 0.32,           // Stärke des farbigen Lichtscheins auf dem Pflaster
};

// Übernahme aller Screens: erste nach `erste` s, dann alle `periode` s, Dauer `dauer` s
export const TAKEOVER = { erste: 24, periode: 110, dauer: 14 };

// ---------------- Standorte ----------------
// Koordinaten = Spiel-Frame (m, Ursprung Kröpcke-Uhr, +X Ost, −Z Nord). Wände aus data/lod2_buildings_r560.json
// (LoD2 y → Spiel −z). flat: Wand a→b, u = Mitte entlang der Wand (0..1), off = Abstand Bildebene ↔ Wand.
// Die Seite (Normale) wird automatisch zur Uhr hin gewählt.
export const SCREENS = [
  { id: 'hero', kind: 'hero', typ: 'flat', a: [-45.32, -34.14], b: [-33.0, -29.78], u: 0.5, w: 12.4, h: 6.975, y0: 10.2, off: 0.75,
    folge: ['launch', 'immunitaet', 'launch', 'kontrolle'], dur: 16, schaukasten: true, steg: true,
    notiz: 'Südfassade Eckhaus NW (Wand per Strahltest an der Kollision gemessen – weicht ~4° vom LoD2-Umriss b634 ab), freie Sicht von der Uhr – Hero mit Schaukasten + 3D-Produkt; bildet mit Eck- und Nord-Screen die Medienecke' },
  { id: 'ost', kind: 'hero', typ: 'flat', a: [3.47, -13.56], b: [20.66, -7.52], u: 0.40, w: 11.0, h: 6.19, y0: 11.6, off: 0.7,
    folge: ['glueck', 'launch', 'ruhe', 'privat'], dur: 16,
    notiz: 'NO-Haus (LoD2 b631), kurze Platzseite, 20 m vor der Uhr – hinter einem Baum, darum höher und kleiner' },
  { id: 'ecke', kind: 'corner', typ: 'curved', c: [-25.6, -36.3], r: 3.2, t0: 2, t1: 102, y0: 9.0, h: 12.0,
    folge: ['kapsel', 'identitaet', 'kapsel', 'ruhe'], dur: 18,
    notiz: 'gerundeter Eckturm NW (LoD2 b634), zeigt genau auf die Uhr – gebogener Eck-Screen' },
  { id: 'nord', kind: 'vertical', typ: 'flat', a: [-5.33, -60.29], b: [-23.10, -36.91], u: 0.36, w: 6.0, h: 12.0, y0: 5.4, off: 0.6,
    folge: ['identitaet', 'optional', 'ruhe', 'privat'], dur: 17,
    notiz: 'Ostfassade Georgstraße-Seite (LoD2 b726), Blickachse nach Norden hinter der Uhr' },
  { id: 'west', kind: 'vertical', typ: 'flat', a: [-46.66, 21.57], b: [-43.02, 5.81], u: 0.5, w: 6.5, h: 13.0, y0: 4.6, off: 0.6,
    folge: ['immunitaet', 'privat', 'immunitaet', 'ruhe'], dur: 16,
    notiz: 'Westhaus (LoD2 b559), dem Platz zugewandte Stirnseite' },
  { id: 'band', kind: 'band', typ: 'flat', a: [7.63, 69.76], b: [-20.55, 19.33], u: 0.62, w: 34.0, h: 2.656, y0: 5.0, off: 0.55,
    folge: ['reichtum', 'glueck', 'optional'], dur: 20, dach: true,
    notiz: 'Laufband über den Läden der langen SW-Fassade (LoD2 b635)' },
  { id: 'klein', kind: 'small', typ: 'flat', a: [28.67, 0.13], b: [19.35, -3.26], u: 0.5, w: 6.0, h: 3.5, y0: 7.2, off: 0.5,
    folge: ['kontrolle', 'privat', 'ruhe'], dur: 14,
    notiz: 'Südseite NO-Haus (LoD2 b631), kleineres Format rechts neben dem Café' },
];

// ---------------- 'ruhe': leiser Markenmoment (Atempause zwischen lauten Kampagnen) ----------------
export const RUHE = {
  titel: 'HALCYON', wahr: 'IDLE · TRACKING CONTINUES',
  vr(ctx, f) {
    const { w, h, t, T } = f;
    const g = ctx.createRadialGradient(w * 0.5, h * 0.62, 0, w * 0.5, h * 0.62, Math.max(w, h) * 0.75);
    g.addColorStop(0, '#1b2350'); g.addColorStop(0.55, CI.ultramarin); g.addColorStop(1, CI.nacht);
    ctx.fillStyle = g; ctx.fillRect(0, 0, w, h);
    const k = Math.min(1, t / 1.2) * Math.min(1, Math.max(0, (f.dur - t) / 1.0));
    const s = Math.min(w, h * 2.2) * 0.085;
    ctx.globalAlpha = 0.85 * k; ctx.strokeStyle = CI.champagner; ctx.lineWidth = Math.max(1.5, s * 0.06);
    ctx.beginPath(); ctx.arc(w / 2, h / 2 - s * 0.9, s * 0.9, Math.PI * 1.08, Math.PI * 1.92); ctx.stroke();   // Halo-Bogen
    ctx.fillStyle = CI.perl; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.font = `500 ${Math.round(s)}px ${CI.serif}`;
    if ('letterSpacing' in ctx) ctx.letterSpacing = `${Math.round(s * 0.35)}px`;
    ctx.fillText(CI.name, w / 2 + s * 0.17, h / 2 + s * 0.15);
    if ('letterSpacing' in ctx) ctx.letterSpacing = '0px';
    ctx.globalAlpha = 0.5 * k * (0.6 + 0.4 * Math.sin(T * 0.7));
    ctx.font = `300 ${Math.round(s * 0.32)}px ${CI.sans}`;
    ctx.fillText('BREATHE.  WE ARE HERE.', w / 2, h / 2 + s * 1.15);
    ctx.globalAlpha = 1;
  },
  code(ctx, f) {
    const { w, h, T } = f;
    ctx.fillStyle = '#000'; ctx.fillRect(0, 0, w, h);
    const s = Math.min(w, h * 2.2) * 0.05;
    ctx.fillStyle = CI.cyan; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.font = `600 ${Math.round(s)}px ${CI.mono}`;
    ctx.fillText('IDLE SLOT', w / 2, h / 2 - s * 0.9);
    ctx.fillStyle = CI.rot; ctx.font = `600 ${Math.round(s * 0.8)}px ${CI.mono}`;
    ctx.fillText('TRACKING CONTINUES', w / 2, h / 2 + s * 0.3);
    ctx.fillStyle = CI.cyanDim; ctx.font = `400 ${Math.round(s * 0.55)}px ${CI.mono}`;
    ctx.fillText(`GAZE SAMPLES ${Math.floor(T * 61.3).toLocaleString('en')}`, w / 2, h / 2 + s * 1.3);
  },
};
const kampagne = (id) => (id === 'ruhe' ? RUHE : KAMPAGNEN[id] || RUHE);

// ---------------- Shader ----------------
const VERT = /* glsl */`
  varying vec2 vUv; varying vec3 vLocal; varying vec3 vN; varying vec3 vW;
  void main() {
    vUv = uv; vLocal = position;
    vec4 w = modelMatrix * vec4(position, 1.0); vW = w.xyz;
    vN = normalize(mat3(modelMatrix) * normal);
    gl_Position = projectionMatrix * viewMatrix * w;
  }`;
const FRAG = /* glsl */`
  uniform sampler2D tVR, tCode;
  uniform float uMix, uT, uBright, uBrightCode, uSeed, uDepth, uLoad, uDim;
  uniform vec2 uTiles, uSize, uPx;
  uniform vec3 uCam;          // Kamera im Screen-Raum (x rechts, y oben, z aus dem Screen; Ursprung Mitte) – nur flat
  varying vec2 vUv; varying vec3 vLocal; varying vec3 vN; varying vec3 vW;
  float h12(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
  vec3 lin(vec3 c) { return pow(c, vec3(2.2)); }
  // Inhalt einer Ebene an uv (Canvas ist sRGB: Texturen sind als SRGBColorSpace markiert -> hier schon linear)
  vec3 inhalt(vec2 uv, float codeMix) {
    vec3 a = texture2D(tVR, uv).rgb * uBright;
    vec3 b = texture2D(tCode, uv).rgb * uBrightCode;
    return mix(a, b, codeMix);
  }
  // Schaukasten: Strahl von der Kamera durch die Bildebene in einen Kasten der Tiefe uDepth
  vec3 schaukasten(vec2 uv, float codeMix) {
    vec3 p = vec3((uv - 0.5) * uSize, 0.0);
    vec3 rd = normalize(p - uCam);
    if (rd.z > -1e-3) return inhalt(uv, codeMix);
    vec2 half_ = uSize * 0.5;
    float tb = -uDepth / rd.z;
    float tx = (sign(rd.x) * half_.x - p.x) / (abs(rd.x) > 1e-5 ? rd.x : 1e-5);
    float ty = (sign(rd.y) * half_.y - p.y) / (abs(rd.y) > 1e-5 ? rd.y : 1e-5);
    if (abs(rd.x) < 1e-5) tx = 1e9; if (abs(rd.y) < 1e-5) ty = 1e9;
    float t = min(tb, min(tx, ty));
    vec3 q = p + rd * t;
    float dz = -q.z / max(uDepth, 1e-3);                     // 0 vorn .. 1 Rückwand
    if (t == tb) {
      vec3 c = inhalt(q.xy / uSize + 0.5, codeMix);
      return c * (0.92 - 0.12 * length(q.xy / half_) * 0.5);
    }
    // Seitenwand / Boden / Decke: dunkles poliertes Material, spiegelt die Rückwand, Lichtkante vorn
    vec3 n = t == tx ? vec3(-sign(rd.x), 0.0, 0.0) : vec3(0.0, -sign(rd.y), 0.0);
    vec3 r = reflect(rd, n);
    float tr = r.z < -1e-3 ? (-uDepth - q.z) / r.z : 1e9;
    vec3 q2 = q + r * tr;
    vec2 ruv = clamp(q2.xy / uSize + 0.5, 0.0, 1.0);
    vec3 refl = inhalt(ruv, codeMix) * (n.y > 0.5 ? 0.42 : 0.22);
    vec3 wand = mix(vec3(0.010, 0.012, 0.020), vec3(0.0, 0.012, 0.016), codeMix);
    float kante = exp(-dz * 18.0) * (1.0 - codeMix) * 0.9;            // helle Lichtkante am Kastenrand (Glas-Fase)
    float tiefe = exp(-dz * 1.6);
    // Code: Kasten wird zum Messraum mit Rasterlinien
    vec2 g = (t == tx ? vec2(q.z, q.y) : vec2(q.x, q.z)) * 1.25;
    float raster = (1.0 - smoothstep(0.0, 0.06, min(abs(fract(g.x) - 0.5), abs(fract(g.y) - 0.5)) )) * codeMix;
    return (wand + refl) * tiefe + vec3(0.95, 0.88, 0.75) * kante * uBright * 0.5 + vec3(0.2, 0.7, 0.85) * raster * 0.35;
  }
  void main() {
    vec2 uv = vUv;
    // --- Übergang: Kacheln brechen auf (VR -> Code), versetzt nach Zufall + Laufrichtung ---
    vec2 tc = uv * uTiles, id = floor(tc), tl = fract(tc);
    float rnd = h12(id + uSeed * 17.0);
    float ord = 0.55 * rnd + 0.45 * (id.x / max(uTiles.x - 1.0, 1.0));
    float m = smoothstep(ord * 0.55, ord * 0.55 + 0.45, uMix);
    float k = sin(m * 3.14159);
    vec2 tl2 = (tl - 0.5) / (1.0 - 0.22 * k) + 0.5;
    float lift = 0.0;
    vec3 col;
    float codeMix = smoothstep(0.38, 0.62, m);
    if (tl2.x < 0.0 || tl2.x > 1.0 || tl2.y < 0.0 || tl2.y > 1.0) {
      // Fuge zwischen den Kacheln: schwarz mit feinem Datenleuchten
      col = vec3(0.0, 0.02, 0.03) + vec3(0.25, 0.85, 1.0) * 0.6 * k * step(0.5, h12(id * 3.1 + floor(uT * 6.0)));
    } else {
      vec2 cuv = (id + tl2) / uTiles;
      col = uDepth > 0.001 ? schaukasten(cuv, codeMix) : inhalt(cuv, codeMix);
      // während des Aufbrechens: Oberfläche verliert ihre Farbe (Maske), Kanten zeichnen sich als Haarlinien
      float l = dot(col, vec3(0.299, 0.587, 0.114));
      col = mix(col, vec3(l) * vec3(0.55, 0.9, 1.1), k * 0.7);
      float e = min(min(tl2.x, 1.0 - tl2.x), min(tl2.y, 1.0 - tl2.y));
      col += vec3(0.35, 0.9, 1.0) * (1.0 - smoothstep(0.0, 0.05, e)) * k * 1.4;
    }
    // --- LED-Raster aus der Nähe (blendet aus, sobald ein Bildpunkt kleiner als ~1,5 px ist) ---
    vec2 px = uv * uPx;
    float fw = max(fwidth(px.x), fwidth(px.y));
    float led = smoothstep(0.5, 0.15, fw);
    vec2 f = abs(fract(px) - 0.5);
    float dot_ = smoothstep(0.5, 0.32, max(f.x, f.y));
    col *= mix(1.0, 0.35 + 0.75 * dot_, led * 0.85);
    // --- Blickwinkel: LEDs werden zur Seite hin dunkler ---
    vec3 v = normalize(cameraPosition - vW);
    col *= mix(0.55, 1.0, smoothstep(0.0, 0.7, abs(dot(v, normalize(vN)))));
    col *= uLoad * uDim;
    gl_FragColor = vec4(col, 1.0);
    #include <tonemapping_fragment>
    #include <colorspace_fragment>
  }`;

// Lichtschein auf dem Pflaster vor dem Screen (additiv, sehr billig statt echter Lichter)
const SPILL_FRAG = /* glsl */`
  uniform vec3 uColor; uniform float uK;
  varying vec2 vUv;
  void main() {
    float lat = smoothstep(0.0, 0.32, vUv.x) * smoothstep(1.0, 0.68, vUv.x);
    float d = exp(-vUv.y * 3.2);
    gl_FragColor = vec4(uColor * lat * d * uK, 1.0);
  }`;

// ---------------- Geometrie ----------------
const box = (w, h, d, x, y, z) => new THREE.BoxGeometry(w, h, d).translate(x, y, z);

function wandFrame(S) {
  // Wand a->b, Normale zur Uhr hin; liefert Mitte, Normale n, rechts r (Blick auf den Screen), yaw
  const [ax, az] = S.a, [bx, bz] = S.b;
  const dx = bx - ax, dz = bz - az, L = Math.hypot(dx, dz);
  let nx = dz / L, nz = -dx / L;
  const mx = ax + dx * S.u, mz = az + dz * S.u;
  if (nx * -mx + nz * -mz < 0) { nx = -nx; nz = -nz; }
  return { mx, mz, nx, nz, yaw: Math.atan2(nx, nz), L };
}

function bauFlat(S, mats) {
  const F = wandFrame(S);
  const g = new THREE.Group();
  g.position.set(F.mx + F.nx * S.off, S.y0 + S.h / 2, F.mz + F.nz * S.off);
  g.rotation.y = F.yaw;
  const screen = new THREE.Mesh(new THREE.PlaneGeometry(S.w, S.h), null);
  g.add(screen);
  // Rahmen: Rückkasten (Kabinett), schmale Blende, Konsolen zur Wand, ggf. Wartungssteg / Abdeckung
  const W = S.w, H = S.h, off = S.off, kd = Math.min(0.42, off - 0.08);
  const parts = [
    box(W + 0.22, H + 0.22, kd, 0, 0, -kd / 2 - 0.015),                       // Kabinett
    box(W + 0.30, 0.13, 0.16, 0, H / 2 + 0.08, 0.03), box(W + 0.30, 0.13, 0.16, 0, -H / 2 - 0.08, 0.03),   // Blende oben/unten
    box(0.13, H + 0.30, 0.16, -W / 2 - 0.08, 0, 0.03), box(0.13, H + 0.30, 0.16, W / 2 + 0.08, 0, 0.03),    // Blende links/rechts
  ];
  const kons = Math.max(2, Math.round(W / 4.5));
  const armL = off - kd, armZ = -kd - armL / 2;
  for (let i = 0; i < kons; i++) {
    const x = (i / (kons - 1) - 0.5) * (W - 1.0);
    for (const y of [H * 0.38, -H * 0.38]) {
      parts.push(box(0.14, 0.22, armL + 0.04, x, y, armZ));                    // Konsole
      parts.push(box(0.36, 0.42, 0.04, x, y, -off + 0.02));                    // Wandplatte
    }
  }
  if (S.steg) {   // Wartungssteg unter dem Hero-Screen + Geländer
    parts.push(box(W + 0.6, 0.08, 0.75, 0, -H / 2 - 0.55, -0.05));
    for (let x = -W / 2; x <= W / 2 + 1e-3; x += W / 8) parts.push(box(0.04, 0.95, 0.04, x, -H / 2 - 0.08, 0.3));
    parts.push(box(W + 0.6, 0.05, 0.05, 0, -H / 2 + 0.38, 0.3));
  }
  if (S.dach) parts.push(box(W + 0.5, 0.07, 0.55, 0, H / 2 + 0.2, 0.08));   // Abdeckung über dem Laufband
  const frame = new THREE.Mesh(mergeGeometries(parts), mats.frame);
  frame.castShadow = false; frame.receiveShadow = true;
  g.add(frame);
  // Lichtschein auf dem Boden davor
  const spill = new THREE.Mesh(new THREE.PlaneGeometry(W * 1.5, 14), mats.spill(S));
  spill.geometry.rotateZ(Math.PI);                         // uv.y = 0 an der Wand, wächst zum Platz hin
  spill.rotation.x = -Math.PI / 2; spill.position.set(0, -(S.y0 + S.h / 2) + 0.04, 7 - off);
  spill.renderOrder = 2;
  g.add(spill);
  return { g, screen, F, spill };
}

function bauCurved(S, mats) {
  const g = new THREE.Group();
  g.position.set(S.c[0], S.y0, S.c[1]);
  const t0 = THREE.MathUtils.degToRad(S.t0), t1 = THREE.MathUtils.degToRad(S.t1);
  const seg = 48, pos = [], uv = [], nrm = [], idx = [];
  for (let i = 0; i <= seg; i++) {
    const u = i / seg, th = t0 + (t1 - t0) * u, sx = Math.sin(th), cz = Math.cos(th);
    for (const v of [0, 1]) { pos.push(sx * S.r, v * S.h, cz * S.r); nrm.push(sx, 0, cz); uv.push(u, v); }
    if (i < seg) { const a = i * 2; idx.push(a, a + 2, a + 1, a + 1, a + 2, a + 3); }
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  geo.setAttribute('normal', new THREE.Float32BufferAttribute(nrm, 3));
  geo.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  geo.setIndex(idx);
  const screen = new THREE.Mesh(geo, null);
  g.add(screen);
  // Rahmen: Ring-Kappen oben/unten (dünne Zylinder-Segmente) + Rückwand bis an den Turm
  const ring = (y, hh, r0, r1) => new THREE.CylinderGeometry(r1, r1, hh, seg, 1, false, t0, t1 - t0).translate(0, y, 0);
  const parts = [
    ring(S.h + 0.09, 0.18, 0, S.r + 0.12), ring(-0.09, 0.18, 0, S.r + 0.12),
    new THREE.CylinderGeometry(S.r - 0.06, S.r - 0.06, S.h, seg, 1, true, t0, t1 - t0).translate(0, S.h / 2, 0),
  ];
  for (const th of [t0, t1]) {   // seitliche Blenden
    parts.push(box(0.16, S.h + 0.3, 0.5, 0, 0, 0).rotateY(th).translate(Math.sin(th) * (S.r - 0.1), S.h / 2, Math.cos(th) * (S.r - 0.1)));
  }
  const frame = new THREE.Mesh(mergeGeometries(parts.map((p) => p.toNonIndexed ? p.toNonIndexed() : p)), mats.frame);
  frame.receiveShadow = true;
  g.add(frame);
  const tm = (t0 + t1) / 2, F = { nx: Math.sin(tm), nz: Math.cos(tm), mx: S.c[0] + Math.sin(tm) * S.r, mz: S.c[1] + Math.cos(tm) * S.r };
  const spill = new THREE.Mesh(new THREE.PlaneGeometry(7, 14), mats.spill(S));
  spill.rotation.order = 'YXZ'; spill.rotation.y = tm; spill.rotation.x = -Math.PI / 2;
  spill.geometry.rotateZ(Math.PI);
  spill.position.set(Math.sin(tm) * (S.r + 7), -S.y0 + 0.04, Math.cos(tm) * (S.r + 7));
  spill.userData.bodenRel = true;
  g.add(spill);
  return { g, screen, F, spill };
}

// ---------------- Hauptklasse ----------------
export class Werbung {
  constructor({ scene, world, renderer, sfx = null }) {
    this.scene = scene; this.world = world; this.renderer = renderer; this.sfx = sfx;
    this.root = new THREE.Group(); this.root.name = 'Medienfassaden';
    this.screens = []; this.T = 0; this.code = 0; this.codeSoll = 0; this.codeSeit = -99;
    this.erzwungen = null;            // Test: setCode()
    this.takeoverAb = TAKEOVER.erste; // nächster Übernahme-Beginn (Spielzeit)
    this.produkt = null;
    this._v = new THREE.Vector3(); this._m = new THREE.Matrix4(); this._frust = new THREE.Frustum(); this._s = new THREE.Sphere();
    this.load_ = 0;
  }

  load() {
    const frameMat = new THREE.MeshStandardMaterial({ color: 0x15171b, roughness: 0.5, metalness: 0.25 });
    const spillMat = () => new THREE.ShaderMaterial({
      uniforms: { uColor: { value: new THREE.Color(0, 0, 0) }, uK: { value: 0 } },
      vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
      fragmentShader: SPILL_FRAG, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
      polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2,
    });
    const mats = { frame: frameMat, spill: spillMat };
    for (const S of SCREENS) {
      const B = S.typ === 'curved' ? bauCurved(S, mats) : bauFlat(S, mats);
      const [cw, ch] = FORMATE[S.kind];
      const mk = () => {
        const c = document.createElement('canvas'); c.width = cw; c.height = ch;
        const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
        t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter;
        return { c, ctx: c.getContext('2d'), t };
      };
      const vr = mk(), code = mk();
      const breite = S.typ === 'curved' ? S.r * THREE.MathUtils.degToRad(S.t1 - S.t0) : S.w;
      const tiles = new THREE.Vector2(Math.max(4, Math.round(breite / WB.kachel)), Math.max(2, Math.round(S.h / WB.kachel)));
      const mat = new THREE.ShaderMaterial({
        uniforms: {
          tVR: { value: vr.t }, tCode: { value: code.t }, uMix: { value: 0 }, uT: { value: 0 },
          uBright: { value: WB.hell }, uBrightCode: { value: WB.hellCode }, uSeed: { value: Math.random() },
          uDepth: { value: 0 }, uLoad: { value: 0 }, uDim: { value: 1 },
          uTiles: { value: tiles }, uSize: { value: new THREE.Vector2(breite, S.h) }, uPx: { value: new THREE.Vector2(cw, ch) },
          uCam: { value: new THREE.Vector3(0, 0, 20) },
        },
        vertexShader: VERT, fragmentShader: FRAG,
      });
      B.screen.material = mat;
      this.root.add(B.g);
      // Lichtschein auf die echte Bodenhöhe vor dem Screen setzen
      const gy = this.world && this.world.heightAt ? this.world.heightAt(B.F.mx + B.F.nx * 5, B.F.mz + B.F.nz * 5) : null;
      if (Number.isFinite(gy)) B.spill.position.y += gy;
      this.screens.push({
        S, ...B, vr, code, mat, seed: Math.random(), next: 0, mix: 0, mixSoll: 0, mixAb: 0,
        slot: -1, kamp: null, tKamp: 0, avg: new THREE.Color(), avgNext: 0, dist: 50, sichtbar: true, px: 0,
        center: new THREE.Vector3(B.F.mx, S.y0 + S.h / 2, B.F.mz), radius: Math.hypot(S.typ === 'curved' ? 6 : S.w, S.h) / 2,
      });
    }
    // kleine Mittelwert-Leinwand für die Lichtfarbe auf dem Boden
    this.avgC = document.createElement('canvas'); this.avgC.width = this.avgC.height = 2;
    this.avgX = this.avgC.getContext('2d', { willReadFrequently: true });
    this.scene.add(this.root);
    this.ladeProdukt().catch((e) => console.warn('Werbung: Produktmodell fehlt', e));
    // Schriften erst nach dem Laden sauber zeichnen (Canvas nutzt sonst die Ersatzschrift)
    if (document.fonts) document.fonts.ready.then(() => { for (const s of this.screens) s.next = 0; });
    return this;
  }

  // ---------- 3D-Produkt: das echte Headset tritt aus dem Hero-Screen ----------
  async ladeProdukt() {
    const hero = this.screens.find((s) => s.S.schaukasten); if (!hero) return;
    const gltf = await new GLTFLoader().loadAsync('assets/brille/ar_brille.glb');
    const pm = new THREE.PMREMGenerator(this.renderer);
    const env = pm.fromScene(new RoomEnvironment(), 0.03).texture; pm.dispose();
    const modell = gltf.scene;
    const vrMats = [], codeMats = [];
    const draht = new THREE.MeshBasicMaterial({ color: 0x7fe7ff, wireframe: true, transparent: true, opacity: 0.0, blending: THREE.AdditiveBlending, depthWrite: false });
    const meshes = []; modell.traverse((o) => { if (o.isMesh) meshes.push(o); });   // erst sammeln: unten kommen Drahtgitter-Kinder dazu
    meshes.forEach((o) => {
      const m = o.material.clone();
      if (m.isMeshStandardMaterial) { m.envMap = env; m.envMapIntensity = 1.25; m.roughness = Math.min(m.roughness, 0.45); }   // eigene Farben behalten, nur Studio-Spiegelungen dazu
      m.userData.basisOpacity = m.transparent ? m.opacity : 1;
      o.material = m; vrMats.push(m);
      const d = new THREE.Mesh(o.geometry, draht); o.add(d); codeMats.push(d);
      o.castShadow = false;
    });
    const box3 = new THREE.Box3().setFromObject(modell), size = box3.getSize(new THREE.Vector3()), mitte = box3.getCenter(new THREE.Vector3());
    modell.position.sub(mitte);
    const halter = new THREE.Group(); halter.add(modell);
    const zielBreite = hero.S.w * 0.4;
    halter.userData.basisScale = zielBreite / Math.max(size.x, 1e-3);
    // Sensor-Kegel (nur Code): fünf Strahlen aus der Stirnleiste auf den Platz / den Spieler
    const kegelMat = new THREE.ShaderMaterial({
      uniforms: { uK: { value: 0 }, uT: { value: 0 } },
      vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
      fragmentShader: `uniform float uK, uT; varying vec2 vUv;
        void main(){ float a = (1.0 - vUv.y); float band = 0.6 + 0.4 * sin(vUv.y * 40.0 - uT * 6.0);
          gl_FragColor = vec4(vec3(0.3, 0.85, 1.0) * a * a * band * uK * 0.35, 1.0); }`,
      transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide,
    });
    const kegel = new THREE.Group();
    for (let i = 0; i < 5; i++) {
      const c = new THREE.Mesh(new THREE.ConeGeometry(1, 1, 24, 1, true).translate(0, -0.5, 0).rotateX(-Math.PI / 2), kegelMat);
      c.userData.i = i; kegel.add(c);
    }
    hero.g.add(halter); hero.g.add(kegel);
    this.produkt = { hero, halter, modell, vrMats, codeMats, draht, kegel, kegelMat, sichtbar: 0 };
  }

  // ---------- Zeitplan ----------
  // welche Kampagne zeigt Screen s zur Zeit T? -> { id, t, dur, sync, part }
  plan(s, i, T) {
    const tk = this.takeoverAb;
    if (T >= tk && T < tk + TAKEOVER.dauer) {
      const lt = T - tk, sync = Math.min(1, lt / 0.8) * Math.min(1, (TAKEOVER.dauer - lt) / 0.8);
      return { id: 'takeover', key: 'tk' + Math.round(tk), t: lt, dur: TAKEOVER.dauer, sync, part: { i, n: this.screens.length } };
    }
    const S = s.S, off = s.seed * S.dur * S.folge.length;
    const ab = T + off, n = Math.floor(ab / S.dur);
    return { id: S.folge[n % S.folge.length], key: 'n' + n, t: ab - n * S.dur, dur: S.dur, sync: 0, part: { i, n: this.screens.length } };
  }

  takeover() { this.takeoverAb = this.T + 0.2; }       // Test: Übernahme sofort starten
  setCode(c) { this.erzwungen = c == null ? null : (c ? 1 : 0); }

  // ---------- je Bild ----------
  update(dt, camera, player, code) {
    if (!this.screens.length) return;
    this.T += dt;
    const T = this.T;
    if (T > this.takeoverAb + TAKEOVER.dauer) this.takeoverAb += TAKEOVER.periode;
    this.load_ = Math.min(1, this.load_ + dt / 1.5);
    // Moduswechsel: Ziel merken, Startzeit je Screen nach Abstand zum Spieler (Welle über den Platz)
    const soll = this.erzwungen ?? (code ? 1 : 0);
    if (soll !== this.codeSoll) { this.codeSoll = soll; this.codeSeit = T; if (this.sfx && this.sfx.ctx) this.klang(soll); }
    camera.updateMatrixWorld();
    this._m.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse); this._frust.setFromProjectionMatrix(this._m);
    const pp = player ? player.pos : camera.position;
    let budget = WB.maxJeBild;
    const order = this.screens.map((s, i) => i).sort((a, b) => this.screens[a].next - this.screens[b].next);
    for (let i = 0; i < this.screens.length; i++) {
      const s = this.screens[i], u = s.mat.uniforms;
      s.dist = s.center.distanceTo(pp);
      this._s.center.copy(s.center); this._s.radius = s.radius;
      s.sichtbar = this._frust.intersectsSphere(this._s);
      // Übergang
      const start = this.codeSeit + s.dist * WB.welle;
      if (T >= start) s.mix += Math.sign(this.codeSoll - s.mix) * Math.min(Math.abs(this.codeSoll - s.mix), dt / WB.uebergang);
      u.uMix.value = s.mix; u.uT.value = T; u.uLoad.value = this.load_;
      // Kampagne
      const P = this.plan(s, i, T);
      if (P.key !== s.slot) { s.slot = P.key; s.kamp = P.id; s.next = 0; }
      s.P = P;
      // Hero-Schaukasten: öffnet sich bei Launch und Übernahme
      if (s.S.schaukasten) {
        const offen = (P.id === 'launch' && P.t > 1.2 && P.t < P.dur - 1.2) || (P.id === 'takeover' && P.t > 7.2 && P.t < P.dur - 0.9);
        u.uDepth.value += ((offen ? 2.6 : 0) - u.uDepth.value) * Math.min(1, dt * 1.6);
        if (u.uDepth.value < 0.01) u.uDepth.value = 0;
        // Kamera in Screen-Koordinaten
        this._v.copy(camera.position); s.screen.worldToLocal(this._v); u.uCam.value.copy(this._v);
      }
      // Ruhe-Slots etwas dunkler, damit nicht alles gleichzeitig laut ist
      u.uDim.value += (((P.id === 'ruhe') ? 0.6 : 1) - u.uDim.value) * Math.min(1, dt * 2);
    }
    // Canvas neu zeichnen: fälligste zuerst, mit Budget
    for (const i of order) {
      const s = this.screens[i];
      if (budget <= 0) break;
      if (T < s.next) continue;
      const fps = !s.sichtbar ? WB.fpsAus : (s.dist < 45 || s.S.kind === 'hero') ? WB.fpsNah : WB.fpsFern;
      s.next = T + 1 / fps;
      this.zeichne(s, T);
      budget--;
    }
    // Lichtfarbe für den Bodenschein (4× je s, aus dem jeweils sichtbaren Canvas)
    for (const s of this.screens) {
      if (T >= s.avgNext) {
        s.avgNext = T + 0.25 + s.seed * 0.05;
        const src = s.mix > 0.5 ? s.code.c : s.vr.c;
        this.avgX.drawImage(src, 0, 0, 2, 2);
        const d = this.avgX.getImageData(0, 0, 2, 2).data;
        let r = 0, g = 0, b = 0; for (let k = 0; k < 16; k += 4) { r += d[k]; g += d[k + 1]; b += d[k + 2]; }
        s.avgSoll = [r / 1020, g / 1020, b / 1020];
      }
      if (s.avgSoll) { const k = Math.min(1, dt * 3); s.avg.r += (s.avgSoll[0] ** 2.2 - s.avg.r) * k; s.avg.g += (s.avgSoll[1] ** 2.2 - s.avg.g) * k; s.avg.b += (s.avgSoll[2] ** 2.2 - s.avg.b) * k; }
      const su = s.spill.material.uniforms;
      su.uColor.value.copy(s.avg); su.uK.value = WB.spill * this.load_ * s.mat.uniforms.uDim.value * (s.S.kind === 'band' ? 0.6 : 1) * (s.S.y0 > 8 ? 0.6 : 1);
    }
    this.updateProdukt(dt, T, player, camera);
  }

  zeichne(s, T) {
    const P = s.P, K = kampagne(P.id);
    const [w, h] = FORMATE[s.S.kind];
    const f = { t: P.t, T, dur: P.dur, w, h, kind: s.S.kind, seed: s.seed, reveal: s.mix, sync: P.sync, part: P.part };
    try {
      if (s.mix < 0.999) { K.vr(s.vr.ctx, f); s.vr.t.needsUpdate = true; }
      if (s.mix > 0.001) { K.code(s.code.ctx, f); s.code.t.needsUpdate = true; }
    } catch (e) {
      if (!s.fehler) { console.warn('Werbung: Kampagne', P.id, e); s.fehler = true; }
    }
  }

  updateProdukt(dt, T, player, camera) {
    const pr = this.produkt; if (!pr) return;
    const s = pr.hero, P = s.P;
    // sichtbar: Launch-Kampagne t 3..9,4 s, Übernahme t 7,6..13,2 s
    let soll = 0, lt = 0;
    if (P.id === 'launch' && P.t > 3.0 && P.t < 9.4) { soll = 1; lt = P.t - 3.0; }   // Bildmitte ist dann frei (nur Lichtringe)
    if (P.id === 'takeover' && P.t > 7.6 && P.t < 13.2) { soll = 1; lt = P.t - 7.6; }   // nach Countdown + Lichtwelle
    pr.sichtbar += (soll - pr.sichtbar) * Math.min(1, dt * (soll ? 1.4 : 2.5));
    const k = pr.sichtbar, raus = THREE.MathUtils.smootherstep(k, 0, 1);
    pr.halter.visible = k > 0.01; pr.kegel.visible = k > 0.01 && s.mix > 0.02;
    if (!pr.halter.visible) return;
    const sc = pr.halter.userData.basisScale * (0.55 + 0.45 * raus);
    pr.halter.scale.setScalar(sc);
    // tritt aus der Bildebene heraus (z = 0 -> 3,2 m vor dem Screen), langsame Präsentationsdrehung
    pr.halter.position.set(0, -s.S.h * 0.14 + 0.25 * Math.sin(T * 0.6), -1.2 + 4.4 * raus);
    pr.halter.rotation.set(0.42 + 0.05 * Math.sin(T * 0.4), -1.1 * Math.exp(-lt * 0.45) + 0.28 * Math.sin(lt * 0.5), 0);   // dreht sich aus dem Profil zum Betrachter
    // Code: das Produkt wird zum Erfassungsgerät (Drahtgitter, Sensor-Kegel auf den Spieler)
    const c = s.mix;
    for (const m of pr.vrMats) { m.opacity = (m.userData.basisOpacity ?? 1) * (1 - c * 0.92); m.transparent = c > 0.01 || m.userData.basisOpacity < 1; }
    pr.draht.opacity = c * 0.55;
    pr.kegelMat.uniforms.uK.value = c * k; pr.kegelMat.uniforms.uT.value = T;
    if (pr.kegel.visible) {
      const kopf = this._v.copy(player ? player.pos : camera.position); if (player) kopf.y += 1.6;
      s.g.updateMatrixWorld(); s.g.worldToLocal(kopf);           // Spielerkopf im Screen-Raum
      const von = pr.halter.position;
      for (const cone of pr.kegel.children) {
        const i = cone.userData.i;
        cone.position.set(von.x + (i - 2) * sc * 0.035, von.y + sc * 0.03, von.z + sc * 0.05);
        // Kegel 2 zielt auf den Spieler, die anderen fächern über den Platz
        const ziel = (cone.userData.ziel ||= new THREE.Vector3()).set(kopf.x + (i - 2) * 9, kopf.y - (i === 2 ? 0 : 1.5), kopf.z + Math.abs(i - 2) * 4);
        const len = cone.position.distanceTo(ziel);
        cone.scale.set(len * (i === 2 ? 0.07 : 0.12), len * (i === 2 ? 0.07 : 0.12), len);
        cone.lookAt(ziel.clone().applyMatrix4(s.g.matrixWorld));
      }
    }
  }

  // kurzer, zurückhaltender Ton beim Moduswechsel (über die vorhandene WebAudio-Ausgabe)
  klang(code) {
    const a = this.sfx.ctx, out = this.sfx.out; if (!a || !out) return;
    const t = a.currentTime, g = a.createGain(); g.gain.value = 0; g.connect(out);
    const f = code ? [196, 185] : [392, 523.25];
    f.forEach((fr, i) => {
      const o = a.createOscillator(); o.type = code ? 'sawtooth' : 'sine'; o.frequency.value = fr;
      const lp = a.createBiquadFilter(); lp.type = 'lowpass'; lp.frequency.value = code ? 600 : 2400;
      o.connect(lp); lp.connect(g); o.start(t + i * 0.09); o.stop(t + 1.2);
    });
    g.gain.linearRampToValueAtTime(0.05, t + 0.08); g.gain.exponentialRampToValueAtTime(0.0005, t + 1.1);
  }

  info() {
    return {
      T: +this.T.toFixed(1), code: this.codeSoll, takeoverIn: +(this.takeoverAb - this.T).toFixed(1), produkt: !!this.produkt,
      screens: this.screens.map((s) => ({ id: s.S.id, kamp: s.kamp, t: s.P ? +s.P.t.toFixed(1) : null, mix: +s.mix.toFixed(2), dist: +s.dist.toFixed(1), sichtbar: s.sichtbar, tiefe: +s.mat.uniforms.uDepth.value.toFixed(2) })),
    };
  }

  // Standpunkt (für Tests/Screenshots): Augenhöhe vor einem Screen
  blickAuf(id, abstand = 22, hoehe = 1.7) {
    const s = this.screens.find((x) => x.S.id === id); if (!s) return null;
    const p = new THREE.Vector3(s.F.mx + s.F.nx * abstand, hoehe, s.F.mz + s.F.nz * abstand);
    return { von: p.toArray(), nach: s.center.toArray() };
  }
}
