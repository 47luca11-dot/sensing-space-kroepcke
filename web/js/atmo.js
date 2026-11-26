// Darstellungsmodus "Atmosphäre" (?atmo, Taste P zyklisch Mesh -> Punktwolke -> Atmosphäre):
// dieselbe Punktwolke wie der Scan-Look, aber als sonnige/dunstige Stadt bis zum Horizont.
// - Albedo-Rückrechnung: die Kachelfarben sind in Blender gebacken (bl_light.shade). Mit den Licht-Kanälen aus
//   pipeline/pointcloud/bl_kanaele.py (t_*.lk: Himmelssicht, AO, Schatten der gebackenen Sonne + 8 Sonnenstände) rechnet der
//   Shader exakt auf die Albedo zurück und beleuchtet neu: Sonne (Uhrzeit, Schatten zwischen den gebackenen Ständen
//   überblendet), Himmel (aus dem Himmelsmodell), Bodenreflex, nasse Flächen bei Regen. Ohne .lk: Näherung.
// - Himmel: Einfachstreuung Rayleigh + Mie (Nishita) auf der CPU in eine kleine Textur, dazu Sonnenscheibe, Wolken, Sterne.
// - Luftperspektive/Höhennebel analytisch je Punkt (Dunst mit Mie-Glanz in Sonnenrichtung), Fernbereich geht in den
//   Horizont über. Nachbearbeitung: Glühen, Lichtstrahlen (radial um die Sonne), ACES, Vignette, Korn.
// - Dichte: Anteil je Punkt aus der Pixelgröße des Punktabstands (f = (Abstand·px/K/d)²) -> Fernbereich grob (_a, neu
//   gemischt je Kachel), Nahbereich fein (_b je 8-m-Zelle), Punkte als runde Scheiben in Größe des effektiven Abstands.
import * as THREE from 'three';
import { PointCloud, PC, SCAN_SPEED, SCAN_MAX } from './pointcloud.js';
import { QUAD_VERT, HASH_GLSL, VNOISE_GLSL } from './glsl.js';

export const ATMO = {
  time: 17.6, weather: 0, fog: 1, ev: 0, dust: 1,   // Wetter 0 = Klar (GTA-Look 2026-11-26, vorher 1 = Diesig)
  kpx: 3.4,          // Ziel-Punktabstand in Pixeln (größer = weniger Punkte)
  sizeK: 0.75,        // Scheibendurchmesser relativ zum effektiven Punktabstand (Lücken füllt der Füll-Durchgang in end())
  maxPx: 30, nearFull: 4,
  end: 1500,         // Sichtweite (m)
  fineDist: 72,      // feine Stufe (_b) bis hier laden (m, Kachelrand)
  dupR: 20,          // Verdichtungs-Durchgänge nur bis hier (Nahbereich, kostet wenig)
};
// Farbkorrektur der Atmosphäre (COMP): Kontrast, Look, Lokalkontrast, Schwarzpunkt – im Optionsmenü einstellbar
export const GRADE = { con: 1.12, punch: 1.08, sat: 1.12, clar: 0.22, black: 0.003, sharp: 0.35, split: 1 };   // sharp/split: GTA-Look 2026-11-26
export const WEATHER = [
  //          Dunst (Mie)  Bodennebel   Nebelhöhe   Wolken   Sonne  nass  Regen Staub  Fernsicht-Extinktion
  { name: 'Klar',    mie: 1.0, fogD: 0.0008, fogH: 70,  cloud: 0.28, sun: 1.0,  wet: 0, rain: 0, dust: 1.0, haze: 0.00022 },
  { name: 'Diesig',  mie: 2.2, fogD: 0.0012, fogH: 110, cloud: 0.22, sun: 0.95, wet: 0, rain: 0, dust: 1.2, haze: 0.0005 },   // 2026-11-24 klarer: weniger Grauschleier
  { name: 'Nebel',   mie: 6.0, fogD: 0.0120, fogH: 45,  cloud: 0.75, sun: 0.35, wet: 0.25, rain: 0, dust: 0.5, haze: 0.0016 },
  { name: 'Bedeckt', mie: 2.5, fogD: 0.0022, fogH: 140, cloud: 1.0,  sun: 0.05, wet: 0, rain: 0, dust: 0.15, haze: 0.0006 },
  { name: 'Regen',   mie: 3.0, fogD: 0.0050, fogH: 140, cloud: 1.0,  sun: 0.02, wet: 1, rain: 1, dust: 0,   haze: 0.0011 },
];
export const fmtTime = (h) => { const m = Math.round(h * 60) % 1440; return `${String(Math.floor(m / 60)).padStart(2, '0')}:${String(m % 60).padStart(2, '0')}`; };

// ---------------------------------------------------------------- Sonne (wie bl_kanaele.py)
const LAT = THREE.MathUtils.degToRad(52.37), DECL = THREE.MathUtils.degToRad(10.0), NOON = 13.35;
export function sunDir(hour, out = new THREE.Vector3()) {
  const H = THREE.MathUtils.degToRad((hour - NOON) * 15);
  const sinE = Math.sin(LAT) * Math.sin(DECL) + Math.cos(LAT) * Math.cos(DECL) * Math.cos(H);
  const e = Math.asin(sinE);
  const az = Math.atan2(Math.sin(H), Math.cos(H) * Math.sin(LAT) - Math.tan(DECL) * Math.cos(LAT)) + Math.PI;
  return out.set(Math.sin(az) * Math.cos(e), sinE, -Math.cos(az) * Math.cos(e));
}

// ---------------------------------------------------------------- Himmel: Einfachstreuung (Nishita) auf der CPU
const RE = 6360e3, RA = 6420e3, HR = 7994, HM = 1200, BR = [5.8e-6, 13.5e-6, 33.1e-6], BM0 = 21e-6, SUN_I = 20;
const BO = [0.65e-6 * 1.6, 1.881e-6 * 1.6, 0.085e-6 * 1.6];   // Ozon (Chappuis-Band): nimmt Grün/Orange -> Dämmerung blau statt oliv
function raySphere(oy, dx, dy, dz, R) {           // Ursprung (0, oy, 0); Rückgabe: weiterer Schnittpunkt-Abstand oder -1
  const b = oy * dy, c = oy * oy - R * R, disc = b * b - c;
  if (disc < 0) return -1;
  const s = Math.sqrt(disc); const t1 = -b - s, t2 = -b + s;
  return t2 < 0 ? -1 : (t1 > 0 ? t1 : t2);
}
function hitsEarth(oy, dx, dy, dz) { const b = oy * dy, c = oy * oy - RE * RE, disc = b * b - c; return disc > 0 && (-b - Math.sqrt(disc)) > 0; }
function lightDepth(px, py, pz, s) {               // optische Tiefe Richtung Sonne ab Punkt p (R, M) oder null im Erdschatten
  const r = Math.hypot(px, py, pz); const ux = px / r, uy = py / r, uz = pz / r;
  const mu = ux * s.x + uy * s.y + uz * s.z;
  const b = r * mu, c = r * r - RA * RA; const tl = -b + Math.sqrt(Math.max(b * b - c, 0));
  // Erdschatten
  const ce = r * r - RE * RE, de = b * b - ce; if (de > 0 && -b - Math.sqrt(de) > 0) return null;
  const N = 8; let oR = 0, oM = 0;
  for (let j = 0; j < N; j++) {
    const v = (j + 0.5) / N, t = tl * v * v, ds = tl * 2 * v / N; const qx = px + s.x * t, qy = py + s.y * t, qz = pz + s.z * t;
    const h = Math.hypot(qx, qy, qz) - RE; oR += Math.exp(-h / HR) * ds; oM += Math.exp(-h / HM) * ds;
  }
  return [oR, oM];
}
function skyRadiance(dx, dy, dz, s, mieK, out) {
  const oy = RE + 2; const BM = BM0 * mieK;
  const tmax = raySphere(oy, dx, dy, dz, RA);
  let t1 = tmax; if (hitsEarth(oy, dx, dy, dz)) { const b = oy * dy, c = oy * oy - RE * RE; t1 = -b - Math.sqrt(b * b - c); }
  const N = 18; let sR0 = 0, sR1 = 0, sR2 = 0, sM0 = 0, sM1 = 0, sM2 = 0, oR = 0, oM = 0;
  const mu = dx * s.x + dy * s.y + dz * s.z;
  for (let i = 0; i < N; i++) {
    const v = (i + 0.5) / N, t = t1 * v * v, ds = t1 * 2 * v / N; const px = dx * t, py = oy + dy * t, pz = dz * t;
    const h = Math.hypot(px, py, pz) - RE; const hr = Math.exp(-h / HR) * ds, hm = Math.exp(-h / HM) * ds;
    oR += hr; oM += hm;
    const L = lightDepth(px, py, pz, s); if (!L) continue;
    for (let k = 0; k < 3; k++) {
      const tau = (BR[k] + BO[k]) * (oR + L[0]) + BM * 1.1 * (oM + L[1]); const a = Math.exp(-tau);
      if (k === 0) { sR0 += a * hr; sM0 += a * hm; } else if (k === 1) { sR1 += a * hr; sM1 += a * hm; } else { sR2 += a * hr; sM2 += a * hm; }
    }
  }
  const pR = 3 / (16 * Math.PI) * (1 + mu * mu), g = 0.76;
  const pM = 3 / (8 * Math.PI) * ((1 - g * g) * (1 + mu * mu)) / ((2 + g * g) * Math.pow(1 + g * g - 2 * g * mu, 1.5));
  const MS = 1.35;                                   // grobe Mehrfachstreuung
  out[0] = MS * SUN_I * (sR0 * BR[0] * pR + sM0 * BM * pM);
  out[1] = MS * SUN_I * (sR1 * BR[1] * pR + sM1 * BM * pM);
  out[2] = MS * SUN_I * (sR2 * BR[2] * pR + sM2 * BM * pM);
  return out;
}
function sunTransmittance(s, mieK) {                 // Sonnenlicht am Boden (Irradianz auf Fläche senkrecht zur Sonne)
  const L = lightDepth(0, RE + 2, 0, s);
  if (!L) return [0, 0, 0];
  return BR.map((b, k) => SUN_I * Math.exp(-((b + BO[k]) * L[0] + BM0 * mieK * 1.1 * L[1])));
}

const SKY_W = 64, SKY_H = 32;
export function computeSky(hour, w, fogMul) {
  const s = sunDir(hour);
  const sElev = Math.asin(s.y);
  // Dämmerung: Einfachstreuung unterschätzt den Himmel bei tiefer Sonne stark (Mehrfachstreuung fehlt) ->
  // Himmel mit einer Sonne knapp über dem Horizont rechnen und mit sinkender Sonne abdunkeln
  const E0 = THREE.MathUtils.degToRad(1.5);
  const sSky = sElev >= E0 ? s : new THREE.Vector3(s.x, 0, s.z).normalize().multiplyScalar(Math.cos(E0)).setY(Math.sin(E0));
  const tw = sElev >= E0 ? 1 : Math.exp(THREE.MathUtils.radToDeg(sElev - E0) / 2.3);
  const nightSky = [0.0006, 0.0009, 0.0019];
  // Nishita braucht eine Sonne leicht über dem Horizont für Dämmerung: bis -9° rechnen
  const data = new Float32Array(SKY_W * SKY_H * 4), tmp = [0, 0, 0];
  const up = [0, 0, 0], side = [0, 0, 0], hor = [0, 0, 0]; let horW = 0;
  const dOm = (2 * Math.PI / SKY_W) * (1 / SKY_H);
  for (let j = 0; j < SKY_H; j++) {
    const v = (j + 0.5) / SKY_H, y = v * v;                     // v = sqrt(Höhe): mehr Zeilen am Horizont
    const rxy = Math.sqrt(1 - y * y);
    for (let i = 0; i < SKY_W; i++) {
      const phi = ((i + 0.5) / SKY_W - 0.5) * 2 * Math.PI;
      const dx = Math.sin(phi) * rxy, dz = -Math.cos(phi) * rxy;
      skyRadiance(dx, Math.max(y, 0.04), dz, sSky, w.mie, tmp);   // Horizont nicht dunkler als knapp darüber (Einfachstreuung saugt ihn sonst braun aus)
      for (let k = 0; k < 3; k++) tmp[k] = tmp[k] * tw + nightSky[k] * (0.6 + 0.4 * y);
      const o = (j * SKY_W + i) * 4; data[o] = tmp[0]; data[o + 1] = tmp[1]; data[o + 2] = tmp[2]; data[o + 3] = 1;
      const om = dOm * 2 * v;                                     // dΩ = dφ · d(y), y = v²
      for (let k = 0; k < 3; k++) { up[k] += tmp[k] * y * om; side[k] += tmp[k] * rxy * om / Math.PI; }
      if (y < 0.12 && dx * s.x + dz * s.z < 0.2 * rxy) { for (let k = 0; k < 3; k++) hor[k] += tmp[k]; horW++; }
    }
  }
  for (let k = 0; k < 3; k++) hor[k] /= Math.max(horW, 1);
  const sunT = s.y > -0.03 ? sunTransmittance(s, w.mie) : [0, 0, 0];
  const horizonFade = THREE.MathUtils.smoothstep(sElev, THREE.MathUtils.degToRad(-1.5), THREE.MathUtils.degToRad(3));
  const sunE = sunT.map((x) => x * horizonFade);
  return { s, sElev, data, up, side, hor, sunE };
}

// ---------------------------------------------------------------- GLSL: gemeinsame Luftperspektive
export const FOG_GLSL = /* glsl */`
uniform vec3 uFogAmb, uSunDir, uSunCol; uniform float uFogD, uFogH, uHaze, uSunFog, uCamY;
uniform sampler2D uSkyTex;
// Horizontfarbe des Himmels in Richtung dir (Nebel/Dunst nimmt die Farbe des Horizonts an -> Ferne geht nahtlos in den Himmel)
vec3 horizonAt(vec3 dir){ return texture2D(uSkyTex, vec2(atan(dir.x, -dir.z) / 6.2832 + 0.5, 0.2)).rgb; }
float hg(float c, float g){ float g2 = g * g; return (1.0 - g2) / (12.566 * pow(max(1.0 + g2 - 2.0 * g * c, 1e-4), 1.5)); }
float layerOD(float dens, float H, float h0, float dy, float d){
  float k = dy * d / H; float g = abs(k) > 1e-3 ? (1.0 - exp(-k)) / k : 1.0 - 0.5 * k;
  return dens * exp(-max(h0, -20.0) / H) * d * g;
}
// rgb = Inscatter, a = Transmission
vec4 aerialK(vec3 dir, float d, float hk){
  float od = layerOD(uFogD, uFogH, uCamY, dir.y, d) + layerOD(uHaze * hk, 900.0, uCamY, dir.y, d);
  float T = exp(-od);
  float c = dot(dir, uSunDir);
  vec3 ins = horizonAt(dir) * 0.92 + uFogAmb * 0.15 + uSunCol * uSunFog * 0.45 * (hg(c, 0.62) * 0.8 + 0.2 * hg(c, 0.15));
  return vec4(ins * (1.0 - T), T);
}
vec4 aerial(vec3 dir, float d){ return aerialK(dir, d, 1.0); }
// Himmelsfarbe (ohne Wolken/Sonne) in Richtung dir, knapp über dem Horizont -> Fernbereich und Boden gehen nahtlos über
vec3 skyAt(vec3 d){
  float u = atan(d.x, -d.z) / 6.2832 + 0.5, v = sqrt(clamp(d.y, 0.002, 1.0));
  vec3 c = texture2D(uSkyTex, vec2(u, max(v, 0.5 / 32.0))).rgb;
  vec4 ap = aerialK(normalize(vec3(d.x, max(d.y, 0.002), d.z)), 30000.0, 0.25);
  return c * ap.a + ap.rgb;
}`;
// Sonnenschatten zur Laufzeit: zwei Kaskaden (nah ~180 m, fern ~1,8 km) aus den Kollisions-/Verdecker-Meshes; -1 = außerhalb
export const SHADOW_GLSL = /* glsl */`
uniform sampler2D uShTex0, uShTex1; uniform mat4 uShM0, uShM1; uniform float uShOn, uShT0, uShT1, uShB0, uShB1;
float shTap(sampler2D t, vec2 uv, float z){ return step(z, texture2D(t, uv).r); }
// Schlagschatten der Figur (eigene kleine Tiefenkarte um den Spieler, siehe Atmosphere.updateFigure)
uniform sampler2D uFigTex; uniform mat4 uFigM; uniform float uFigOn, uFigR;
float figShadow(vec3 p){
  if (uFigOn < 0.5) return 1.0;
  vec3 q = (uFigM * vec4(p, 1.0)).xyz * 0.5 + 0.5;
  if (q.x < 0.0 || q.y < 0.0 || q.x > 1.0 || q.y > 1.0 || q.z > 1.0) return 1.0;
  float z = q.z - 0.0025, o = uFigR;
  float s = shTap(uFigTex, q.xy, z) * 2.0 + shTap(uFigTex, q.xy + vec2(o, 0.3 * o), z) + shTap(uFigTex, q.xy + vec2(-o, -0.3 * o), z)
          + shTap(uFigTex, q.xy + vec2(-0.3 * o, o), z) + shTap(uFigTex, q.xy + vec2(0.3 * o, -o), z);
  return mix(1.0, s / 6.0, uFigOn);
}
float shadowAt(vec3 p, vec3 n){
  if (uShOn < 0.5) return -1.0;
  vec3 q = (uShM0 * vec4(p + n * 0.18, 1.0)).xyz * 0.5 + 0.5;
  if (all(greaterThan(q, vec3(0.003))) && all(lessThan(q, vec3(0.997)))) {
    float z = q.z - uShB0, o = uShT0 * 0.9;
    return 0.25 * (shTap(uShTex0, q.xy + vec2(-o, -o), z) + shTap(uShTex0, q.xy + vec2(o, -o), z) + shTap(uShTex0, q.xy + vec2(-o, o), z) + shTap(uShTex0, q.xy + vec2(o, o), z));
  }
  q = (uShM1 * vec4(p + n * 0.8, 1.0)).xyz * 0.5 + 0.5;
  if (all(greaterThan(q, vec3(0.003))) && all(lessThan(q, vec3(0.997)))) {
    float z = q.z - uShB1, o = uShT1 * 0.7;
    return 0.5 * (shTap(uShTex1, q.xy + vec2(-o, 0.0), z) + shTap(uShTex1, q.xy + vec2(o, 0.0), z));
  }
  return -1.0;
}`;

const VERT = /* glsl */`
attribute vec3 pos; attribute vec4 col; attribute vec2 oct; attribute vec2 lk;
uniform vec3 uOrigin, uQuant, uCam;
uniform float uOff, uN, uSpacing, uPx, uFmax, uHasLk, uDup, uDupN, uDupR, uKpx, uKfar, uSizeK, uMaxPx, uNearFull, uEnd, uCull;
uniform vec3 uSkyUp, uSkySide, uBounce, uSkyZen, uSkyHor;
uniform vec3 uBakedSun, uBakedSunCol, uBakedSkyCol, uBakedBounce;
uniform float uSunK, uSunW, uWet, uIndoor, uNight, uWinK, uLampK, uDbg;
uniform sampler2D uLampTex; uniform vec3 uLampC;
${SHADOW_GLSL}
uniform vec3 uScanO; uniform float uScanR, uScanOn, uRingK;
uniform vec3 uHideMin, uHideMax;
uniform sampler2D uNahD, uTreeMask; uniform float uNahOn, uTreeOn; uniform vec3 uTreeG;   // Kröpcke-Nahbereich als Flächen (js/nahbereich.js)
uniform sampler2D uPaveD, uKInfo; uniform vec4 uKBox; uniform vec2 uKH; uniform float uKOn, uPaveGain;
${FOG_GLSL}
varying vec3 vCol; varying float vSize; varying float vSharp;
vec3 octDec(vec2 e){ e = e * 2.0 - 1.0; vec3 n = vec3(e, 1.0 - abs(e.x) - abs(e.y)); if (n.z < 0.0) n.xy = (1.0 - abs(n.yx)) * sign(n.xy); return normalize(n); }
vec3 srgb2lin(vec3 c){ return mix(c / 12.92, pow((c + 0.055) / 1.055, vec3(2.4)), step(0.04045, c)); }
float bit(float b, float k){ return mod(floor(b / exp2(k)), 2.0); }
// Himmelslicht auf senkrechten Flächen: zur Sonne hin heller (Aureole), abgewandt dunkler/kühler
float skyDirK(vec3 n){ vec2 a = n.xz, b = uSunDir.xz; float la = length(a), lb = length(b);
  if (la < 1e-3 || lb < 1e-3) return 1.0; return clamp(0.85 + 0.6 * dot(a / la, b / lb) * min(lb * 1.4, 1.0), 0.3, 1.5); }
void cull(){ gl_Position = vec4(2.0, 2.0, 2.0, 1.0); gl_PointSize = 0.0; }
void main(){
  vec3 wp = uOrigin + pos.xyz * 32767.0 * uQuant;
  // früh aussortieren (Rang gegen Dichte-Anteil), bevor teure Arbeit anfällt
  float dc0 = length(uCam - wp);
  float rank = (uOff + float(gl_VertexID) + 0.5) / uN;
  float f = dc0 < uNearFull ? 1.0 : min(1.0, pow(uSpacing * uPx / (uKpx * (1.0 + dc0 / uKfar) * dc0), 2.0));
  f *= 1.0 - smoothstep(uEnd * 0.9, uEnd, dc0);
  if (rank > f || (uDup > 0.5 && dc0 > uDupR)) { cull(); return; }
  float flags = col.a * 255.0;
  bool two = mod(flags, 2.0) >= 1.0;
  bool emis = mod(floor(flags / 2.0), 2.0) >= 1.0;
  bool glass = mod(floor(flags / 4.0), 2.0) >= 1.0;
  bool fine = mod(floor(flags / 8.0), 2.0) >= 1.0;
  if (fine && all(greaterThan(wp, uHideMin)) && all(lessThan(wp, uHideMax))) { cull(); return; }   // Kiosk: dort zeichnen echte Splats
  vec3 n = octDec(oct);
  if (uDup > 0.5) {
    float hd = fract(sin((uOff + float(gl_VertexID)) * 78.233 + uDup * 19.19) * 43758.5453);
    float hd2 = fract(hd * 57.13 + uDup * 0.37);
    vec3 t1 = normalize(abs(n.y) < 0.9 ? cross(n, vec3(0.0, 1.0, 0.0)) : cross(n, vec3(1.0, 0.0, 0.0)));
    vec3 t2 = cross(n, t1);
    wp += (t1 * (hd - 0.5) + t2 * (hd2 - 0.5)) * (fine ? 0.012 : uSpacing) * 0.9;
  }
  vec3 V = uCam - wp; float dc = length(V); V /= max(dc, 1e-4);
  if (dc < (fine ? 0.7 : 0.45)) { cull(); return; }   // nichts direkt vor der Linse (riesige Scheiben)
  // Nahbereich: Punkte, die auf (oder hinter) einer Nah-Fläche liegen, verwerfen – die Fläche zeigt sie schon.
  // Freistehendes ohne Mesh (Bäume, Pflanzen) liegt deutlich davor und bleibt; eigene Scans (fein) bleiben immer.
  // Baumkronen-Kreise: dort stehen jetzt Baum-Meshes (js/nahbereich.js loadTrees) -> alte Punkt-Bäume weg (im Mesh-Umkreis)
  if (uTreeOn > 0.5 && !fine && dc < 340.0) { vec2 tuv = (wp.xz - uTreeG.xy) / (uTreeG.z * 1024.0); if (tuv.x > 0.0 && tuv.y > 0.0 && tuv.x < 1.0 && tuv.y < 1.0 && texture2D(uTreeMask, tuv).r > 0.5) { cull(); return; } }
  if (uNahOn > 0.5 && !fine) {
    vec4 cp = projectionMatrix * viewMatrix * vec4(wp, 1.0);
    if (cp.w > 0.05) {
      vec2 suv = cp.xy / cp.w * 0.5 + 0.5;
      if (suv.x > 0.0 && suv.y > 0.0 && suv.x < 1.0 && suv.y < 1.0) {
        float zs = texture2D(uNahD, suv).r;
        if (cp.w > zs - (0.06 + 0.006 * cp.w)) { cull(); return; }
      }
    }
  }
  if (two && dot(n, V) < 0.0) n = -n;
  if (!two && uCull > 0.5 && dot(n, V) < -0.08) { cull(); return; }
  // ---- Albedo aus der gebackenen Farbe zurückrechnen (bl_light.shade: out = x / (1 + 0.35 x), x = Albedo * Licht)
  vec3 o = min(srgb2lin(col.rgb), vec3(0.735));
  vec3 x = o / (1.0 - 0.35 * o);
  float up = n.y * 0.5 + 0.5;
  float skyv = 0.85, ao = 0.85, sv = 1.0; vec3 alb; bool indoor = false;
  float smap = shadowAt(wp, n);
  if (uHasLk > 0.5) {
    float b0 = floor(lk.x * 255.0 + 0.5), b1 = floor(lk.y * 255.0 + 0.5);
    skyv = floor(b0 / 16.0) / 15.0; ao = floor(mod(b0, 16.0) / 2.0) / 7.0; float sunB = mod(b0, 2.0);
    float ndlB = dot(n, uBakedSun); ndlB = two ? abs(ndlB) : max(ndlB, 0.0);
    vec3 lb = uBakedSkyCol * (skyv * (0.55 + 0.45 * up) * (0.35 + 0.65 * ao)) + uBakedSunCol * (sunB * ndlB * (0.55 + 0.45 * ao)) + uBakedBounce * ao;
    alb = x / max(lb, vec3(0.025));
    indoor = lb.g < 0.09;
    float k0 = uSunK, k1 = min(uSunK + 1.0, 7.0);
    sv = mix(bit(b1, k0), bit(b1, k1), uSunW);
    if (smap >= 0.0) sv = smap * mix(0.75 + 0.25 * sv, 1.0, step(0.5, ao));   // Schattenkarte; gebackene Bits nur als leichte Kontaktschatten
  } else {
    alb = x / 0.95;
    if (smap >= 0.0) sv = smap;
  }
  sv *= figShadow(wp);
  if (emis) alb = o / 1.15 * (fine ? 1.0 : 0.85);
  // Kröpcke: Plattenstruktur (Poly Haven granite_tile) als Helligkeitsmuster über der Scanfarbe der Bodenpunkte
  if (uKOn > 0.5 && n.y > 0.75 && !fine && dc < 60.0) {
    vec2 kuv = vec2((wp.x - uKBox.x) / (uKBox.z - uKBox.x), 1.0 - (wp.z - uKBox.y) / (uKBox.w - uKBox.y));
    if (kuv.x > 0.0 && kuv.x < 1.0 && kuv.y > 0.0 && kuv.y < 1.0) {
      vec4 inf = texture2D(uKInfo, kuv);
      float hOK = inf.b * (1.0 - inf.g) * (1.0 - smoothstep(0.35, 1.2, abs(wp.y - mix(uKH.x, uKH.y, inf.r))));
      float edgeK = smoothstep(0.0, 0.08, min(min(kuv.x, 1.0 - kuv.x), min(kuv.y, 1.0 - kuv.y)));
      vec3 dP = texture2D(uPaveD, wp.xz / 2.3).rgb * uPaveGain / 0.30;
      alb *= mix(vec3(1.0), clamp(dP, 0.35, 1.6), 0.75 * hOK * edgeK * (1.0 - smoothstep(30.0, 60.0, dc)));
    }
  }
  alb = clamp(alb, 0.025, 0.92);
  // ---- Neu beleuchten
  float wetUp = uWet * smoothstep(0.55, 0.92, n.y);
  alb *= 1.0 - uWet * (0.4 + 0.25 * smoothstep(0.55, 0.92, n.y));
  float ndl = dot(n, uSunDir); ndl = two ? abs(ndl) * 0.8 : max(ndl, 0.0);
  vec3 E = uSunCol * (sv * ndl * (0.55 + 0.45 * ao))
         + mix(uSkySide * skyDirK(n), uSkyUp, up) * (skyv * (0.35 + 0.65 * ao))
         + uBounce * ao * (1.0 - 0.6 * up);
  vec3 c = alb * E * 0.3183;
  vec3 R = reflect(-V, n);
  vec3 skyR = mix(uSkyHor, uSkyZen, clamp(R.y, 0.0, 1.0)) * (0.25 + 0.75 * skyv);
  float fres = 0.04 + 0.96 * pow(1.0 - max(dot(n, V), 0.0), 5.0);
  if (wetUp > 0.0) {
    c += wetUp * (fres * 0.6 + 0.03) * skyR;
    c += wetUp * uSunCol * sv * pow(max(dot(R, uSunDir), 0.0), 120.0) * 4.0;
  }
  if (glass) {
    // Glas spiegelt Himmel/Umgebung (die Albedo ist dunkel gebacken): Grundspiegelung + Fresnel + Sonnenglanz
    vec3 envR = R.y > 0.0 ? skyR : mix(uBounce * 0.25, skyR, 0.35);
    c = mix(c, envR * (0.3 + 0.7 * fres) + uSunCol * sv * pow(max(dot(R, uSunDir), 0.0), 300.0) * 6.0, 0.75);
    // nachts: zufällige Fenster (1,4-m-Raster) innen beleuchtet, warm bis kaltweiß
    if (uNight > 0.01) {
      vec3 cell = floor(wp / vec3(1.4, 1.6, 1.4) + n * 0.3);
      float hw = fract(sin(dot(cell, vec3(12.9898, 78.233, 37.719))) * 43758.5453);
      if (hw < 0.32) c += mix(vec3(1.0, 0.62, 0.32), vec3(0.85, 0.85, 0.8), step(0.24, hw)) * uNight * uWinK * (0.4 + 1.6 * fract(hw * 37.0));
    }
  }
  if (uLampK > 0.0) {
    vec2 luv = (wp.xz - uLampC.xy) / (2.0 * uLampC.z) + 0.5;
    if (luv.x > 0.0 && luv.x < 1.0 && luv.y > 0.0 && luv.y < 1.0) {
      vec3 Ll = min(texture2D(uLampTex, luv).rgb, vec3(2.5));
      float hgt = (1.0 - smoothstep(uCamY + 3.0, uCamY + 8.0, wp.y));
      c += alb * Ll * uLampK * hgt * (0.35 + 0.65 * up) * (0.5 + 0.5 * ao);
    }
  }
  if (indoor) c = x * uIndoor;
  // "leuchtend" markierte Punkte: feine Scans = Fotofarbe; Modell-Flächen werden normal beleuchtet (viele Exporte haben
  // Emission auf ganzen Fassaden) – nur sehr helle, fast weiße Punkte (Leuchten, Schilder) glühen nachts
  if (emis && fine) c = alb * mix(1.35, 1.6, uNight);

  // ---- Luftperspektive
  vec3 dir = -V;
  vec4 ap = aerial(dir, dc);
  c = c * ap.a + ap.rgb;
  float fade = smoothstep(uEnd * 0.6, uEnd * 0.98, dc);
  if (fade > 0.0) c = mix(c, skyAt(dir), fade);
  if (uScanOn > 0.5) {
    float ds = length(wp - uScanO);
    float ring = exp(-pow((ds - uScanR) / 1.3, 2.0)) * (uScanR < ${SCAN_MAX.toFixed(1)} ? 1.0 : 0.0);
    c += vec3(0.35, 0.75, 1.25) * ring * uRingK;
  }
  if (uDbg > 0.5) c = uDbg < 1.5 ? alb : uDbg < 2.5 ? vec3(sv) : uDbg < 3.5 ? vec3(skyv, ao, 0.0) : x;   // Fehlersuche: __game.pc.au.uDbg
  vCol = c; vSharp = 1.0 - 0.9 * smoothstep(30.0, 320.0, dc);
  vec4 mv = viewMatrix * vec4(wp, 1.0);
  gl_Position = projectionMatrix * mv;
  float fe = min(f, uFmax);
  float dupF = dc < uDupR ? mix(uDupN, 1.0, smoothstep(uDupR * 0.7, uDupR, dc)) : 1.0;
  float sp = uSpacing / sqrt(max(fe * dupF, 1e-5));
  sp = min(sp, max(0.012, dc * 0.011));   // Weltgröße wächst nur langsam mit dem Abstand: kleine Scheiben überall, Lücken schließt der Sichtbarkeits-Durchgang   // nah: höchstens ~4-cm-Scheiben (Lücken füllt end()), sonst Kleckse vor der Kamera
  float edge = clamp((f - rank) / (0.15 * f + 1e-5), 0.0, 1.0);
  float px = uSizeK * sp * uPx / max(-mv.z, 0.05) * (0.55 + 0.45 * edge);
  if (fine) px = min(0.016 * uPx / max(-mv.z, 0.05) * (0.55 + 0.45 * edge), 9.0);   // feine Scans: eigene Weltgröße
  gl_PointSize = clamp(px, 1.0, uMaxPx);
  vSize = gl_PointSize;
}`;

const OCC_VERT = /* glsl */`
varying vec3 vW;
void main(){ vec4 w = modelMatrix * vec4(position, 1.0); vW = w.xyz; vec4 mv = viewMatrix * w;
  float dz = max(0.22, -mv.z * 0.008); mv.xyz += normalize(mv.xyz) * dz; gl_Position = projectionMatrix * mv; }`;
const OCC_FRAG = /* glsl */`
uniform vec3 uCam, uSkyUp, uSkySide, uBounce;
uniform sampler2D uKAO, uKInfo, uPaveD, uPaveN, uPaveR, uAsphD, uAsphN;
uniform vec4 uKBox; uniform vec2 uKH; uniform vec3 uKTint;
uniform float uKOn, uPaveGain, uAsphGain, uWet, uNahOn;
${FOG_GLSL}
${SHADOW_GLSL}
varying vec3 vW;
// OpenGL-Normal-Map auf horizontaler Fläche (u = +X, v = +Z, flipY) -> Weltnormale
vec3 kNrm(sampler2D t, vec2 uv){ vec3 m = texture2D(t, uv).xyz * 2.0 - 1.0; return vec3(m.x, m.z, m.y); }
void main(){
  vec3 n = normalize(cross(dFdx(vW), dFdy(vW))); vec3 V = uCam - vW; float d = length(V); V /= max(d, 1e-3);
  if (uNahOn > 0.5 && d < 450.0) discard;   // dort zeichnen die echten Flächen (js/nahbereich.js); sonst verdecken Kollisionskästen vertiefte Fenster
  if (dot(n, V) < 0.0) n = -n;
  float up = n.y * 0.5 + 0.5;
  vec3 alb = mix(vec3(0.30, 0.28, 0.25), vec3(0.34, 0.33, 0.31), up);
  float sh = shadowAt(vW, n); sh = (sh < 0.0 ? 0.4 : sh) * figShadow(vW);

  // ---- Kröpcke: Cycles-Himmelssicht + Poly-Haven-Belag ------------------------------------------------
  vec3 ns = n; float skyAO = 1.0, gloss = 0.0;
  vec2 kuv = vec2((vW.x - uKBox.x) / (uKBox.z - uKBox.x), 1.0 - (vW.z - uKBox.y) / (uKBox.w - uKBox.y));
  float kEdge = uKOn * smoothstep(0.0, 0.08, min(min(kuv.x, 1.0 - kuv.x), min(kuv.y, 1.0 - kuv.y)));   // ~13 m weicher Rand
  if (kEdge > 0.0) {
    vec4 inf = texture2D(uKInfo, kuv);
    float hy = mix(uKH.x, uKH.y, inf.r);
    float hOK = inf.b * (1.0 - smoothstep(0.35, 1.2, abs(vW.y - hy)));      // nur die von oben gesehene Fläche (nicht Passerelle-Decke/Untergeschoss)
    skyAO = mix(1.0, texture2D(uKAO, kuv).r, kEdge * hOK);
    float kFlat = smoothstep(0.7, 0.9, n.y) * kEdge * (1.0 - smoothstep(3.0, 5.0, vW.y));   // Boden, Stufen, Grube – keine Dächer
    if (kFlat > 0.0) {
      vec2 p = vW.xz;
      float asph = inf.g * hOK;
      vec2 uvP = p / 2.3, uvA = p / 3.0;
      vec3 dP = texture2D(uPaveD, uvP).rgb * uPaveGain;
      float macro = dot(texture2D(uPaveD, p * 0.043 + 0.37).rgb, vec3(0.3333)) * uPaveGain / 0.30;   // großflächige Variation gegen Kachelmuster
      dP *= mix(1.0, macro, 0.35);
      vec3 dA = texture2D(uAsphD, uvA).rgb * uAsphGain;
      vec3 tAlb = mix(dP, dA, asph) * uKTint;
      alb = mix(alb, tAlb, kFlat);
      vec3 nt = normalize(mix(kNrm(uPaveN, uvP), kNrm(uAsphN, uvA), asph));
      float nk = kFlat * (1.0 - smoothstep(25.0, 90.0, d));                   // Relief in der Ferne ausblenden (Flimmern)
      ns = normalize(mix(n, nt, nk));
      float rough = mix(texture2D(uPaveR, uvP).r, 0.9, asph);
      rough *= 1.0 - 0.6 * uWet;
      gloss = kFlat * (1.0 - rough);
    }
  }
  // ---------------------------------------------------------------------------------------------------------

  vec3 E = uSunCol * max(dot(ns, uSunDir), 0.0) * sh * 0.8
         + mix(uSkySide, uSkyUp, up) * 0.7 * skyAO
         + uBounce * (1.0 - 0.6 * up) * mix(1.0, skyAO, 0.6);
  vec3 c = alb * E * 0.3183;
  // matter Glanz der Platten (Sonne, Blinn-Phong); bei Nässe stärker
  vec3 H = normalize(uSunDir + V);
  c += uSunCol * sh * gloss * (0.03 + 0.1 * uWet) * pow(max(dot(ns, H), 0.0), mix(12.0, 90.0, gloss)) * max(dot(ns, uSunDir), 0.0);
  vec4 ap = aerial(-V, d); c = c * ap.a + ap.rgb;
  c = mix(c, skyAt(-V), smoothstep(700.0, 1700.0, d));
  gl_FragColor = vec4(c, 3.0 + 1.0 - 0.9 * smoothstep(30.0, 320.0, d));   // 3+: Lücke zwischen Punkten (Füll-Durchgang)
}`;

const FRAG = /* glsl */`
varying vec3 vCol; varying float vSize; varying float vSharp;
void main(){
  vec2 q = gl_PointCoord * 2.0 - 1.0; float r2 = dot(q, q);
  if (vSize > 2.2 && r2 > 1.0) discard;
  gl_FragColor = vec4(vCol * (1.0 - 0.04 * r2), vSharp);
}`;

// Höhenraster -> Verdecker-Mesh (nur um den Kröpcke), 3 cm unter dem echten Boden gegen Z-Fighting mit collision_ground
export function hfOccluder(hf, minX = -160, minZ = -160, maxX = 160, maxZ = 160) {
  const r = hf.res;
  const i0 = Math.max(0, Math.floor((minX - hf.x0) / r)), i1 = Math.min(hf.w - 1, Math.ceil((maxX - hf.x0) / r));
  const k0 = Math.max(0, Math.floor((minZ - hf.z0) / r)), k1 = Math.min(hf.h - 1, Math.ceil((maxZ - hf.z0) / r));
  const nx = i1 - i0 + 1, nz = k1 - k0 + 1, pos = new Float32Array(nx * nz * 3);
  for (let k = 0; k < nz; k++) for (let i = 0; i < nx; i++) {
    let y = hf.data[(k0 + k) * hf.w + (i0 + i)]; if (!Number.isFinite(y)) y = 0;
    const o = (k * nx + i) * 3; pos[o] = hf.x0 + (i0 + i) * r; pos[o + 1] = y - 0.03; pos[o + 2] = hf.z0 + (k0 + k) * r;
  }
  const idx = new Uint32Array((nx - 1) * (nz - 1) * 6); let n = 0;
  for (let k = 0; k < nz - 1; k++) for (let i = 0; i < nx - 1; i++) {
    const a = k * nx + i, b = a + 1, c = a + nx, d = c + 1;      // CCW von oben (+Y)
    idx[n++] = a; idx[n++] = c; idx[n++] = b; idx[n++] = b; idx[n++] = c; idx[n++] = d;
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setIndex(new THREE.BufferAttribute(idx, 1));
  g.computeBoundingSphere();
  return { name: 'heightfield_kroepcke', bvh: { geometry: g } };   // Form wie ein Collider-Eintrag für setOccluders
}
// main.js (POINTS/atmo): pc.setOccluders(world.hf ? [...world.colliders, hfOccluder(world.hf)] : world.colliders, occMat);

// ---------------------------------------------------------------- Punktwolke mit eigener Beleuchtung und Fern-LOD
export class AtmoCloud extends PointCloud {
  constructor(scene, renderer, camera, base) {
    super(scene, renderer, camera, base);
    this.lkOK = false; this.suns = null;
    PC.dup = 3;                              // Verdichtung nur im Nahbereich (dupR) -> kleinere Scheiben vor der Figur, kaum Kosten
    const v3 = () => ({ value: new THREE.Vector3() });
    this.au = {
      uCam: this.u.uCam, uPx: this.u.uPx, uDup: this.u.uDup, uCull: this.u.uCull,
      uScanO: this.u.uScanO, uScanR: this.u.uScanR, uScanOn: this.u.uScanOn, uRingK: { value: 1 },
      uDupN: { value: 1 }, uDupR: { value: ATMO.dupR }, uKpx: { value: ATMO.kpx }, uKfar: { value: 600 }, uSizeK: { value: ATMO.sizeK }, uMaxPx: { value: ATMO.maxPx },
      uNearFull: { value: ATMO.nearFull }, uEnd: { value: ATMO.end },
      uSkyUp: v3(), uSkySide: v3(), uBounce: v3(), uSkyZen: v3(), uSkyHor: v3(),
      uBakedSun: { value: new THREE.Vector3(-0.45, 0.8, 0.38).normalize() }, uBakedSunCol: { value: new THREE.Vector3(1.55, 1.395, 1.178) },
      uBakedSkyCol: { value: new THREE.Vector3(0.496, 0.576, 0.72) }, uBakedBounce: { value: new THREE.Vector3(0.05, 0.045, 0.04) },
      uSunK: { value: 0 }, uSunW: { value: 0 }, uWet: { value: 0 }, uIndoor: { value: 1 }, uNight: { value: 0 }, uWinK: { value: 0.05 }, uDbg: { value: 0 }, uSkyTex: { value: null }, uLampK: { value: 0 }, uLampTex: { value: null }, uLampC: { value: new THREE.Vector3(0, 0, 100) },
      uFogAmb: v3(), uSunDir: { value: new THREE.Vector3(0, 1, 0) }, uSunCol: v3(), uFogD: { value: 0.001 }, uFogH: { value: 80 },
      uHaze: { value: 0.0002 }, uSunFog: { value: 1 }, uCamY: { value: 0 },
      uShTex0: { value: null }, uShTex1: { value: null }, uShM0: { value: new THREE.Matrix4() }, uShM1: { value: new THREE.Matrix4() },
      uShOn: { value: 0 }, uShT0: { value: 1 / 2048 }, uShT1: { value: 1 / 2048 }, uShB0: { value: 0 }, uShB1: { value: 0 },
      uHideMin: { value: new THREE.Vector3(1e9, 1e9, 1e9) }, uHideMax: { value: new THREE.Vector3(-1e9, -1e9, -1e9) },
      uFigTex: { value: null }, uFigM: { value: new THREE.Matrix4() }, uFigOn: { value: 0 }, uFigR: { value: 0.006 },
    };
    this.reloadQ = [];
    // Kröpcke-Boden: Poly-Haven-Platten/Asphalt + Cycles-Himmelssicht (pipeline/kroepcke_cycles)
    const TL = new THREE.TextureLoader(), TX = 'assets/textures/';
    const aniso = Math.min(8, renderer?.capabilities?.getMaxAnisotropy?.() || 4);
    const rep = (url, srgb) => { const t = TL.load(TX + url); t.wrapS = t.wrapT = THREE.RepeatWrapping;
      t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.anisotropy = aniso; return t; };
    const map = (url, mips) => { const t = TL.load(TX + url); t.wrapS = t.wrapT = THREE.ClampToEdgeWrapping;
      t.colorSpace = THREE.NoColorSpace; t.generateMipmaps = mips; t.minFilter = mips ? THREE.LinearMipmapLinearFilter : THREE.LinearFilter; return t; };
    Object.assign(this.au, {
      uKOn: { value: 0 },
      uKBox: { value: new THREE.Vector4(-80, -80, 80, 80) },     // minX, minZ, maxX, maxZ (aus kroepcke_ao.json)
      uKH: { value: new THREE.Vector2(-12, 36) },                // heightY0, heightY1
      uKAO: { value: map('kroepcke_ao.png', true) },
      uKInfo: { value: map('kroepcke_ao_info.png', false) },     // keine Mipmaps: Höhen nicht über Kanten mitteln
      uPaveD: { value: rep('polyhaven/granite_tile/granite_tile_diff_1k.jpg', true) },
      uPaveN: { value: rep('polyhaven/granite_tile/granite_tile_nor_gl_1k.jpg', false) },
      uPaveR: { value: rep('polyhaven/granite_tile/granite_tile_rough_1k.jpg', false) },
      uAsphD: { value: rep('polyhaven/asphalt_02/asphalt_02_diff_1k.jpg', true) },
      uAsphN: { value: rep('polyhaven/asphalt_02/asphalt_02_nor_gl_1k.jpg', false) },
      uPaveGain: { value: 0.30 / 0.077 },   // Mittel granite_tile 0,077 lin -> ~0,30 (Helligkeit der gebackenen Bodenpunkte)
      uAsphGain: { value: 0.22 / 0.110 },   // Mittel asphalt_02 0,110 lin -> ~0,22
      uKTint: { value: new THREE.Vector3(0.96, 0.99, 1.04) },     // leicht kühles Grau wie die Punktfarben am Platz
    });
    fetch(TX + 'kroepcke_ao.json').then((r) => r.json()).then((j) => {
      this.au.uKBox.value.set(j.minX, j.minZ, j.maxX, j.maxZ); this.au.uKH.value.set(j.heightY0, j.heightY1); this.au.uKOn.value = 1;
    }).catch((e) => console.warn('Kröpcke-AO fehlt', e));

    this.lamps = new Map(); this.lampsDirty = false;
  }

  async init() {
    // Flächen-Modus (js/nahbereich.js): keine Punktwolke laden/zeichnen – nur Uniform-Drehscheibe, Verdecker, Scanwelle
    if (this.noPoints) { this.idx = { tiles: [], total: 0 }; this.quant = new THREE.Vector3(1, 1, 1); this.ready = true; this.group.visible = false; return this.idx; }
    const idx = await super.init();
    try {
      const r = await fetch(this.base + 'kanaele.json', { cache: 'no-cache' });
      if (r.ok) {
        const k = await r.json();
        this.suns = k.suns;
        this.lkOK = k.total === idx.total;
        if (k.bakedSun) this.au.uBakedSun.value.fromArray(k.bakedSun).normalize();
        if (k.sunCol) this.au.uBakedSunCol.value.fromArray(k.sunCol);
        if (k.skyCol) this.au.uBakedSkyCol.value.fromArray(k.skyCol);
        if (k.bounce) this.au.uBakedBounce.value.fromArray(k.bounce);
        if (!this.lkOK) console.warn('Atmosphäre: Licht-Kanäle passen nicht zur Punktwolke (bl_kanaele.py neu laufen lassen) – Näherung');
      }
    } catch (e) { console.warn('Atmosphäre: keine Licht-Kanäle', e); }
    return idx;
  }

  // Verdecker: ohne Fenster/Öffnungen/Kleinteile (kosten auf schwachen GPUs viel, bringen bei großen Scheiben wenig)
  // Zusätzlich schreiben die Verdecker eine neutrale, gleich beleuchtete Flächenfarbe (mit Luftperspektive): Lücken zwischen
  // den Scheiben zeigen dann eine plausible Wand statt Himmel.
  setOccluders(colliders) {
    const a = this.au;
    const mat = new THREE.ShaderMaterial({ vertexShader: OCC_VERT, fragmentShader: OCC_FRAG, side: THREE.FrontSide, toneMapped: false,
      uniforms: { uCam: a.uCam, uSkyUp: a.uSkyUp, uSkySide: a.uSkySide, uBounce: a.uBounce, uFogAmb: a.uFogAmb, uSunDir: a.uSunDir, uSunCol: a.uSunCol,
        uFogD: a.uFogD, uFogH: a.uFogH, uHaze: a.uHaze, uSunFog: a.uSunFog, uCamY: a.uCamY,
        uShTex0: a.uShTex0, uShTex1: a.uShTex1, uShM0: a.uShM0, uShM1: a.uShM1, uShOn: a.uShOn, uShT0: a.uShT0, uShT1: a.uShT1, uShB0: a.uShB0, uShB1: a.uShB1, uSkyTex: a.uSkyTex,
        uFigTex: a.uFigTex, uFigM: a.uFigM, uFigOn: a.uFigOn, uFigR: a.uFigR,
        uKOn: a.uKOn, uKBox: a.uKBox, uKH: a.uKH, uKAO: a.uKAO, uKInfo: a.uKInfo,
uPaveD: a.uPaveD, uPaveN: a.uPaveN, uPaveR: a.uPaveR, uAsphD: a.uAsphD, uAsphN: a.uAsphN,
uPaveGain: a.uPaveGain, uAsphGain: a.uAsphGain, uKTint: a.uKTint, uWet: a.uWet, uNahOn: a.uNahOn || { value: 0 } } });
    super.setOccluders(colliders.filter((c) => !/windows|openings|_win|kroepcke_uhr|opernhaus/i.test(c.name)), mat);
  }

  // Anteil, der in Abstand d gezeichnet wird (wie im Shader)
  fdens(d, spacing) {
    const a = this.au; if (d < a.uNearFull.value) return 1;
    const f = Math.min(1, Math.pow(spacing * a.uPx.value / (a.uKpx.value * (1 + d / a.uKfar.value) * Math.max(d, 0.01)), 2));
    return f * (1 - THREE.MathUtils.smoothstep(d, a.uEnd.value * 0.9, a.uEnd.value));
  }

  _mat(tile, uOff, uN, hasLk) {
    return new THREE.ShaderMaterial({
      vertexShader: VERT, fragmentShader: FRAG, toneMapped: false,
      uniforms: { ...this.au, uOrigin: { value: tile.uOrigin }, uQuant: { value: this.quant }, uOff: { value: uOff }, uN: { value: uN },
        uSpacing: { value: tile.spacing }, uFmax: { value: 1 }, uHasLk: { value: hasLk ? 1 : 0 } },
    });
  }

  _load(tile, which) {
    if ((tile.parts[which] && !(which === 'a' && tile._reloadA)) || tile['_ld' + which]) return;
    tile['_ld' + which] = true; this.loading++;
    const n = which === 'a' ? tile.na : tile.n - tile.na;
    const url = `${this.base}t_${tile.i}_${tile.j}_${which}`;
    const pb = fetch(url + '.bin').then((r) => r.ok ? r.arrayBuffer() : Promise.reject(r.status));
    const pl = this.lkOK ? fetch(url + '.lk').then((r) => r.ok ? r.arrayBuffer() : null).catch(() => null) : Promise.resolve(null);
    Promise.all([pb, pl]).then(([buf, lk]) => { if (tile.want[which]) this._makePart(tile, which, buf, lk && lk.byteLength === n * 2 ? lk : null); })
      .catch(() => { tile['_fail' + which] = true; }).finally(() => { this.loading--; tile['_ld' + which] = false; this._dirty = true; });
  }

  // grobe Stufe: je Kachel neu gemischt (Rang innerhalb der Zelle -> kachelweit), nur das nötige Präfix wird behalten
  _makePart(tile, which, buf, lkBuf) {
    const n = which === 'a' ? tile.na : tile.n - tile.na;
    const POS = new Int16Array(buf, 0, n * 3), COL = new Uint8Array(buf, n * 6, n * 4), OCT = new Uint8Array(buf, n * 10, n * 2);
    const LK = lkBuf ? new Uint8Array(lkBuf) : null;
    if (!tile['_lamp' + which]) {           // leuchtende Punkte (ohne feine Scans) -> Lampen-Orte für das Nachtlicht
      tile['_lamp' + which] = true; const q = this.quant;
      for (let k = 0; k < n; k++) {
        const fl = COL[k * 4 + 3]; if ((fl & 2) === 0 || (fl & 8)) continue;
        if (COL[k * 4] + COL[k * 4 + 1] + COL[k * 4 + 2] < 570) continue;           // nur helle Leuchtenfarben
        const x = POS[k * 3] * q.x + tile.cx, y = POS[k * 3 + 1] * q.y, z = POS[k * 3 + 2] * q.z + tile.cz;
        const key = Math.floor(x / 2.5) + ',' + Math.floor(z / 2.5);
        const L = this.lamps.get(key) || { x: 0, y: 0, z: 0, n: 0, r: 0, g: 0, b: 0 };
        L.x += x; L.y += y; L.z += z; L.n++; L.r += COL[k * 4]; L.g += COL[k * 4 + 1]; L.b += COL[k * 4 + 2];
        this.lamps.set(key, L);
      }
      this.lampsDirty = true;
    }
    const mk = (g, m, name) => { const o = new THREE.Points(g, m); o.layers.set(3); o.matrixAutoUpdate = false; o.visible = false; o.name = name; this.group.add(o); return o; };
    if (which === 'a') {
      if (tile.parts.a) this._unload(tile, 'a');      // größeres Präfix ersetzt das alte erst, wenn es da ist (kein Loch)
      tile._reloadA = false;
      const key = new Float32Array(n); let s = 0;
      for (const c of tile.cellList) { const tot = c.na + c.nb; for (let i = 0; i < c.na; i++) key[s + i] = (i + 0.5) / tot; s += c.na; }
      const ord = new Uint32Array(n); for (let i = 0; i < n; i++) ord[i] = i;
      ord.sort((p, q) => key[p] - key[q]);
      const cap = Math.min(n, Math.max(64, tile._capWant || n));
      // Int16x4 statt x3 und normierte Bytes: auf D3D/ANGLE (Intel) sonst teure Format-Umwandlung je Vertex
      const P = new Int16Array(cap * 4), C = new Uint8Array(cap * 4), O = new Uint8Array(cap * 2), L = LK ? new Uint8Array(cap * 2) : null;
      for (let j = 0; j < cap; j++) {
        const i = ord[j];
        P[j * 4] = POS[i * 3]; P[j * 4 + 1] = POS[i * 3 + 1]; P[j * 4 + 2] = POS[i * 3 + 2];
        C[j * 4] = COL[i * 4]; C[j * 4 + 1] = COL[i * 4 + 1]; C[j * 4 + 2] = COL[i * 4 + 2]; C[j * 4 + 3] = COL[i * 4 + 3];
        O[j * 2] = OCT[i * 2]; O[j * 2 + 1] = OCT[i * 2 + 1];
        if (L) { L[j * 2] = LK[i * 2]; L[j * 2 + 1] = LK[i * 2 + 1]; }
      }
      const g = new THREE.BufferGeometry();
      g.setAttribute('pos', new THREE.BufferAttribute(P, 4, true));     // SNORM: direkt als Float lesbar
      g.setAttribute('col', new THREE.BufferAttribute(C, 4, true));
      g.setAttribute('oct', new THREE.BufferAttribute(O, 2, true));
      if (L) g.setAttribute('lk', new THREE.BufferAttribute(L, 2, true));
      g.setDrawRange(0, 0); g.boundingBox = tile.box; g.boundingSphere = tile.box.getBoundingSphere(new THREE.Sphere());
      const whole = mk(g, this._mat(tile, 0, tile.n, !!L), `pa_${tile.i}_${tile.j}`);
      tile.parts.a = { objs: [], n: cap, whole, cap, full: cap >= n };
      this.loadedPts += cap;
      this.warmQ.push(whole);
      return;
    }
    const objs = []; let start = 0;
    for (const c of tile.cellList) {
      const cnt = c.nb;
      if (cnt > 0) {
        const g = new THREE.BufferGeometry();
        const P4 = new Int16Array(cnt * 4);
        for (let j = 0, o3 = start * 3; j < cnt; j++, o3 += 3) { P4[j * 4] = POS[o3]; P4[j * 4 + 1] = POS[o3 + 1]; P4[j * 4 + 2] = POS[o3 + 2]; }
        g.setAttribute('pos', new THREE.BufferAttribute(P4, 4, true));
        g.setAttribute('col', new THREE.BufferAttribute(COL.subarray(start * 4, (start + cnt) * 4), 4, true));
        g.setAttribute('oct', new THREE.BufferAttribute(OCT.subarray(start * 2, (start + cnt) * 2), 2, true));
        if (LK) g.setAttribute('lk', new THREE.BufferAttribute(LK.subarray(start * 2, (start + cnt) * 2), 2, true));
        g.setDrawRange(0, 0); g.boundingBox = c.box; g.boundingSphere = c.sphere;
        const o = mk(g, this._mat(tile, c.na, c.na + c.nb, !!LK), `pb_${tile.i}_${tile.j}_${c.k}`);
        objs.push({ obj: o, cell: c, start, n: cnt });
      }
      start += cnt;
    }
    tile.parts.b = { objs, n, whole: null };
    for (const o of objs) this.warmQ.push(o.obj);
    this.loadedPts += n;
  }

  update(dt, playerPos, camera, renderer) {
    if (!this.ready) return;
    const u = this.u, a = this.au;
    camera.updateMatrixWorld();
    const cam = u.uCam.value.setFromMatrixPosition(camera.matrixWorld);
    u.uPlayer.value.copy(playerPos); a.uCamY.value = cam.y;
    u.uPx.value = renderer.domElement.height / (2 * Math.tan(THREE.MathUtils.degToRad(camera.fov) / 2));
    a.uDupN.value = Math.max(1, PC.dup);
    this._autoDetail();
    if (this.scanT >= 0) {
      this.scanT += dt;
      u.uScanAge.value = this.scanT; u.uScanR.value = Math.min(this.scanT * SCAN_SPEED, SCAN_MAX + 2); u.uScanOn.value = 1;
      if (this.scanT > 3.6) { this.scanT = -1; u.uScanOn.value = 0; }
    }
    const mv = Math.hypot(cam.x - (this._lcx ?? 1e9), cam.z - (this._lcz ?? 1e9), cam.y - (this._lcy ?? 0));
    if (!this._dirty && mv < 0.4 && this._lpx === u.uPx.value && ++this._skip < 20) {
      for (let k = 0; k < 6 && this.warmQ.length; k++) this._warm(this.warmQ.shift());
      return;
    }
    this._skip = 0; this._lcx = cam.x; this._lcz = cam.z; this._lcy = cam.y; this._dirty = false; this._lpx = u.uPx.value;
    const cand = []; let drawn = 0;
    const far = this.farVis || (this.farVis = []); far.length = 0;
    const end = a.uEnd.value, dupR = a.uDupR.value;
    for (const t of this.tiles) {
      const b = t.box;
      const dx = Math.max(b.min.x - cam.x, 0, cam.x - b.max.x), dz = Math.max(b.min.z - cam.z, 0, cam.z - b.max.z);
      const dy = Math.max(b.min.y - cam.y, 0, cam.y - b.max.y);
      const d = Math.hypot(dx, dz, dy);
      t.want.a = d < end; t.want.b = d < ATMO.fineDist;
      const aFrac = t.na / Math.max(t.n, 1);
      // nötiges Präfix der groben Stufe (mit Reserve, falls man näher kommt)
      const fA = this.fdens(Math.max(d - 40, 0), t.spacing);
      const capWant = Math.min(t.na, Math.ceil(t.na * Math.min(1, fA / aFrac) * 1.25) + 64);
      t._capWant = capWant;
      const pa = t.parts.a, pb = t.parts.b;
      if (t.want.a && !pa && t.na > 0 && !t._faila) cand.push([d, t, 'a']);
      if (t.want.b && !pb && t.n > t.na && !t._failb) cand.push([d * 0.5 - 30, t, 'b']);
      if (pa && !pa.full && capWant > pa.cap * 1.05 && !t._ldA2) { t._ldA2 = true; this.reloadQ.push(t); }
      if (!t.want.a && pa && d > end + 80) this._unload(t, 'a');
      if (!t.want.b && pb && d > ATMO.fineDist + 40) this._unload(t, 'b');
      const dCen = Math.hypot(t.cx - cam.x, t.cz - cam.z);
      const fT = this.fdens(t.parts.b ? d : Math.max(d, dCen - 12), t.spacing);
      if (t.parts.a) {
        const p = t.parts.a, cnt = Math.min(p.cap, Math.ceil(t.na * Math.min(1, fT / aFrac)));
        p.whole.geometry.drawRange.count = cnt; p.whole.visible = cnt > 0 && d < end;
        p.whole.material.uniforms.uFmax.value = t.parts.b ? 1 : Math.max(cnt, 1) / Math.max(t.n, 1);
        if (p.whole.visible) { drawn += cnt; if (d > dupR) far.push(p.whole); }
      }
      if (t.parts.b) for (const o of t.parts.b.objs) {
        const c = o.cell, cb = c.box;
        const dc = Math.hypot(Math.max(cb.min.x - cam.x, 0, cam.x - cb.max.x), Math.max(cb.min.z - cam.z, 0, cam.z - cb.max.z), Math.max(cb.min.y - cam.y, 0, cam.y - cb.max.y));
        const fc = this.fdens(dc, t.spacing), af = c.na / (c.na + c.nb);
        const cnt = Math.ceil(c.nb * THREE.MathUtils.clamp((fc - af) / (1 - af), 0, 1));
        o.obj.geometry.drawRange.count = cnt; o.obj.visible = cnt > 0; drawn += cnt;
        if (cnt > 0 && dc > dupR) far.push(o.obj);
      }
    }
    this.drawnPts = drawn;
    for (let k = 0; k < 6 && this.warmQ.length; k++) this._warm(this.warmQ.shift());
    // Präfix zu klein geworden (näher gekommen): neu laden
    while (this.reloadQ.length && this.loading < this.maxLoads) {
      const t = this.reloadQ.shift(); t._ldA2 = false;
      if (t.parts.a) { t._reloadA = true; this._load(t, 'a'); }
    }
    if (cand.length && this.loading < this.maxLoads) {
      cand.sort((x, y) => x[0] - y[0]);
      for (const [, t, w] of cand) { if (this.loading >= this.maxLoads) break; this._load(t, w); }
    }
  }

  // Automatik zusätzlich zu adapt() in main.js: ist es trotz Verdichtung/Auflösung zu langsam, Fernpunkte ausdünnen
  // (größerer Ziel-Punktabstand); wird es wieder schnell, zurück zum Menüwert.
  _autoDetail() {
    const a = this.au, now = performance.now();
    if (a.uKpx.value !== this._kSet) { this.kUser = a.uKpx.value; this.kAuto = 1; }
    const dt = this._tPrev ? now - this._tPrev : 16; this._tPrev = now;
    if (dt > 2 && dt < 250) { this._acc = (this._acc || 0) + dt; this._n = (this._n || 0) + 1; }   // Teilschritte im selben Bild zählen nicht
    if ((this._acc || 0) > 2500) {
      const avg = this._acc / this._n; this._acc = this._n = 0;
      if (avg > 38 && this.kAuto < 1.4) { this.kAuto = Math.min(1.4, this.kAuto * 1.1); this._dirty = true; }
      else if (avg < 20 && this.kAuto > 1) { this.kAuto = Math.max(1, this.kAuto / 1.08); this._dirty = true; }
    }
    a.uKpx.value = this._kSet = (this.kUser || ATMO.kpx) * (this.kAuto || 1);
  }

  render(renderer, scene, camera, passes) { if (this.noPoints) return; return super.render(renderer, scene, camera, passes); }

  scan(origin) {          // Atmosphäre: nur eine sanfte Scanwelle als Ring (kein Gedächtnis nötig – man sieht ja alles)
    this.scanOrigin.copy(origin); this.u.uScanO.value.copy(origin);
    this.scanT = 0; this.u.uScanOn.value = 1; this.u.uScanAge.value = 0; this.u.uScanR.value = 0;
  }
  prewarmScan() {}
}

// ---------------------------------------------------------------- Himmel, Partikel, Nachbearbeitung
const SKY_VERT = /* glsl */`
uniform mat4 uInvProj, uCamWorld; varying vec3 vDir;
void main(){ vec4 p = uInvProj * vec4(position.xy, 1.0, 1.0); p /= p.w; vDir = (uCamWorld * vec4(p.xyz, 0.0)).xyz; gl_Position = vec4(position.xy, 1.0, 1.0); }`;
const SKY_FRAG = /* glsl */`
uniform float uSkyK, uCloud, uTime, uNight, uSunSize, uSunDisk;
uniform vec3 uSkyUp, uGround, uBounce; uniform float uGroundY; uniform mat4 uCamWorld;
${FOG_GLSL}
${SHADOW_GLSL}
varying vec3 vDir;
${VNOISE_GLSL}
float fbm(vec2 p){ float s = 0.0, a = 0.5; for (int i = 0; i < 5; i++){ s += a * vn(p); p = p * 2.03 + vec2(1.7, 9.2); a *= 0.5; } return s; }
void main(){
  vec3 d = normalize(vDir);
  float y = max(d.y, 0.0);
  float u = atan(d.x, -d.z) / 6.2832 + 0.5, v = sqrt(y);
  vec3 c = texture2D(uSkyTex, vec2(u, clamp(v, 0.5 / 32.0, 1.0))).rgb * uSkyK;
  // Sterne
  if (uNight > 0.01 && d.y > 0.0) { vec2 g = floor(vec2(u * 2600.0 * max(sqrt(1.0 - y * y), 0.05), v * 900.0)); float st = step(0.9985, h2(g)); c += vec3(0.8, 0.85, 1.0) * st * (0.3 + h2(g + 3.1)) * uNight * 1.2 * smoothstep(0.0, 0.2, d.y); }
  // Sonnenscheibe
  float cs = dot(d, uSunDir);
  float disk = smoothstep(cos(uSunSize * 1.15), cos(uSunSize * 0.85), cs);
  c += uSunCol * disk * uSunDisk;
  // Wolken (Ebene in ~1,5 km Höhe)
  if (d.y > 0.0 && uCloud > 0.0) {
    vec2 p = d.xz / (d.y + 0.06) * 1.3 + vec2(uTime * 0.004, uTime * 0.0015);
    float n = fbm(p);
    float cov = uCloud;
    float a = smoothstep(1.0 - cov - 0.05, 1.0 - cov + 0.35, n + cov * 0.25) * smoothstep(0.0, 0.18, d.y);
    a = cov > 0.97 ? max(a, 0.97) : a;
    float thick = clamp((n - (1.0 - cov)) * 2.0, 0.0, 1.0);
    vec3 cl = uSunCol * (0.05 + 0.9 * hg(cs, 0.55) + 0.05) * (1.0 - 0.55 * thick) * (1.0 - cov * 0.85) + uSkyUp * (0.22 + 0.1 * (1.0 - thick));
    c = mix(c, cl, a);
  }
  vec4 ap = aerialK(d, 30000.0, 0.25);          // Himmelsmodell enthält den Dunst schon (Mie) -> nur Bodennebel + Rest
  c = c * ap.a + ap.rgb;
  float sharp = 1.0;
  if (d.y < 0.0) {
    // unter dem Horizont: ebener Boden in Spielerhöhe als Lückenfüller (beleuchtet, mit Schatten und Luftperspektive)
    vec3 cp = uCamWorld[3].xyz;
    float t = max(cp.y - uGroundY, 0.3) / max(-d.y, 1e-4);
    vec3 p = cp + d * t;
    float sh = shadowAt(p, vec3(0.0, 1.0, 0.0)); sh = (sh < 0.0 ? 0.7 : sh) * figShadow(p);
    vec3 g = vec3(0.21, 0.20, 0.185) * (uSunCol * max(uSunDir.y, 0.0) * sh + uSkyUp * 0.9 + uBounce * 0.3) * 0.3183;
    vec4 apg = aerial(d, t); g = g * apg.a + apg.rgb;
    g = mix(g, skyAt(d), smoothstep(350.0, 1700.0, t));
    c = mix(c, g, 1.0 - smoothstep(-0.035, 0.0, d.y));
    sharp = 1.0 - 0.9 * smoothstep(30.0, 320.0, t);
  }
  gl_FragColor = vec4(c, (d.y < -0.004 ? 3.0 : 5.0) + sharp);   // 5+: Himmel; Bodenersatz unter dem Horizont = Lücke (3+) -> Füllung
}`;

const BRIGHT = /* glsl */`
varying vec2 vUv; uniform sampler2D tSrc; uniform float uThr;
void main(){ vec3 c = texture2D(tSrc, vUv).rgb; float l = dot(c, vec3(0.2126, 0.7152, 0.0722));
  gl_FragColor = vec4(c * smoothstep(uThr, uThr * 2.5, l), 1.0); }`;
// Lokalkontrast: Log-Helligkeit auf Achtel-Auflösung (4 Abgriffe), ungültige Werte (NaN/Inf aus einzelnen Pixeln) verworfen,
// sonst verteilt der breite Blur sie über das ganze Bild
const LUM_DOWN = /* glsl */`
varying vec2 vUv; uniform sampler2D tSrc; uniform vec2 uTex;
float tl(vec2 o){ float l = dot(texture2D(tSrc, vUv + o * uTex).rgb, vec3(0.2126, 0.7152, 0.0722)); return (l >= 0.0 && l < 3.0e4) ? log2(l + 0.004) : -1.0; }
void main(){ gl_FragColor = vec4(vec3(0.25 * (tl(vec2(-1.0, -1.0)) + tl(vec2(1.0, -1.0)) + tl(vec2(-1.0, 1.0)) + tl(vec2(1.0, 1.0)))), 1.0); }`;
// Lückenfüllung: halbe Auflösung, nur Punkt-Pixel (Alpha <= 1) zählen, Himmel schwach, Verdecker gar nicht
const FILL_DOWN = /* glsl */`
varying vec2 vUv; uniform sampler2D tSrc; uniform vec2 uTex;
vec4 tap(vec2 o){ vec4 s = texture2D(tSrc, vUv + o * uTex); float w = s.a < 1.5 ? 1.0 : (s.a > 4.5 ? 0.06 : 0.0); return vec4(s.rgb * w, w); }
void main(){ gl_FragColor = 0.25 * (tap(vec2(-0.5, -0.5)) + tap(vec2(0.5, -0.5)) + tap(vec2(-0.5, 0.5)) + tap(vec2(0.5, 0.5))); }`;
// Sichtbarkeit im Bildraum: ist ein Pixel in fast allen Richtungen von deutlich näheren Punkten umgeben, schaut man durch
// ein Objekt (Boden, Wand, Poller) hindurch -> Farbe der nahen Nachbarn übernehmen (geschlossene Flächen statt durchsichtig)
const VIS = /* glsl */`
varying vec2 vUv; uniform sampler2D tSrc, tDep; uniform vec2 uTex; uniform float uNear, uFar, uK;
float lin(float d){ return uNear * uFar / (uFar - d * (uFar - uNear)); }
void main(){
  vec4 c0 = texture2D(tSrc, vUv);
  if (c0.a > 1.5 && c0.a < 2.5) { gl_FragColor = c0; return; }   // Nah-Fläche (js/nahbereich.js): nie überschreiben -> Suche sparen
  float z0 = lin(texture2D(tDep, vUv).x);
  float occ = 0.0; vec4 acc = vec4(0.0); float sh = 0.0;
  for (int i = 0; i < 8; i++) {
    float an = float(i) * 0.785398 + 0.3927; vec2 dir = vec2(cos(an), sin(an));
    float best = z0; vec4 bc = vec4(0.0); float br = 1.0;
    for (int j = 1; j <= 5; j++) {
      float r = float(j * j) * 0.55 * uK + 0.6;
      vec2 uv = vUv + dir * r * uTex;
      float z = lin(texture2D(tDep, uv).x);
      if (z < best) { best = z; bc = texture2D(tSrc, uv); br = r; }
    }
    if (best < z0 * 0.9 - 0.12 && bc.a < 2.5) { occ += 1.0; float w = 1.0 / br; acc += vec4(bc.rgb * w, w); sh += bc.a * w; }
  }
  gl_FragColor = occ >= 6.0 ? vec4(acc.rgb / acc.a, min(sh / acc.a, 1.0)) : c0;
}`;
// 9-Tap-Gauß in einer Richtung (lineare Abtastung, 5 Zugriffe), alle vier Kanäle – für Glühen, weiche Fassung,
// Lokalkontrast, Lichtstrahlen und Lückenfüllung (die Verbraucher lesen nur rgb bzw. bei der Füllung das Gewicht in a)
const BLUR = /* glsl */`
varying vec2 vUv; uniform sampler2D tSrc; uniform vec2 uDir;
void main(){
  vec4 c = texture2D(tSrc, vUv) * 0.2270;
  c += (texture2D(tSrc, vUv + uDir * 1.3846) + texture2D(tSrc, vUv - uDir * 1.3846)) * 0.3162;
  c += (texture2D(tSrc, vUv + uDir * 3.2308) + texture2D(tSrc, vUv - uDir * 3.2308)) * 0.0703;
  gl_FragColor = c; }`;
const RAYS = /* glsl */`
varying vec2 vUv; uniform sampler2D tSrc, tMask; uniform vec2 uSun, uNF; uniform float uOn;
${HASH_GLSL}
void main(){
  vec2 dlt = (uSun - vUv) / 40.0; vec2 p = vUv + dlt * h2(gl_FragCoord.xy);
  vec3 s = vec3(0.0); float w = 1.0;
  // nur Himmel-Pixel (Tiefe = fern) strahlen: sonnenbeschienene helle Fassaden machten sonst einen Schleier über das ganze Bild (2026-11-25)
  for (int i = 0; i < 40; i++){ s += texture2D(tSrc, p).rgb * w * step(0.99999, texture2D(tMask, p).r); w *= 0.965; p += dlt; }
  // Streulicht entsteht in der Luft VOR dem Ziel: nahe Flächen (Fassade direkt vor der Kamera) bekommen kaum Strahlen
  float dd = texture2D(tMask, vUv).r, zv = uNF.x * uNF.y / max(1e-6, uNF.y - dd * (uNF.y - uNF.x));
  float dest = dd > 0.99999 ? 1.0 : smoothstep(25.0, 400.0, zv);
  gl_FragColor = vec4(s / 40.0 * uOn * dest, 1.0); }`;
const COMP = /* glsl */`
varying vec2 vUv; uniform sampler2D tBase, tSoft, tB1, tB2, tRays, tFill, tLoc; uniform vec2 uRes; uniform float uExpo, uBloom, uRays, uTime, uGrain;
// Farbkorrektur (2026-11-24, „kontrastreicher, nicht so flach“): uCon = Kontrast im AgX-Log-Raum um Mittelgrau,
// uPunch/uSatK = Look wie Blender „AgX Punchy“ (ASC-CDL-Power + Sättigung), uClar = Lokalkontrast, uBlack = tieferes Schwarz
uniform float uCon, uPunch, uSatK, uClar, uBlack, uSharp, uSplit;
${HASH_GLSL}
// Blender "AgX" (Base, Look None) – wie three.js AgXToneMapping (Rec.2020-Arbeitsraum, sigmoide Kontrastkurve)
vec3 agxContrast(vec3 x){ vec3 x2 = x * x; vec3 x4 = x2 * x2;
  return 15.5 * x4 * x2 - 40.14 * x4 * x + 31.96 * x4 - 6.868 * x2 * x + 0.4298 * x2 + 0.1191 * x - 0.00232; }
vec3 agx(vec3 c){
  const mat3 S2R = mat3(vec3(0.6274, 0.0691, 0.0164), vec3(0.3293, 0.9195, 0.0880), vec3(0.0433, 0.0113, 0.8956));
  const mat3 R2S = mat3(vec3(1.6605, -0.1246, -0.0182), vec3(-0.5876, 1.1329, -0.1006), vec3(-0.0728, -0.0083, 1.1187));
  const mat3 INS = mat3(vec3(0.856627153315983, 0.137318972929847, 0.11189821299995), vec3(0.0951212405381588, 0.761241990602591, 0.0767994186031903), vec3(0.0482516061458583, 0.101439036467562, 0.811302368396859));
  const mat3 OUTS = mat3(vec3(1.1271005818144368, -0.1413297634984383, -0.14132976349843826), vec3(-0.11060664309660323, 1.157823702216272, -0.11060664309660294), vec3(-0.016493938717834573, -0.016493938717834257, 1.2519364065950405));
  const float mn = -12.47393, mx = 4.026069;
  c = INS * (S2R * c); c = max(c, 1e-10); c = clamp((log2(c) - mn) / (mx - mn), 0.0, 1.0);
  c = clamp(0.6060 + (c - 0.6060) * uCon, 0.0, 1.0);          // 0,606 = Mittelgrau 0,18 im AgX-Log-Raum
  c = agxContrast(c);
  c = pow(max(c, 0.0), vec3(uPunch)); float Lk = dot(c, vec3(0.2126, 0.7152, 0.0722)); c = max(Lk + (c - Lk) * uSatK, 0.0);
  c = OUTS * c; c = pow(max(vec3(0.0), c), vec3(2.2)); return clamp(R2S * c, 0.0, 1.0); }
uniform float uAgX;
vec3 RRTAndODTFit(vec3 v){ vec3 a = v * (v + 0.0245786) - 0.000090537; vec3 b = v * (0.983729 * v + 0.4329510) + 0.238081; return a / b; }
vec3 aces(vec3 c){
  const mat3 I = mat3(vec3(0.59719, 0.07600, 0.02840), vec3(0.35458, 0.90834, 0.13383), vec3(0.04823, 0.01566, 0.83777));
  const mat3 O = mat3(vec3(1.60475, -0.10208, -0.00327), vec3(-0.53108, 1.10813, -0.07276), vec3(-0.07367, -0.00605, 1.07602));
  c = I * c; c = RRTAndODTFit(c); return clamp(O * c, 0.0, 1.0); }
vec3 toSRGB(vec3 c){ return mix(c * 12.92, 1.055 * pow(c, vec3(1.0 / 2.4)) - 0.055, step(0.0031308, c)); }
void main(){
  vec4 b4 = texture2D(tBase, vUv);
  float sharp = b4.a > 4.5 ? b4.a - 5.0 : (b4.a > 2.5 ? b4.a - 3.0 : (b4.a > 1.5 ? (b4.a - 2.0) / 0.45 : b4.a));
  vec3 base = b4.rgb;
  if (b4.a > 2.5 && b4.a < 4.5) {                 // Lücke zwischen den Scheiben: Farbe der umliegenden Punkte
    vec4 f = texture2D(tFill, vUv);
    if (f.a > 1e-3) base = mix(base, f.rgb / f.a, smoothstep(0.015, 0.12, f.a));
  }
  vec3 c = mix(texture2D(tSoft, vUv).rgb, base, clamp(sharp, 0.0, 1.0));
  if (uSharp > 0.0 && b4.a > 1.5 && b4.a < 2.5) {  // Nah-Flächen nachschärfen (GTA-Look 2026-11-26: Texturdetail knackiger), nur gegen gleichartige Nachbarn
    vec2 tx = 1.0 / uRes; vec4 n1 = texture2D(tBase, vUv + vec2(tx.x, 0.0)), n2 = texture2D(tBase, vUv - vec2(tx.x, 0.0));
    vec4 n3 = texture2D(tBase, vUv + vec2(0.0, tx.y)), n4 = texture2D(tBase, vUv - vec2(0.0, tx.y));
    if (min(min(n1.a, n2.a), min(n3.a, n4.a)) > 1.5 && max(max(n1.a, n2.a), max(n3.a, n4.a)) < 2.5) {
      vec3 avg = 0.25 * (n1.rgb + n2.rgb + n3.rgb + n4.rgb);
      c = max(c + clamp(c - avg, -0.25 * c, 0.25 * c) * uSharp, 0.0);
    }
  }
  if (b4.a < 4.5) {                               // Lokalkontrast: Helligkeit relativ zur Umgebung (~60 px) spreizen, Himmel bleibt
    const vec3 LW = vec3(0.2126, 0.7152, 0.0722);
    float l0 = dot(c, LW), r = log2(max(l0, 0.0) + 0.004) - texture2D(tLoc, vUv).r;
    if (r > -1.0e3 && r < 1.0e3) c *= exp2(clamp(r, -2.0, 2.0) * uClar * (r < 0.0 ? 0.45 : 1.0));   // Dunkles vor Hellem nur schwach abdunkeln (sonst säuft es ab)
  }
  c += texture2D(tB1, vUv).rgb * 0.35 * uBloom + texture2D(tB2, vUv).rgb * 0.55 * uBloom;
  c += texture2D(tRays, vUv).rgb * uRays;
  c *= uExpo * vec3(1.04, 1.0, 0.95);           // leicht warme Filmabstimmung
  c = uAgX > 0.5 ? agx(c / 0.6) : aces(c / 0.6);
  c = max(c - uBlack, 0.0) / (1.0 - uBlack);      // AgX hebt das Schwarz an -> wieder satte Schatten
  float l = dot(c, vec3(0.2126, 0.7152, 0.0722));
  c = mix(vec3(l), c, 1.06);
  // Teiltonung wie Kino-/GTA-Grading: Schatten leicht kühl-türkis, Lichter warm (Anzeige-linear, Helligkeit bleibt)
  if (uSplit > 0.0) {
    float sl = smoothstep(0.0, 0.35, l), hl = smoothstep(0.25, 0.9, l);
    vec3 tone = mix(vec3(0.94, 1.0, 1.07), vec3(1.0), sl) * mix(vec3(1.0), vec3(1.05, 1.0, 0.92), hl);
    c = mix(c, c * tone, uSplit);
  }
  float v = length(vUv - 0.5) * 1.25;
  c *= mix(1.0, (1.0 - smoothstep(0.3, 1.2, v)), 0.45);
  c = toSRGB(c);
  c += (h2(vUv * uRes + fract(uTime * 13.7) * 91.0) - 0.5) * uGrain;
  gl_FragColor = vec4(c, 1.0); }`;

const DUST_VERT = /* glsl */`
attribute vec4 seed; uniform vec3 uCam; uniform float uTime, uBox, uPx, uDust;
${FOG_GLSL}
varying vec3 vCol; varying float vA;
void main(){
  vec3 drift = vec3(0.13, 0.03 + 0.05 * sin(uTime * 0.3 + seed.w * 6.0), 0.07) * uTime + 0.2 * vec3(sin(uTime * 0.7 + seed.w * 9.0), sin(uTime * 0.5 + seed.w * 4.0), cos(uTime * 0.6 + seed.w * 7.0));
  vec3 p = mod(seed.xyz * uBox + drift - uCam, uBox) - 0.5 * uBox + uCam;
  vec3 V = p - uCam; float d = length(V); V /= max(d, 1e-3);
  float ph = hg(dot(V, uSunDir), 0.8);
  vCol = (uSunCol * ph * 1.6 + uFogAmb * 0.6) * uDust * (0.4 + 0.6 * seed.w);
  vA = (1.0 - smoothstep(uBox * 0.25, uBox * 0.5, d)) * smoothstep(0.3, 1.2, d);
  vec4 mv = viewMatrix * vec4(p, 1.0); gl_Position = projectionMatrix * mv;
  gl_PointSize = clamp(0.012 * uPx / max(-mv.z, 0.1), 1.0, 4.0);
}`;
const DUST_FRAG = 'varying vec3 vCol; varying float vA; void main(){ vec2 q = gl_PointCoord * 2.0 - 1.0; float a = (1.0 - dot(q, q)) * vA; if (a <= 0.0) discard; gl_FragColor = vec4(vCol * a, 1.0); }';
const RAIN_VERT = /* glsl */`
attribute vec4 seed; attribute float tip; uniform vec3 uCam, uFogAmb, uSkyUp; uniform float uTime, uBox, uRain;
varying float vA; varying vec3 vCol;
void main(){
  vec3 vel = vec3(1.2, -9.0, 0.6);
  vec3 p = mod(seed.xyz * uBox + vel * uTime * (0.85 + 0.3 * seed.w) - uCam, uBox) - 0.5 * uBox + uCam;
  p -= normalize(vel) * tip * 0.6;
  float d = length(p - uCam);
  vA = (1.0 - smoothstep(uBox * 0.2, uBox * 0.5, d)) * smoothstep(0.4, 1.5, d) * uRain * (1.0 - tip * 0.7);
  vCol = uFogAmb * 0.8 + uSkyUp * 0.1;
  gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.0);
}`;
const RAIN_FRAG = 'varying float vA; varying vec3 vCol; void main(){ gl_FragColor = vec4(vCol * vA, 1.0); }';

// Figur im Atmosphäre-Modus: Grundton wie FIG_DARK in carlos.js (Mesh-Ansicht), Referenz-Lichtwert = sonnig 15:30 (s. _figTone)
const FIG_TINT = 0.66;
const FIG_REF = 0.5;                 // Lichtwert (Mittel von F.base) bei voller Sonne 15:30, klar
const FIG_RAY_H = [-0.5, 0.25, 0.75];   // Gebäudeschatten auf der Figur: Strahlhöhen (Knie, Brust, Kopf) relativ zur Hüfte

export class Atmosphere {
  constructor(renderer, pc) {
    this.r = renderer; this.pc = pc;
    this.state = { ...ATMO };
    const opt = { type: THREE.HalfFloatType, depthBuffer: true, generateMipmaps: false };
    this.rtMain = new THREE.WebGLRenderTarget(4, 4, opt);
    this.rtMain.depthTexture = new THREE.DepthTexture(4, 4); this.rtMain.depthTexture.type = THREE.UnsignedIntType;
    this.rtMain.depthTexture.minFilter = this.rtMain.depthTexture.magFilter = THREE.NearestFilter;
    this.rtV = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, depthBuffer: false, generateMipmaps: false });
    const sm = { type: THREE.HalfFloatType, depthBuffer: false, generateMipmaps: false };
    this.rtH = new THREE.WebGLRenderTarget(2, 2, sm); this.rtH2 = new THREE.WebGLRenderTarget(2, 2, sm);
    this.rtQ = new THREE.WebGLRenderTarget(1, 1, sm); this.rtQ2 = new THREE.WebGLRenderTarget(1, 1, sm); this.rtR = new THREE.WebGLRenderTarget(1, 1, sm);
    this.cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
    const qm = (frag, uniforms) => new THREE.ShaderMaterial({ vertexShader: QUAD_VERT, fragmentShader: frag, uniforms, depthTest: false, depthWrite: false, toneMapped: false });
    this.mBright = qm(BRIGHT, { tSrc: { value: null }, uThr: { value: 1.2 } });
    this.mBlur = qm(BLUR, { tSrc: { value: null }, uDir: { value: new THREE.Vector2() } });
    this.mRays = qm(RAYS, { tSrc: { value: null }, tMask: { value: null }, uSun: { value: new THREE.Vector2() }, uNF: { value: new THREE.Vector2(0.1, 1000) }, uOn: { value: 0 } });
    this.rtS = new THREE.WebGLRenderTarget(2, 2, sm); this.rtS2 = new THREE.WebGLRenderTarget(2, 2, sm);
    this.rtF = new THREE.WebGLRenderTarget(2, 2, sm); this.rtF2 = new THREE.WebGLRenderTarget(2, 2, sm);
    this.mFillDown = qm(FILL_DOWN, { tSrc: { value: null }, uTex: { value: new THREE.Vector2() } });
    this.mVis = qm(VIS, { tSrc: { value: this.rtMain.texture }, tDep: { value: this.rtMain.depthTexture }, uTex: { value: new THREE.Vector2() }, uNear: { value: 0.1 }, uFar: { value: 1000 }, uK: { value: 1 } });
    this.mBlur4 = this.mBlur;               // gleicher Gauß (rgba) – Uniforms werden je Durchgang gesetzt
    this.mComp = qm(COMP, { tBase: { value: this.rtV.texture }, tSoft: { value: this.rtS.texture }, tB1: { value: this.rtH2.texture }, tB2: { value: this.rtQ2.texture }, tRays: { value: this.rtR.texture }, tFill: { value: this.rtF.texture },
      uRes: { value: new THREE.Vector2() }, uExpo: { value: 1 }, uBloom: { value: 1 }, uRays: { value: 1 }, uTime: { value: 0 }, uGrain: { value: 0.0 }, uAgX: { value: 1 },
      tLoc: { value: null }, uCon: { value: GRADE.con }, uPunch: { value: GRADE.punch }, uSatK: { value: GRADE.sat }, uClar: { value: GRADE.clar }, uBlack: { value: GRADE.black }, uSharp: { value: GRADE.sharp }, uSplit: { value: GRADE.split } });
    // Umgebungshelligkeit für den Lokalkontrast: Achtel-Auflösung, breit geglättet
    this.rtE = new THREE.WebGLRenderTarget(1, 1, sm); this.rtE2 = new THREE.WebGLRenderTarget(1, 1, sm);
    this.mComp.uniforms.tLoc.value = this.rtE.texture;
    this.mLumDown = qm(LUM_DOWN, { tSrc: { value: null }, uTex: { value: new THREE.Vector2() } });
    this.quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), this.mBright); this.quad.frustumCulled = false;
    // Himmel
    const a = pc.au;
    // Tiefentest gegen die Ferne (Quad bei z = 1): der Himmel wird erst nach den Flächen gezeichnet (flushSky) und kostet nur dort,
    // wo nichts davor liegt – gleiches Bild wie zuerst ganzflächig und dann übermalt
    this.skyMat = new THREE.ShaderMaterial({ vertexShader: SKY_VERT, fragmentShader: SKY_FRAG, depthTest: true, depthWrite: false, toneMapped: false,
      uniforms: { uInvProj: { value: new THREE.Matrix4() }, uCamWorld: { value: new THREE.Matrix4() }, uSkyTex: { value: null }, uSkyK: { value: 1 },
        uCloud: { value: 0.3 }, uTime: { value: 0 }, uNight: { value: 0 }, uSunSize: { value: THREE.MathUtils.degToRad(0.6) }, uSunDisk: { value: 30 },
        uGround: { value: new THREE.Vector3() }, uSkyUp: a.uSkyUp, uBounce: a.uBounce, uGroundY: { value: 0 },
        uShTex0: a.uShTex0, uShTex1: a.uShTex1, uShM0: a.uShM0, uShM1: a.uShM1, uShOn: a.uShOn, uShT0: a.uShT0, uShT1: a.uShT1, uShB0: a.uShB0, uShB1: a.uShB1,
        uFigTex: a.uFigTex, uFigM: a.uFigM, uFigOn: a.uFigOn, uFigR: a.uFigR,
        uFogAmb: a.uFogAmb, uSunDir: a.uSunDir, uSunCol: a.uSunCol, uFogD: a.uFogD, uFogH: a.uFogH, uHaze: a.uHaze, uSunFog: a.uSunFog, uCamY: a.uCamY } });
    this.skyQuad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), this.skyMat); this.skyQuad.frustumCulled = false;
    // Partikel
    this.pScene = new THREE.Scene();
    const box = 28, ND = 2600;
    const sd = new Float32Array(ND * 4); for (let i = 0; i < sd.length; i++) sd[i] = Math.random();
    const gd = new THREE.BufferGeometry(); gd.setAttribute('seed', new THREE.BufferAttribute(sd, 4)); gd.setAttribute('position', new THREE.BufferAttribute(new Float32Array(ND * 3), 3));
    this.uPart = { uCam: a.uCam, uTime: { value: 0 }, uBox: { value: box }, uPx: a.uPx, uDust: { value: 1 }, uRain: { value: 0 },
      uFogAmb: a.uFogAmb, uSunDir: a.uSunDir, uSunCol: a.uSunCol, uSkyUp: a.uSkyUp, uSkyTex: a.uSkyTex, uFogD: a.uFogD, uFogH: a.uFogH, uHaze: a.uHaze, uSunFog: a.uSunFog, uCamY: a.uCamY };
    const add = { blending: THREE.CustomBlending, blendEquation: THREE.AddEquation, blendSrc: THREE.SrcAlphaFactor, blendDst: THREE.OneFactor,
      blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor, depthWrite: false, transparent: true, toneMapped: false };   // Alpha = Marker für Füllung, bleibt
    this.dust = new THREE.Points(gd, new THREE.ShaderMaterial({ vertexShader: DUST_VERT, fragmentShader: DUST_FRAG, uniforms: this.uPart, ...add }));
    this.dust.frustumCulled = false; this.pScene.add(this.dust);
    const NR = 5000, rs = new Float32Array(NR * 8), tip = new Float32Array(NR * 2);
    for (let i = 0; i < NR; i++) { const s = [Math.random(), Math.random(), Math.random(), Math.random()]; rs.set(s, i * 8); rs.set(s, i * 8 + 4); tip[i * 2] = 0; tip[i * 2 + 1] = 1; }
    const gr = new THREE.BufferGeometry(); gr.setAttribute('seed', new THREE.BufferAttribute(rs, 4)); gr.setAttribute('tip', new THREE.BufferAttribute(tip, 1));
    gr.setAttribute('position', new THREE.BufferAttribute(new Float32Array(NR * 6), 3));
    this.rain = new THREE.LineSegments(gr, new THREE.ShaderMaterial({ vertexShader: RAIN_VERT, fragmentShader: RAIN_FRAG, uniforms: { ...this.uPart, uBox: { value: 22 } }, ...add }));
    this.rain.frustumCulled = false; this.pScene.add(this.rain);
    this.uBulb = { uK: { value: 0 }, uPx: a.uPx };
    this.bulbs = new THREE.Points(new THREE.BufferGeometry(), new THREE.ShaderMaterial({ ...add, uniforms: this.uBulb,
      vertexShader: 'uniform float uPx; void main(){ vec4 mv = modelViewMatrix * vec4(position, 1.0); gl_Position = projectionMatrix * mv; gl_PointSize = clamp(0.45 * uPx / max(-mv.z, 0.1), 2.0, 40.0); }',
      fragmentShader: 'uniform float uK; void main(){ vec2 q = gl_PointCoord * 2.0 - 1.0; float r2 = dot(q, q); if (r2 > 1.0) discard; gl_FragColor = vec4(vec3(1.0, 0.78, 0.5) * uK * (1.0 - r2) * (1.0 - r2), 1.0); }' }));
    this.bulbs.frustumCulled = false; this.bulbs.visible = false; this.pScene.add(this.bulbs);
    this._sv = new THREE.Vector3();
    this.apply();
  }

  // Weg A (alles gebacken): Tageszeit fest auf die Bake-Zeit (lockTime), Regler/URL ändern sie nicht
  set(k, v) { if (k === 'time' && this.lockTime != null) v = this.lockTime; this.state[k] = v; this.apply(); }
  lock(hour) { this.lockTime = hour; this.state.time = hour; this.apply(); }

  // Uhrzeit/Wetter -> Himmelstextur und alle Licht-Uniforms (vorbelichtet: hellste Fläche ~1)
  apply() {
    const st = this.state, w = WEATHER[Math.round(st.weather)] || WEATHER[0], a = this.pc.au;
    const S = computeSky(st.time, w, st.fog);
    const cloud = w.cloud, ov = THREE.MathUtils.smoothstep(cloud, 0.6, 1.0);    // bedeckt: Himmel grau, Sonne weg
    const sunVis = w.sun * (1 - 0.6 * THREE.MathUtils.smoothstep(cloud, 0.4, 0.9));
    const sunE = S.sunE.map((x) => x * sunVis);
    const night = 1 - THREE.MathUtils.smoothstep(S.sElev, THREE.MathUtils.degToRad(-9), THREE.MathUtils.degToRad(-2));
    // grauer Wolkenhimmel: Helligkeit aus der klaren Himmels- + Sonnenenergie
    const lum = (c) => 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];
    const eTot = lum(S.up) + lum(S.sunE) * Math.max(S.s.y, 0);
    const grey = eTot * 0.32 / Math.PI;                                     // Radianz einer Wolkendecke (lambertsch, ~32 % Durchlass)
    const greyC = [grey * 0.97, grey * 1.0, grey * 1.04];
    const mixv = (A, B, t) => A.map((x, i) => x * (1 - t) + B[i] * t);
    let up = mixv(S.up, greyC.map((x) => x * Math.PI), ov), side = mixv(S.side, greyC.map((x) => x * 0.8), ov), hor = mixv(S.hor, greyC.map((x) => x * 0.85), ov);
    // Nacht: Mondlicht + Stadtschein
    const moon = [0.0035, 0.0045, 0.0068].map((x) => x * night);
    const cityGlow = [0.010, 0.0075, 0.0045].map((x) => x * night * (0.5 + cloud));
    up = up.map((x, i) => x + moon[i] * 1.2 + cityGlow[i] * 2.0); side = side.map((x, i) => x + moon[i] * 0.5 + cityGlow[i]); hor = hor.map((x, i) => x + moon[i] * 0.25 + cityGlow[i] * 0.9);
    // Vorbelichtung: weiße waagerechte Fläche in der Sonne ≈ 1,3
    const key = (lum(sunE) * Math.max(S.s.y, 0) + lum(up)) / Math.PI;
    // teilweise Adaption wie das Auge: dunkle Szenen bleiben dunkler (Dämmerung/Nacht), Mittag = Referenz
    const KEY_REF = 4.15, kk = Math.max(key, 1e-4);
    const pre = 1.02 / kk * Math.pow(Math.min(kk / KEY_REF, 1), 0.3) * (1 - 0.25 * ov - 0.12 * w.rain);   // trübes Wetter etwas dunkler
    this.pre = pre; this.night = night;
    // Himmelstextur (vorbelichtet, mit Wolkengrau gemischt)
    const tex = new Uint16Array(S.data.length);
    for (let i = 0; i < S.data.length; i += 4) {
      const j = (i / 4) | 0, row = Math.floor(j / 64), v = (row + 0.5) / 32, y = v * v;
      for (let k = 0; k < 3; k++) {
        let x = S.data[i + k] * (1 - ov) + greyC[k] * (0.85 + 0.25 * y) * ov;
        x += (moon[k] * 0.3 + cityGlow[k] * Math.pow(1 - y, 3)) * 0.45;
        tex[i + k] = THREE.DataUtils.toHalfFloat(x * pre);
      }
      tex[i + 3] = THREE.DataUtils.toHalfFloat(1);
    }
    if (!this.skyHalf) {
      this.skyHalf = new THREE.DataTexture(tex, 64, 32, THREE.RGBAFormat, THREE.HalfFloatType);
      this.skyHalf.wrapS = THREE.RepeatWrapping; this.skyHalf.wrapT = THREE.ClampToEdgeWrapping;
      this.skyHalf.magFilter = this.skyHalf.minFilter = THREE.LinearFilter; this.skyHalf.generateMipmaps = false;
      this.skyMat.uniforms.uSkyTex.value = this.skyHalf; a.uSkyTex.value = this.skyHalf;
    } else this.skyHalf.image.data = tex;
    this.skyHalf.needsUpdate = true;
    const V = (u, arr, k = 1) => u.value.set(arr[0] * k, arr[1] * k, arr[2] * k);
    a.uSunDir.value.copy(S.s.y > -0.05 ? S.s : sunDir(NOON));
    V(a.uSunCol, sunE, pre);
    V(a.uSkyUp, up, pre); V(a.uSkySide, side, pre);
    V(a.uSkyHor, hor, pre); V(a.uSkyZen, mixv(S.up, greyC, ov).map((x) => x / Math.PI), pre);
    // Bodenreflex: Boden-Albedo 0,18
    const gE = sunE.map((x, i) => (x * Math.max(S.s.y, 0) + up[i]) * 0.18);
    V(a.uBounce, gE, pre * 0.6);
    this.skyMat.uniforms.uGround.value.set(gE[0], gE[1], gE[2]).multiplyScalar(pre / Math.PI);
    // Nebel: Umgebungsanteil = Horizont-Himmel; Sonnenanteil: Mie-Glanz
    const fogMul = st.fog;
    a.uFogD.value = w.fogD * fogMul; a.uFogH.value = w.fogH; a.uHaze.value = w.haze * (0.6 + 0.4 * fogMul);
    V(a.uFogAmb, hor, pre * 0.95 * (1 - 0.55 * night));
    a.uSunFog.value = 0.32 + 0.3 * Math.min(w.mie, 4) / 4;
    // Sonnenstände der Licht-Kanäle: Schatten zwischen den beiden nächsten gebackenen Ständen überblenden
    const suns = this.pc.suns;
    if (suns && suns.length) {
      let k = 0; while (k < suns.length - 1 && st.time >= suns[k + 1].h) k++;
      const w01 = k < suns.length - 1 ? THREE.MathUtils.clamp((st.time - suns[k].h) / (suns[k + 1].h - suns[k].h), 0, 1) : 0;
      a.uSunK.value = k; a.uSunW.value = THREE.MathUtils.smoothstep(w01, 0.15, 0.85);
      if (st.time < suns[0].h) { a.uSunK.value = 0; a.uSunW.value = 0; }
    }
    a.uWet.value = w.wet; a.uNight.value = night;
    a.uIndoor.value = Math.min(pre, 40) * 0.09;
    a.uWinK.value = 0.012 * pre;                      // Fensterlicht ~ feste Leuchtdichte (vorbelichtet)
    a.uRingK.value = 0.6;
    this.skyMat.uniforms.uCloud.value = cloud; this.skyMat.uniforms.uNight.value = night;
    this.skyMat.uniforms.uSunDisk.value = 25 * (1 - ov);
    this.uPart.uDust.value = st.dust * w.dust * (1 - night * 0.8);
    this.uPart.uRain.value = w.rain;
    this.dust.visible = this.uPart.uDust.value > 0.01; this.rain.visible = w.rain > 0;
    this.mComp.uniforms.uExpo.value = Math.pow(2, st.ev);
    this.mComp.uniforms.uRays.value = 0.9 * (1 - ov) * Math.min(1, w.mie / 2 + 0.4);
    this.sunE = sunE; this.up = up;
  }

  // Szenenlichter (Figur als Mesh) an Sonne/Himmel angleichen
  syncLights(scene) {
    const a = this.pc.au;
    scene.traverse((o) => {
      if (o.isDirectionalLight) { const c = a.uSunCol.value; const m = Math.max(c.x, c.y, c.z, 1e-6); o.color.setRGB(c.x / m, c.y / m, c.z / m, THREE.LinearSRGBColorSpace); o.intensity = m; this.sunI = m; o.castShadow = !!this.fig; }
      // Himmel auf die Figur: oben Zenit-Himmel, unten Bodenreflex (gleiche Einheiten wie die Punkte: E·Albedo/π)
      if (o.isHemisphereLight) { const c = a.uSkyUp.value, g = a.uBounce.value; const m = Math.max(c.x, c.y, c.z, 1e-6); o.color.setRGB(c.x / m, c.y / m, c.z / m, THREE.LinearSRGBColorSpace); o.groundColor.setRGB(g.x / m * 1.6, g.y / m * 1.6, g.z / m * 1.6, THREE.LinearSRGBColorSpace); o.intensity = m * 0.85; }
    });
    if (scene.fog) { const f = a.uFogAmb.value; scene.fog.color.setRGB(f.x, f.y, f.z, THREE.LinearSRGBColorSpace); scene.fog.density = 0.0008; }
  }

  // Figur: Splats (Scan-Farbe, Licht eingebacken) + Füll-Mesh wie in der Mesh-Ansicht, nur einheitlich getönt (_figTone);
  // Eigenschatten (Three-Schattenkarte, nur die Figur), Gebäudeschatten auf der Figur (Strahlen zur Sonne gegen die Kollision)
  // und Schlagschatten auf Flächen/Punkte (eigene kleine Tiefenkarte, uFigTex). Gezeichnet wird sie nach end() (_drawFigure).
  setFigure(carlos, world, sun) {
    const meshes = [];
    carlos.root.traverse((o) => { if (o.isSkinnedMesh || (o.isMesh && o.material)) meshes.push(o); });
    if (!meshes.length) return;
    for (const m of meshes) { m.castShadow = true; m.receiveShadow = true; }
    const k = 1.0;
    this._scene = carlos.root.parent;
    this._spark = this._scene ? this._scene.children.find((o) => o.constructor.name === 'SparkRenderer' || (o.isMesh && o.numSplats === undefined && 'maxStdDev' in o)) : null;
    this.fig = { root: carlos.root, world, sun, meshes, splat: carlos.splat, k, occ: 1, c: new THREE.Vector3(), p: new THREE.Vector3(), base: new THREE.Color(1, 1, 1), tint: new THREE.Color(FIG_TINT, FIG_TINT, FIG_TINT), shown: false,
      prevMats: [] };
    sun.castShadow = true;
    sun.shadow.map?.dispose(); sun.shadow.map = null;
    sun.shadow.mapSize.set(1024, 1024); sun.shadow.intensity = 1; sun.shadow.bias = -0.0006; sun.shadow.normalBias = 0.02; sun.shadow.radius = 3;
    Object.assign(sun.shadow.camera, { left: -1.25, right: 1.25, top: 1.25, bottom: -1.25, near: 0.5, far: 14 }); sun.shadow.camera.updateProjectionMatrix();
    const rt = new THREE.WebGLRenderTarget(1024, 1024, { depthBuffer: true, generateMipmaps: false });
    rt.depthTexture = new THREE.DepthTexture(1024, 1024); rt.depthTexture.type = THREE.UnsignedIntType;
    rt.depthTexture.minFilter = rt.depthTexture.magFilter = THREE.NearestFilter;
    this.figRT = rt; this.figCam = new THREE.OrthographicCamera(-1.6, 1.6, 1.6, -1.6, 0.5, 14);
    this.figMat = new THREE.MeshBasicMaterial({ colorWrite: false, side: THREE.DoubleSide });
    this.pc.au.uFigTex.value = rt.depthTexture;
  }
  // Aufruf aus main.js nach den Splats: merkt sich nur die Szene; die Figur wird nach end() gezeichnet (_drawFigure).
  // (Der frühere multiplikative Licht-Durchgang machte schwarze Flecken und ist entfallen.)
  figureLightPass(scene) { this._scene = scene; }
  updateFigure() {
    const F = this.fig, a = this.pc.au, sd = a.uSunDir.value;
    if (!F) return;
    const on = F.root.visible && this.night < 0.5 && sd.y > 0.02;
    if (!on) { F.sun.intensity = 0; this._figTone(); }
    a.uFigOn.value = on ? THREE.MathUtils.smoothstep(sd.y, 0.02, 0.08) : 0;
    F.sun.castShadow = on;
    if (!on) return;
    const c = F.c.setFromMatrixPosition(F.root.matrixWorld); c.y += 0.9;
    // Gebäudeschatten auf der Figur: drei Strahlen (Knie, Brust, Kopf) Richtung Sonne, weich nachgeführt
    let lit = 0;
    for (const h of FIG_RAY_H) { F.p.copy(c); F.p.y += h; F.p.addScaledVector(sd, 0.35); if (F.world.raycast(F.p, sd, 250) === Infinity) lit++; }
    F.occ += (lit / 3 - F.occ) * 0.25;
    F.sun.intensity = (this.sunI ?? F.sun.intensity) * (0.03 + 0.97 * F.occ);
    this._figTone();
    F.sun.target.position.copy(c); F.sun.position.copy(c).addScaledVector(sd, 7); F.sun.target.updateMatrixWorld(); F.sun.updateMatrixWorld();
    // Schlagschatten: Tiefenkarte nur der Figur, auf Texel gerastert
    const o = this.figCam; o.position.copy(c).addScaledVector(sd, 7); o.up.set(0, 1, 0); if (Math.abs(sd.y) > 0.99) o.up.set(0, 0, 1);
    o.lookAt(c); o.updateMatrixWorld(); o.updateProjectionMatrix();
    // Schatten wird gestreckt, wenn die Sonne tief steht: Karte entlang der Bodenprojektion verlängern
    const half = Math.min(1.1 / Math.max(sd.y, 0.12), 9);
    o.left = -1.6; o.right = 1.6; o.top = Math.min(half, 6); o.bottom = -Math.min(half, 6); o.updateProjectionMatrix();
    const prev = F.prevMats; prev.length = 0; for (const m of F.meshes) { prev.push(m.material); m.material = this.figMat; }
    const ar = this.r.getRenderTarget(); this.r.setRenderTarget(this.figRT); this.r.clear(); this.r.render(F.root, o); this.r.setRenderTarget(ar);
    for (let i = 0; i < F.meshes.length; i++) F.meshes[i].material = prev[i];
    a.uFigM.value.multiplyMatrices(o.projectionMatrix, o.matrixWorldInverse);
    a.uFigR.value = 0.022 / 3.2;                     // weicher Rand ~2 cm
  }

  // Splats bekommen einen mittleren Grundton (sichtbar dort, wo das Füll-Mesh fehlt: Haare, lose Kleidung),
  // das Licht-Material teilt ihn wieder heraus: Bild = Splatfarbe · E/π · k
  _figTone() {
    const F = this.fig, a = this.pc.au, s = a.uSunCol.value, u = a.uSkyUp.value, b = a.uBounce.value, occ = F.occ * (F.sun.castShadow ? 1 : 0);
    const t = (x, y, z) => Math.max((y * 0.55 + z * 0.5 + x * occ * 0.3) / Math.PI * F.k, 1e-3);
    F.base.setRGB(t(s.x, u.x, b.x), t(s.y, u.y, b.y), t(s.z, u.z, b.z));
    // Figur wie in der Mesh-Ansicht (Scan-Farbe, Licht eingebacken), nur einheitlich getönt: Helligkeit relativ zum Referenzlicht
    // (FIG_REF = Lichtwert sonnig 15:30), Farbe der Lichtmischung; im Gebäudeschatten fällt der Sonnenanteil weg (occ)
    // Tönung wirkt auf die fertigen (Anzeige-)Scan-Farben -> Lichtverhältnis wie nach dem Tonemapping (~Gamma 0,42), sonst wird die
    // Figur im Schatten fast schwarz, während die beschattete Wand daneben mittelhell bleibt (2026-11-25)
    const L = (F.base.r + F.base.g + F.base.b) / 3, g = Math.min(1.15, Math.pow(Math.max(0.02, L / FIG_REF), 0.42)) * FIG_TINT;
    F.tint.setRGB(g * F.base.r / Math.max(L, 1e-6), g * F.base.g / Math.max(L, 1e-6), g * F.base.b / Math.max(L, 1e-6));
    if (F.splat) { if (F.splat.recolor && F.splat.recolor.copy) F.splat.recolor.copy(F.tint); else F.splat.recolor = F.tint.clone(); }
    for (const m of F.meshes) if (m.material && m.material.color) m.material.color.copy(F.tint);
  }

  // Schattenkaskaden: neu rendern, wenn die Sonne sich ändert oder die Kamera ein Stück aus der Mitte wandert
  _initShadow() {
    const mk = (size) => { const rt = new THREE.WebGLRenderTarget(size, size, { depthBuffer: true, generateMipmaps: false });
      rt.depthTexture = new THREE.DepthTexture(size, size); rt.depthTexture.type = THREE.UnsignedIntType;
      rt.depthTexture.minFilter = rt.depthTexture.magFilter = THREE.NearestFilter; return rt; };
    const S = 2048;
    this.sh = [
      { rt: mk(S), cam: new THREE.OrthographicCamera(), half: 95, range: 900, c: new THREE.Vector3(1e9, 0, 0), sun: new THREE.Vector3() },
      { rt: mk(S), cam: new THREE.OrthographicCamera(), half: 950, range: 2600, c: new THREE.Vector3(1e9, 0, 0), sun: new THREE.Vector3() },
    ];
    this.shMat = new THREE.MeshBasicMaterial({ colorWrite: false, side: THREE.DoubleSide });
    const a = this.pc.au; a.uShTex0.value = this.sh[0].rt.depthTexture; a.uShTex1.value = this.sh[1].rt.depthTexture;
    a.uShT0.value = a.uShT1.value = 1 / S;
  }
  updateShadow() {
    const a = this.pc.au, sc = this.pc.occScene;
    if (!sc.children.length || a.uSunDir.value.y < 0.02 || this.night > 0.5) { a.uShOn.value = 0; return; }
    if (!this.sh) this._initShadow();
    const cam = a.uCam.value, sd = a.uSunDir.value;
    for (let k = 0; k < 2; k++) {
      const C = this.sh[k];
      if (C.sun.distanceTo(sd) < 1e-4 && Math.hypot(cam.x - C.c.x, cam.z - C.c.z) < C.half * 0.3 && Math.abs(cam.y - C.c.y) < 30) continue;
      C.sun.copy(sd); C.c.copy(cam);
      const o = C.cam, R = C.range * 0.5;
      o.left = -C.half; o.right = C.half; o.top = C.half; o.bottom = -C.half; o.near = 1; o.far = C.range;
      o.position.copy(cam).addScaledVector(sd, R); o.up.set(0, 1, 0); if (Math.abs(sd.y) > 0.99) o.up.set(0, 0, 1);
      o.lookAt(cam); o.updateMatrixWorld();
      // auf Texel rastern (kein Flimmern beim Gehen)
      const tex = 2 * C.half / C.rt.width, inv = o.matrixWorldInverse.clone(), p = cam.clone().applyMatrix4(inv);
      p.x = Math.round(p.x / tex) * tex; p.y = Math.round(p.y / tex) * tex; p.applyMatrix4(o.matrixWorld);
      o.position.copy(p).addScaledVector(sd, R); o.lookAt(p); o.updateMatrixWorld(); o.updateProjectionMatrix();
      const prevOv = sc.overrideMaterial; sc.overrideMaterial = this.shMat;
      this.r.setRenderTarget(C.rt); this.r.clear(); if (this.nah) this.nah.renderCasters(sc, o); else this.r.render(sc, o); sc.overrideMaterial = prevOv;
      (k ? a.uShM1 : a.uShM0).value.multiplyMatrices(o.projectionMatrix, o.matrixWorldInverse);
      // Tiefen-Vorhalt in Weltmetern -> Tiefe (orthografisch, linear)
      if (k) a.uShB1.value = 1.2 / (C.range - 1); else a.uShB0.value = 0.12 / (C.range - 1);
    }
    a.uShOn.value = 1;
  }

  updateLamps() {
    const a = this.pc.au, pc = this.pc;
    a.uLampK.value = this.night > 0.02 ? this.night * this.pre * 0.025 : 0;
    if (a.uLampK.value === 0 || !pc.lamps.size) { a.uLampK.value = 0; return; }
    const cam = a.uCam.value, C = a.uLampC.value;
    if (!pc.lampsDirty && Math.hypot(cam.x - C.x, cam.z - C.y) < 25) return;
    pc.lampsDirty = false;
    if (!this.lampRT) {
      this.lampRT = new THREE.WebGLRenderTarget(256, 256, { type: THREE.HalfFloatType, depthBuffer: false, generateMipmaps: false });
      this.lampMat = new THREE.ShaderMaterial({ blending: THREE.AdditiveBlending, depthTest: false, depthWrite: false, transparent: true, toneMapped: false,
        uniforms: { uC: { value: C }, uPxR: { value: 1 } },
        vertexShader: 'attribute vec3 lcol; uniform vec3 uC; uniform float uPxR; varying vec3 vC; void main(){ vC = lcol; gl_Position = vec4((position.x - uC.x) / uC.z, (position.z - uC.y) / uC.z, 0.0, 1.0); gl_PointSize = uPxR; }',
        fragmentShader: 'varying vec3 vC; void main(){ vec2 q = gl_PointCoord * 2.0 - 1.0; float r2 = dot(q, q); if (r2 > 1.0) discard; float a = (1.0 - r2); gl_FragColor = vec4(vC * a * a / (0.15 + 3.0 * r2), 1.0); }' });
      this.lampPts = new THREE.Points(new THREE.BufferGeometry(), this.lampMat); this.lampPts.frustumCulled = false;
      a.uLampTex.value = this.lampRT.texture;
    }
    C.set(cam.x, cam.z, 110);
    const P = [], Cc = [];
    const B = [];
    for (const [key, L] of pc.lamps) {
      if (L.n < 3 || L.n > 160) continue;              // kompakte Leuchten, keine leuchtenden Flächen
      const x = L.x / L.n, z = L.z / L.n; if (Math.abs(x - cam.x) > 125 || Math.abs(z - cam.z) > 125) continue;
      // freistehend: in den 8 Nachbarzellen kaum weitere leuchtende Punkte (sonst ist es eine leuchtende Fassade)
      const [i, j] = key.split(',').map(Number); let nb = 0;
      for (let di = -1; di <= 1; di++) for (let dj = -1; dj <= 1; dj++) { if (!di && !dj) continue; const o = pc.lamps.get((i + di) + ',' + (j + dj)); if (o) nb += o.n; }
      if (nb > 0.6 * L.n + 8) continue;
      B.push(x, L.y / L.n, z);
      P.push(x, L.y / L.n, z);
      // warm (Natriumdampf) bis neutral, leicht nach der Leuchtenfarbe
      const m = Math.max(L.r, L.g, L.b, 1); Cc.push(0.75 + 0.25 * L.r / m, 0.55 + 0.25 * L.g / m, 0.32 + 0.3 * L.b / m);
    }
    // Leuchtkörper als glühende Punkte (Partikel-Durchgang, Glühen macht den Hof)
    const bg = this.bulbs.geometry; bg.setAttribute('position', new THREE.Float32BufferAttribute(B, 3)); bg.computeBoundingSphere();
    this.nLamps = B.length / 3;
    const g = this.lampPts.geometry;
    g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('lcol', new THREE.Float32BufferAttribute(Cc, 3));
    this.lampMat.uniforms.uPxR.value = 2 * 11 / (2 * C.z) * 256;      // Radius ~11 m
    this.r.setRenderTarget(this.lampRT); this.r.setClearColor(0x000000, 1); this.r.clear(); this.r.render(this.lampPts, this.cam);
  }

  begin() {
    this.updateShadow();
    if (this.nah) this.nah.updateFine(this._camera);
    this.updateFigure();
    // Figur und Spark aus dem Hauptbild nehmen: alle Splats (Figur, Scans) werden genau EINMAL je Bild in _drawFigure gezeichnet.
    // Zwei Spark-Durchgänge mit verschiedenen sichtbaren Splat-Mengen je Bild lassen Spark ständig neu erzeugen/sortieren ->
    // die Figur-Splats fehlten (man sah nur das Füll-Mesh mit seinen Flecken).
    if (!this._figHidden) {                 // nur einmal merken (begin() ohne end() dazwischen darf den Zustand nicht verlieren)
      this._figHidden = true;
      if (this.fig) { this.fig.shown = this.fig.root.visible; this.fig.root.visible = false; }
      if (this._spark) { this._sparkVis = this._spark.visible; this._spark.visible = false; }
    }
    this.updateLamps();
    const r = this.r, s = r.getDrawingBufferSize(this._sz || (this._sz = new THREE.Vector2()));
    if (s.x !== this.rtMain.width || s.y !== this.rtMain.height) {
      this.rtMain.setSize(s.x, s.y); this.rtV.setSize(s.x, s.y);
      const hw = Math.max(1, s.x >> 1), hh = Math.max(1, s.y >> 1), qw = Math.max(1, s.x >> 2), qh = Math.max(1, s.y >> 2);
      this.rtH.setSize(hw, hh); this.rtH2.setSize(hw, hh); this.rtS.setSize(hw, hh); this.rtS2.setSize(hw, hh); this.rtF.setSize(hw, hh); this.rtF2.setSize(hw, hh); this.rtQ.setSize(qw, qh); this.rtQ2.setSize(qw, qh); this.rtR.setSize(qw, qh);
      const ew = Math.max(1, s.x >> 3), eh = Math.max(1, s.y >> 3); this.rtE.setSize(ew, eh); this.rtE2.setSize(ew, eh);
      this.mComp.uniforms.uRes.value.set(s.x, s.y);
    }
    r.setRenderTarget(this.rtMain); r.setClearColor(0x000000, 1); r.clear();
  }
  drawSky(camera, time) {
    const u = this.skyMat.uniforms;
    u.uInvProj.value.copy(camera.projectionMatrixInverse); u.uCamWorld.value.copy(camera.matrixWorld); u.uTime.value = time;
    this.pc.au.uCamY.value = camera.position.y;
    u.uGroundY.value = this.pc.u.uPlayer.value.y;
    this._skyDue = true;            // gezeichnet wird nach den deckenden Flächen (nahbereich.js draw bzw. drawParticles)
  }
  // Himmel nur auf noch leere Pixel (Tiefe = 1), vor allem, was sich mit ihm mischt (Partikel) oder ihn ausliest (Cycles-Punkte)
  flushSky() {
    if (!this._skyDue) return;
    this._skyDue = false;
    this.r.render(this.skyQuad, this.cam);
  }
  drawParticles(camera, time) {
    this.flushSky();
    this.uPart.uTime.value = time;
    this.bulbs.visible = this.pc.au.uLampK.value > 0 && (this.nLamps || 0) > 0;
    this.uBulb.uK.value = 6 * this.night * Math.min(this.pre || 1, 40) / 20;
    if (this.dust.visible || this.rain.visible || this.bulbs.visible) {
      const m = camera.layers.mask; camera.layers.enableAll();      // Partikel liegen auf Ebene 0, die Kamera steht hier auf 3
      this.r.render(this.pScene, camera); camera.layers.mask = m;
    }
  }
  _pass(mat, target) { this.quad.material = mat; this.r.setRenderTarget(target); this.r.render(this.quad, this.cam); }
  end(camera, time) {
    const b = this.mBlur.uniforms;
    const vu = this.mVis.uniforms; vu.uTex.value.set(1 / this.rtMain.width, 1 / this.rtMain.height);
    vu.uNear.value = camera.near; vu.uFar.value = camera.far; vu.uK.value = Math.max(0.6, this.rtMain.height / 900);
    this._pass(this.mVis, this.rtV);
    // weiche Fassung (halbe Auflösung, Gauß) für den Fernbereich
    b.tSrc.value = this.rtV.texture; b.uDir.value.set(1.5 / this.rtMain.width, 0); this._pass(this.mBlur, this.rtS2);
    b.tSrc.value = this.rtS2.texture; b.uDir.value.set(0, 1 / this.rtS.height); this._pass(this.mBlur, this.rtS);
    // Umgebungshelligkeit (Achtel, ~60 px Radius) für den Lokalkontrast in COMP
    if (this.mComp.uniforms.uClar.value > 0) {
      const ew = this.rtE.width, eh = this.rtE.height;
      const ld = this.mLumDown.uniforms; ld.tSrc.value = this.rtS.texture; ld.uTex.value.set(1 / this.rtS.width, 1 / this.rtS.height); this._pass(this.mLumDown, this.rtE);
      b.tSrc.value = this.rtE.texture; b.uDir.value.set(1 / ew, 0); this._pass(this.mBlur, this.rtE2);
      b.tSrc.value = this.rtE2.texture; b.uDir.value.set(0, 1 / eh); this._pass(this.mBlur, this.rtE);
      b.tSrc.value = this.rtE.texture; b.uDir.value.set(2 / ew, 0); this._pass(this.mBlur, this.rtE2);
      b.tSrc.value = this.rtE2.texture; b.uDir.value.set(0, 2 / eh); this._pass(this.mBlur, this.rtE);
    }
    // Lückenfüllung (halbe Auflösung, gewichtet, zwei Blur-Runden)
    const fd = this.mFillDown.uniforms, b4 = this.mBlur4.uniforms, fw = this.rtF.width, fh = this.rtF.height;
    fd.tSrc.value = this.rtV.texture; fd.uTex.value.set(1 / this.rtMain.width, 1 / this.rtMain.height); this._pass(this.mFillDown, this.rtF);
    for (const k of [1, 2.2]) {
      b4.tSrc.value = this.rtF.texture; b4.uDir.value.set(k / fw, 0); this._pass(this.mBlur4, this.rtF2);
      b4.tSrc.value = this.rtF2.texture; b4.uDir.value.set(0, k / fh); this._pass(this.mBlur4, this.rtF);
    }
    this.mBright.uniforms.tSrc.value = this.rtV.texture; this._pass(this.mBright, this.rtH);
    b.tSrc.value = this.rtH.texture; b.uDir.value.set(1 / this.rtH.width, 0); this._pass(this.mBlur, this.rtH2);
    b.tSrc.value = this.rtH2.texture; b.uDir.value.set(0, 1 / this.rtH.height); this._pass(this.mBlur, this.rtH);
    // rtH = Glühen (halb); weiter auf Viertel
    b.tSrc.value = this.rtH.texture; b.uDir.value.set(2 / this.rtH.width, 0); this._pass(this.mBlur, this.rtQ);
    b.tSrc.value = this.rtQ.texture; b.uDir.value.set(0, 1 / this.rtQ.height); this._pass(this.mBlur, this.rtQ2);
    // Lichtstrahlen: Sonne im Bild?
    const sp = this._sv.copy(this.pc.au.uSunDir.value).multiplyScalar(1000).add(camera.position).project(camera);
    const camDir = camera.getWorldDirection(this._cd || (this._cd = new THREE.Vector3()));
    const facing = THREE.MathUtils.smoothstep(camDir.dot(this.pc.au.uSunDir.value), 0.0, 0.5) * THREE.MathUtils.smoothstep(this.pc.au.uSunDir.value.y, -0.02, 0.04);
    this.mRays.uniforms.uSun.value.set(sp.x * 0.5 + 0.5, sp.y * 0.5 + 0.5);
    this.mRays.uniforms.uOn.value = facing;
    if (facing > 0.001) {
      this.mRays.uniforms.tSrc.value = this.rtH.texture; this.mRays.uniforms.tMask.value = this.rtMain.depthTexture; this.mRays.uniforms.uNF.value.set(camera.near, camera.far); this._pass(this.mRays, this.rtR);
      // Strahlen sind mit Zufallsversatz abgetastet -> glätten (sonst grobes Rauschen über dem ganzen Bild beim Blick in die Sonne)
      if (!this.rtR2) this.rtR2 = new THREE.WebGLRenderTarget(this.rtR.width, this.rtR.height, { type: THREE.HalfFloatType, depthBuffer: false, generateMipmaps: false });
      if (this.rtR2.width !== this.rtR.width || this.rtR2.height !== this.rtR.height) this.rtR2.setSize(this.rtR.width, this.rtR.height);
      for (const k of [1, 2]) {
        b.tSrc.value = this.rtR.texture; b.uDir.value.set(k / this.rtR.width, 0); this._pass(this.mBlur, this.rtR2);
        b.tSrc.value = this.rtR2.texture; b.uDir.value.set(0, k / this.rtR.height); this._pass(this.mBlur, this.rtR);
      }
    }
    else { this.r.setRenderTarget(this.rtR); this.r.clear(); }
    this.mComp.uniforms.tB1.value = this.rtH.texture;
    this.mComp.uniforms.uTime.value = time;
    // Auge/Kamera passt sich beim Blick in die Sonne etwas an
    const fs = camDir.dot(this.pc.au.uSunDir.value), base = Math.pow(2, this.state.ev);
    this.mComp.uniforms.uExpo.value = base * (1 - 0.35 * THREE.MathUtils.smoothstep(fs, 0.2, 0.95) * (this.night > 0.5 ? 0 : 1));
    this._pass(this.mComp, null);
    this._drawFigure(camera);
  }
  // Figur exakt wie in der Mesh-Ansicht (render() in main.js): Füll-Mesh Ebene 0, dann Splats Ebene 1, direkt auf den Canvas.
  // Verdeckung durch Punkte/Nahbereich/Gebäude: Tiefe des Hauptbilds (rtMain) vorher in den Canvas-Tiefenpuffer kopiert.
  _drawFigure(camera) {
    const F = this.fig; if (!F || !this._figHidden) return;
    this._figHidden = false;
    F.root.visible = F.shown;
    if (this._spark) this._spark.visible = this._sparkVis;
    if (!this._scene) return;
    const r = this.r, sc = this._scene;
    if (!this.mDepth) this.mDepth = new THREE.ShaderMaterial({ vertexShader: QUAD_VERT, uniforms: { tDep: { value: null } }, colorWrite: false,
      depthTest: true, depthWrite: true, depthFunc: THREE.AlwaysDepth, toneMapped: false,
      fragmentShader: 'uniform sampler2D tDep; varying vec2 vUv; void main(){ gl_FragDepth = texture2D(tDep, vUv).r; gl_FragColor = vec4(0.0); }' });
    r.setRenderTarget(null); r.clearDepth();
    this.mDepth.uniforms.tDep.value = this.rtMain.depthTexture; this.quad.material = this.mDepth; r.render(this.quad, this.cam);
    const ch = sc.children, vis = this._vis || (this._vis = []); vis.length = 0;
    for (const o of ch) { vis.push(o.visible); o.visible = o.visible && (o === F.root || o.isLight || o === this._spark || o.numSplats !== undefined); }
    const m = camera.layers.mask, sm = r.shadowMap.autoUpdate; r.shadowMap.autoUpdate = false;
    camera.layers.set(0); r.render(sc, camera); camera.layers.set(1); r.render(sc, camera); camera.layers.mask = m;
    r.shadowMap.autoUpdate = sm;
    for (let i = 0; i < ch.length; i++) ch[i].visible = vis[i];
  }
}
