// Atmosphäre-Modus (?atmo) als fotorealistische Stadt: echte Flächen statt Punkte.
// (1) Gebackene Kacheln (Kröpcke + Umgebung): Licht in Cycles gebacken (Lightmaps), index web/assets/city/nah/index.json.
// (2) Übrige Stadt: die normalen Sicht-Meshes der Welt (world.js) mit demselben Shader, Himmelslicht genähert (ohne Lightmap).
// Punkte bleiben nur dort, wo keine Fläche liegt (Bäume, Pflanzen) und für eigene Scans (fein); Ferne jenseits der Meshes.
// Daten: pipeline/kroepcke_cycles/bake_nah.py -> web/assets/city/nah/ (nah.json, nah_<k>.glb mit Original-Materialien,
// TEXCOORD_1 = Lightmap-UV; lm_<k>_sky.webp = Himmelslicht inkl. Bounces, lm_<k>_gi.webp = indirektes Sonnenlicht).
// Zur Laufzeit: Albedo (Original-Textur/Farbe) × (Himmel · L_sky + Sonne · (N·L · Schatten + L_gi)) + Glanz, dann dieselbe
// Luftperspektive wie die Punkte. Direkte Sonne mit eigener feiner Schattenkaskade (nur Nah-Meshes, ~1,4 cm/Texel).
// Punkte auf den Flächen werden im Punkt-Vertexshader verworfen (Tiefenvergleich gegen die Nah-Tiefe, uNahD) – freistehende
// Dinge ohne Mesh (Bäume, Pflanzen, eigene Scans) bleiben Punkte. Am Rand (±74…85 m) weicher Übergang (Rasterauflösung).
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { FOG_GLSL, SHADOW_GLSL } from './atmo.js';
import { SplatMesh } from '@sparkjsdev/spark';
import { pbrDetail } from './pbr.js';
import { QUAD_VERT } from './glsl.js';
import { releaseAfterUpload, reloadOnContextRestore } from './speicher.js';

// Kachel-Geometrie im Arbeitsspeicher behalten: der Modus „Cycles-Punkte“ (js/nahpunkte.js) tastet sie auf der CPU ab
const KEEP_CPU = new URLSearchParams(location.search).has('bakepunkte');

export const NAH = { fadeW: 8, fineHalf: 26, fineSize: 4096, loadDist: 900 };
// Spiegelungs-Sonde: Würfelbild (res je Seite) der Nah-Flächen an der Kamera, eine Seite je Bild (2 Ziele im Wechsel ->
// keine Rückkopplung), neu bei > move m Bewegung oder nach every s; Kugel-Parallaxe r m. URL: &noprobe = aus, &probeq=128|256|512
const PQ = new URLSearchParams(location.search);
export const PROBE = { on: !PQ.has('noprobe'), res: Number(PQ.get('probeq')) || 256, move: 4, every: 6, r: 32 };
const TREE = /^tree_[ab]|tree_top|(?<!s)tree|laub|krone/i;   // Karten-Bäume der Welt: ersetzt durch Baum-Meshes (baeume.glb)
const KEEP = /bambus|schilf|gras/i;                     // Pflanzen in Kübeln bleiben als Mesh (belaubt)
// Detailstufen der Baum-Meshes (m; baeume.json "lod" überschreibt): volle Geometrie / ausgedünnt / grob / Impostor, Schatten bis
export const TREES = { nah: 16, mittel: 42, weit: 120, impostor: 420, schatten: 170, wind: 1 };

const GLASS = /glas(?!ur)|scheibe|fenster(?!rahmen)|window|vitrine|pane(?!e?l)/i;   // kein Glas: Panel/Paneel-Fassaden, Glasur(stein), Fensterrahmen
const LIGHT = /licht|light|led|lamp|leucht|neon/i;

// Abstand (m) zum Rand des gebackenen Gebiets, 0 außerhalb. Kachelraster: Belegung (R) je 172-m-Zelle in uOcc (64×64),
// uOccG = (Ursprung x, Ursprung z, Zellgröße). Gemeinsam für den Flächen-Shader und die Schatten-Aussparung (SHCLIP_FRAG).
const NAH_INSIDE_GLSL = /* glsl */`
uniform sampler2D uOcc; uniform vec3 uOccG;
float occAt(vec2 c){ vec2 uv = (c + 32.5) / 64.0; if (any(lessThan(uv, vec2(0.0))) || any(greaterThan(uv, vec2(1.0)))) return 0.0; return step(0.5, texture2D(uOcc, uv).r); }
float nahInside(vec2 p){
  vec2 q = (p - uOccG.xy) / uOccG.z; vec2 c = floor(q); vec2 f = (q - c) * uOccG.z;
  if (occAt(c) < 0.5) return 0.0;
  float big = 1e4;
  float dx0 = occAt(c + vec2(-1.0, 0.0)) > 0.5 ? big : f.x, dx1 = occAt(c + vec2(1.0, 0.0)) > 0.5 ? big : uOccG.z - f.x;
  float dz0 = occAt(c + vec2(0.0, -1.0)) > 0.5 ? big : f.y, dz1 = occAt(c + vec2(0.0, 1.0)) > 0.5 ? big : uOccG.z - f.y;
  float d = min(min(dx0, dx1), min(dz0, dz1));
  // Ecken: diagonal fehlende Nachbarzelle
  vec2 sg = vec2(f.x < uOccG.z * 0.5 ? -1.0 : 1.0, f.y < uOccG.z * 0.5 ? -1.0 : 1.0);
  if (occAt(c + sg) < 0.5) d = min(d, max(sg.x < 0.0 ? f.x : uOccG.z - f.x, sg.y < 0.0 ? f.y : uOccG.z - f.y));
  return d;
}`;

// DEPTH_PRE: Tiefen-Vorpass mit demselben Vertex-Code (invariant -> bitgleiche Tiefe) und denselben discard-Regeln;
// der Hauptdurchgang schattiert danach nur noch die vorderste Fläche je Pixel (spart die teure Schattierung verdeckter Flächen)
const VERT = /* glsl */`
invariant gl_Position;
attribute vec2 lmuv;
#ifdef USE_VC
attribute vec4 vcol; varying vec3 vCol;
#endif
varying vec3 vW, vN; varying vec2 vUv, vLm;
#ifdef TREE
// Baum-Meshes (baeume_bk.py): aov.x = in Cycles gebackene Himmelssicht im Baum, aov.y = Zufall je Blatt; leichter Windschwung
attribute vec2 aov; varying vec2 vAov; uniform float uWindT;
#endif
#ifdef IMPOSTOR
// Impostor: Quad zur Kamera (um Y), Ansicht f aus dem Atlas (Zeile = Variante); uImp = (Ansichten, Zeilen, Bildkante, Mitte Y)
uniform vec4 uImp; uniform float uImpRow; varying vec3 vEx, vEz;
#endif
void main(){
  vec3 pos = position;
#ifdef IMPOSTOR
  vec3 c = (modelMatrix * instanceMatrix * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
  vec3 ax = mat3(instanceMatrix) * vec3(1.0, 0.0, 0.0), az = mat3(instanceMatrix) * vec3(0.0, 0.0, 1.0);
  float sx = length(ax), sy = length(mat3(instanceMatrix) * vec3(0.0, 1.0, 0.0));
  vEx = ax / sx; vEz = az / sx;
  vec3 dv = cameraPosition - c; dv.y = 0.0; float dl = length(dv); dv = dl > 1e-4 ? dv / dl : vec3(0.0, 0.0, 1.0);
  float phi = atan(dot(dv, vEx), dot(dv, vEz));
  float fr = mod(floor(phi / (6.2831853 / uImp.x) + 0.5) + uImp.x, uImp.x);
  vec3 right = normalize(cross(vec3(0.0, 1.0, 0.0), dv));
  vec4 w = vec4(c + right * (position.x * uImp.z * sx) + vec3(0.0, (uImp.w + position.y * uImp.z) * sy, 0.0), 1.0);
  vN = dv;
  vUv = vec2((fr + uv.x) / uImp.x, (uImpRow + uv.y) / uImp.y); vLm = vec2(0.0);
#else
#ifdef TREE
  vAov = aov;
  #ifdef WIND
  {   // Schwung der ganzen Krone (quadratisch mit der Höhe) + Blattflattern; Einheitsbaum: Höhe 1
    vec3 ip = vec3(instanceMatrix[3][0], instanceMatrix[3][1], instanceMatrix[3][2]);
    float ph = dot(ip.xz, vec2(0.131, 0.071)), hg = max(pos.y, 0.0);
    float sw = sin(uWindT * 0.83 + ph) * 0.65 + sin(uWindT * 1.71 + ph * 1.7) * 0.35;
    pos.xz += vec2(0.0042, 0.0026) * sw * hg * hg;
    #ifdef LEAF
    pos += vec3(0.6, 0.35, 0.5) * 0.0011 * sin(uWindT * 5.3 + aov.y * 43.0 + ph) * hg;
    #endif
  }
  #endif
#endif
#ifdef USE_INSTANCING
  vec4 w = modelMatrix * instanceMatrix * vec4(pos, 1.0);
  vN = mat3(modelMatrix) * mat3(instanceMatrix) * normal;
#else
  vec4 w = modelMatrix * vec4(pos, 1.0);
  vN = mat3(modelMatrix) * normal;
#endif
  vUv = uv; vLm = lmuv;
#endif
  vW = w.xyz;
#ifdef USE_VC
  vCol = vcol.rgb;
#endif
  vec4 mv = viewMatrix * w;
#ifdef NO_LM
  mv.xyz *= 1.0015;   // ungebackene Welt-Fläche liegt hinter der deckungsgleichen gebackenen (kein Z-Kampf, kein Dithering)
#endif
  gl_Position = projectionMatrix * mv;
}`;

const FRAG = /* glsl */`
uniform vec3 uCam, uSkyUp, uSkySide, uBounce, uSkyZen, uSkyHor, uColor, uEmis;
uniform float uWet, uNight, uWinK, uLampK, uRough, uMetal, uGlass, uLight, uNScale, uSkyMax, uGiMax, uGiK, uDbg, uEmisK, uFadeW, uKey, uFill;
${NAH_INSIDE_GLSL}
uniform sampler2D tMap, tNorm, tSky, tGi, tSun, uLampTex; uniform vec3 uLampC; uniform float uSunMax;
uniform sampler2D tDetD, tDetN, tDetR; uniform vec4 uDet;   // Fassaden-Detail (Poly Haven): x = Kachelgröße m, y = Albedo-Mittel, z = Albedo-Anteil, w = Relief
uniform sampler2D uShTexN; uniform mat4 uShMN; uniform float uShTN, uShBN, uShOnN;
uniform samplerCube uEnv; uniform float uEnvOn, uEnvR; uniform vec3 uEnvP;
${FOG_GLSL}
${SHADOW_GLSL}
// Spiegelung aus der Würfel-Sonde (js/nahbereich.js updateProbe): Strahl ab P gegen eine Kugel um die Sonde (Parallaxe),
// Mip-Stufe nach Rauheit; leere Sonden-Pixel (Himmel, Fernbereich) -> analytischer Himmel 'sky'
vec3 envAt(vec3 P, vec3 R, float rough, vec3 sky){
  if (uEnvOn < 0.5) return sky;
  vec3 dp = P - uEnvP; float b = dot(dp, R), c = dot(dp, dp) - uEnvR * uEnvR;
  vec3 dir = R;
  if (c < 0.0) { float t = -b + sqrt(max(b * b - c, 0.0)); dir = normalize(dp + R * t); }
  vec4 pr = textureLod(uEnv, dir, clamp(rough * 7.0, 0.0, 7.0));
  float cov = clamp(pr.a * 0.5, 0.0, 1.0);
  vec3 pc = pr.rgb / max(cov, 1e-3);
  return mix(sky, pc, smoothstep(0.08, 0.85, cov) * uEnvOn);
}
varying vec3 vW, vN; varying vec2 vUv, vLm;
#ifdef USE_VC
varying vec3 vCol;
#endif
#ifdef TREE
varying vec2 vAov;
#endif
#ifdef IMPOSTOR
varying vec3 vEx, vEz;
#endif
float skyDirK(vec3 n){ vec2 a = n.xz, b = uSunDir.xz; float la = length(a), lb = length(b);
  if (la < 1e-3 || lb < 1e-3) return 1.0; return clamp(0.85 + 0.6 * dot(a / la, b / lb) * min(lb * 1.4, 1.0), 0.3, 1.5); }
// bilinear gewichtetes PCF über 3x3 Texel (4x4 Abgriffe): weiche, aber scharfe Kanten ohne Treppen/Körnung
float pcf(sampler2D t, vec2 uv, float z, float tx){
  vec2 st = uv / tx - 0.5, f = fract(st), b = (floor(st) + 0.5) * tx; float s = 0.0;
  for (int j = -1; j <= 2; j++) for (int i = -1; i <= 2; i++) {
    float w = (i == -1 ? 1.0 - f.x : (i == 2 ? f.x : 1.0)) * (j == -1 ? 1.0 - f.y : (j == 2 ? f.y : 1.0));
    s += w * shTap(t, b + vec2(float(i), float(j)) * tx, z);
  }
  return s / 9.0;
}
// feine Kaskade (Kachel-/Welt-Meshes, Bäume) -> Kaskade 0 (weich gefiltert) -> Kaskade 1
float shadowNah(vec3 p, vec3 ng){
  // Normal-Offset mit Neigung skaliert: bei streifendem Sonnenlicht (Fassaden am Abend) sonst Schatten-Akne/Streifen
  float gr = 1.0 - clamp(abs(dot(ng, uSunDir)), 0.0, 1.0);
  float oN = 0.03 + 0.09 * gr, o0 = 0.15 + 0.45 * gr;
  if (uShOnN > 0.5) {
    vec3 q = (uShMN * vec4(p + ng * oN, 1.0)).xyz * 0.5 + 0.5;
    if (all(greaterThan(q, vec3(0.004))) && all(lessThan(q, vec3(0.996)))) {
      float sN = pcf(uShTexN, q.xy, q.z - uShBN, uShTN);
      // Rand der feinen Kaskade weich in die gröbere überblenden
      vec2 e = min(q.xy, 1.0 - q.xy); float k = smoothstep(0.004, 0.06, min(e.x, e.y));
      if (k > 0.999) return sN;
      vec3 q0 = (uShM0 * vec4(p + ng * o0, 1.0)).xyz * 0.5 + 0.5;
      return mix(pcf(uShTex0, q0.xy, q0.z - uShB0, uShT0), sN, k);
    }
  }
  if (uShOn > 0.5) {
    vec3 q = (uShM0 * vec4(p + ng * o0, 1.0)).xyz * 0.5 + 0.5;
    if (all(greaterThan(q, vec3(0.004))) && all(lessThan(q, vec3(0.996)))) return pcf(uShTex0, q.xy, q.z - uShB0, uShT0);
  }
  float s = shadowAt(p, ng);
  return s < 0.0 ? 1.0 : s;
}
vec3 perturb(vec3 n, vec3 pos, vec2 uv, vec3 m){
  vec3 dp1 = dFdx(pos), dp2 = dFdy(pos); vec2 du1 = dFdx(uv), du2 = dFdy(uv);
  vec3 dp2p = cross(dp2, n), dp1p = cross(n, dp1);
  vec3 T = dp2p * du1.x + dp1p * du2.x, B = dp2p * du1.y + dp1p * du2.y;
  float im = inversesqrt(max(dot(T, T), dot(B, B)) + 1e-12);
  return normalize(T * im * m.x + B * im * m.y + n * m.z);
}
void main(){
  // gebackene Kacheln <-> ungebackene Welt-Meshes: Kachel-Flächen nur im gebackenen Gebiet (die Welt-Meshes liegen
  // deckungsgleich minimal dahinter und füllen außerhalb); im Randstreifen wird das gebackene Licht weich auf die Näherung
  // der Welt-Meshes überblendet -> keine Kante, kein Pixel-Dithering
  float inside = nahInside(vW.xz);
  float wk = smoothstep(0.0, uFadeW, inside);
#ifndef NO_LM
  if (inside <= 0.0) discard;
#endif
  vec4 base = vec4(uColor, 1.0);
#ifdef USE_MAP
  base *= texture2D(tMap, vUv);
#endif
#ifdef USE_VC
  base.rgb *= vCol;
#endif
#ifdef ALPHA_TEST
#if defined(TREE) || defined(IMPOSTOR)
  // Blatt-Alpha: Deckung in kleinen Mipstufen anheben (sonst „verhungern“ Kronen in der Ferne), harter Test
  { vec2 ts = vec2(textureSize(tMap, 0)); float lod = log2(max(max(length(dFdx(vUv * ts)), length(dFdy(vUv * ts))), 1e-6));
    if (base.a * (1.0 + max(lod, 0.0) * 0.28) < 0.5) discard; }
#else
  if (base.a < 0.5) discard;
#endif
#endif
#ifdef DEPTH_PRE
  gl_FragColor = vec4(0.0); return;   // Tiefen-Vorpass: nur Sichtbarkeit (gleiche discard-Regeln wie unten)
#endif
  vec3 V = uCam - vW; float d = length(V); V /= max(d, 1e-3);
  vec3 ng = normalize(cross(dFdx(vW), dFdy(vW)));
  vec3 n = dot(vN, vN) > 1e-8 ? normalize(vN) : ng;   // Meshes ohne Normalen: Flächennormale
  if (dot(n, ng) < 0.0) n = -n;                     // Normalen-Ausreißer
  if (dot(ng, V) < 0.0) { ng = -ng; n = -n; }       // Rückseite (doppelseitig)
  float treeAo = 1.0;
#ifdef TREE
  treeAo = vAov.x;
#endif
#ifdef IMPOSTOR
  { vec4 tn = texture2D(tNorm, vUv); vec3 nl = tn.xyz * 2.0 - 1.0;
    n = normalize(vEx * nl.x + vec3(0.0, nl.y, 0.0) + vEz * nl.z); treeAo = tn.a; }
#elif defined(USE_NMAP)
  vec3 mN = texture2D(tNorm, vUv).xyz * 2.0 - 1.0; mN.xy *= uNScale * (1.0 - smoothstep(20.0, 70.0, d));
  n = perturb(n, vW, vUv, mN);
#endif
  float detR = -1.0;
#ifdef USE_DET
  // Fassaden-Detail: Poly-Haven-Putz/-Beton/-Ziegel in Weltkoordinaten auf die Hauptebene projiziert (keine UVs nötig),
  // Relief über die Bildschirm-Ableitungen, Albedo nur als Helligkeitsmuster um das Original, in der Ferne ausgeblendet
  {
    vec3 an = abs(ng);
    vec2 duv = (an.y > 0.7 ? vW.xz : (an.x > an.z ? vW.zy : vW.xy)) / uDet.x;
    float fk = 1.0 - smoothstep(25.0, 60.0, d);
    if (fk > 0.0) {
      vec3 dm = texture2D(tDetN, duv).xyz * 2.0 - 1.0; dm.xy *= uDet.w * fk;
      n = perturb(n, vW, duv, normalize(dm));
      float lum = dot(texture2D(tDetD, duv).rgb, vec3(0.3333));
      base.rgb *= mix(1.0, clamp(lum / uDet.y, 0.5, 1.6), uDet.z * fk);
      detR = texture2D(tDetR, duv).r;
    }
  }
#endif
  vec3 alb = clamp(base.rgb, 0.0, 0.92);
#if defined(LEAF)
  alb *= mix(vec3(1.0), vec3(1.16, 1.06, 0.62), smoothstep(0.55, 1.0, vAov.y) * 0.55) * mix(0.86, 1.1, fract(vAov.y * 7.31));   // Farbvarianz je Blatt
#endif
  float up = n.y * 0.5 + 0.5;
  // ungebacken: Himmelssicht grob aus Ausrichtung und Höhe (Straßenschlucht unten dunkler), Bounce konstant
  float hk = mix(0.62, 1.0, smoothstep(0.0, 14.0, vW.y - uCamY + 1.6));
  vec3 Ls = vec3((0.45 + 0.55 * up * up) * hk);   // freie Dachfläche ≈ 1 wie gebacken (Übergang Kachel/Welt)
  vec3 Lg = vec3(0.06 + 0.06 * (1.0 - up));
#ifndef NO_LM
  vec3 LsB = texture2D(tSky, vLm).rgb; LsB = LsB * LsB * uSkyMax;
  vec3 LgB = texture2D(tGi, vLm).rgb; LgB = LgB * LgB * uGiMax;
  Ls = mix(Ls, LsB, wk); Lg = mix(Lg, LgB, wk);
#endif
  Ls *= treeAo; Lg *= mix(0.35, 1.0, treeAo);    // Bäume: gebackene Himmelssicht im Kronen-Inneren
#ifdef IMPOSTOR
  float ndl = max(dot(n, uSunDir), 0.0);
#else
  float ndl = max(dot(n, uSunDir), 0.0) * smoothstep(-0.02, 0.06, dot(ng, uSunDir));
#endif
  float fsh = figShadow(vW);
  float sh, sunD;
#ifdef USE_SUNLM
  // Weg A: direkte Sonne in Cycles gebacken (N·L × Sichtbarkeit mit Halbschatten); Relief der Normal-/Detailkarten als Verhältnis
  float Lsun = texture2D(tSun, vLm).r; Lsun = Lsun * Lsun * uSunMax;
  vec3 nG = dot(vN, vN) > 1e-8 ? normalize(vN) : ng; if (dot(nG, ng) < 0.0) nG = -nG;
  float ndlG = max(dot(nG, uSunDir), 0.0);
  float rel = ndlG > 0.08 ? clamp(ndl / ndlG, 0.0, 2.0) : 1.0;
  float visB = clamp(Lsun / max(ndlG, 0.05), 0.0, 1.0);
  if (wk < 0.999) { float shL = shadowNah(vW, ng); sunD = mix(ndl * shL, Lsun * rel, wk); sh = mix(shL, visB, wk); }
  else { sunD = Lsun * rel; sh = visB; }
  sunD *= fsh; sh *= fsh;
#else
  sh = shadowNah(vW, ng) * fsh; sunD = ndl * sh;
#endif
  vec3 skyC = mix(uSkySide * skyDirK(n), uSkyUp, up);
  float wetUp = uWet * smoothstep(0.55, 0.92, n.y);
  alb *= 1.0 - uWet * (0.35 + 0.25 * smoothstep(0.55, 0.92, n.y));
  vec3 E = uSunCol * (sunD * uKey + Lg * uGiK) + skyC * Ls * uFill;
#if defined(LEAF) || defined(IMPOSTOR)
  // Gegenlicht durch dünne Blätter (Sonne hinter dem Blatt, vom Betrachter aus): grünlich durchscheinend
  E += uSunCol * sh * max(dot(-ng, uSunDir), 0.0) * 0.32 * mix(0.5, 1.0, treeAo) * alb * 2.2;
#endif
  vec3 dif = alb * (1.0 - uMetal * 0.85);
  vec3 c = dif * E * 0.3183;
  // Glanz: Sonne (GGX) + Himmelsspiegelung, verdeckt wie das Himmelslicht
  float rough0 = detR >= 0.0 ? mix(uRough, detR, 0.6) : uRough;
  float rough = clamp(mix(rough0, 0.08, wetUp * 0.85), 0.05, 1.0);
  vec3 F0 = mix(vec3(0.04), alb, uMetal);
  float nv = max(dot(n, V), 1e-3);
  vec3 F = F0 + (1.0 - F0) * pow(1.0 - nv, 5.0);
  vec3 H = normalize(uSunDir + V); float nh = max(dot(n, H), 0.0);
  float a2 = rough * rough * rough * rough; float dd = nh * nh * (a2 - 1.0) + 1.0;
  float Dg = a2 / (3.1416 * dd * dd);
  c += uSunCol * sh * ndl * F * min(Dg, 60.0) * 0.25;
  vec3 R = reflect(-V, n);
  float ao = clamp(dot(Ls, vec3(0.333)), 0.0, 1.0);
  vec3 env = (R.y > 0.0 ? mix(uSkyHor, uSkyZen, R.y) : mix(uSkyHor, uBounce * 0.5, min(-R.y * 3.0, 1.0))) * ao;
  env = envAt(vW, R, rough, env);
  c += env * F * (1.0 - rough) * (1.0 - rough) * (0.6 + 0.4 * wetUp);
  if (uGlass > 0.5) {
    vec3 envR = R.y > 0.0 ? mix(uSkyHor, uSkyZen, R.y) * (0.35 + 0.65 * ao) : mix(uBounce * 0.4, uSkyHor * ao, 0.35);
    envR = envAt(vW, R, 0.02, envR);
    float fres = 0.06 + 0.94 * pow(1.0 - nv, 5.0);
    c = mix(c, envR * (0.3 + 0.7 * fres) + uSunCol * sh * pow(max(dot(R, uSunDir), 0.0), 600.0) * 8.0, 0.8);
    if (uNight > 0.01) {
      vec3 cell = floor(vW / vec3(1.4, 1.6, 1.4) + n * 0.3);
      float hw = fract(sin(dot(cell, vec3(12.9898, 78.233, 37.719))) * 43758.5453);
      if (hw < 0.32) c += mix(vec3(1.0, 0.62, 0.32), vec3(0.85, 0.85, 0.8), step(0.24, hw)) * uNight * uWinK * (0.4 + 1.6 * fract(hw * 37.0));
    }
  }
  if (uLampK > 0.0) {
    vec2 luv = (vW.xz - uLampC.xy) / (2.0 * uLampC.z) + 0.5;
    if (luv.x > 0.0 && luv.x < 1.0 && luv.y > 0.0 && luv.y < 1.0) {
      vec3 Ll = min(texture2D(uLampTex, luv).rgb, vec3(2.5));
      float hgt = 1.0 - smoothstep(uCamY + 3.0, uCamY + 8.0, vW.y);
      c += alb * Ll * uLampK * hgt * (0.35 + 0.65 * up) * (0.5 + 0.5 * ao);
    }
  }
  if (uLight > 0.5) c += uEmis * uEmisK * (0.15 + uNight);
  if (uDbg > 0.5) c = uDbg < 1.5 ? alb : uDbg < 2.5 ? vec3(sh) : uDbg < 3.5 ? Ls * 0.8 : uDbg < 4.5 ? Lg * 2.0 : E * 0.3;
  vec4 ap = aerial(-V, d); c = c * ap.a + ap.rgb;
  float sharp = 1.0 - 0.9 * smoothstep(30.0, 320.0, d);
  gl_FragColor = vec4(c, 2.0 + 0.45 * sharp);       // 2..2,45: feste Fläche (Nahbereich), siehe atmo.js VIS/COMP
}`;

// lineare Sichttiefe der Nah-Flächen (halbe Auflösung, Minimum aus 2×2) für den Punkt-Vertexshader
const DEPTH_FRAG = /* glsl */`
varying vec2 vUv; uniform sampler2D tDep; uniform vec2 uTex; uniform float uNear, uFar;
float lin(float d){ return uNear * uFar / (uFar - d * (uFar - uNear)); }
void main(){
  float a = texture2D(tDep, vUv + vec2(-0.5, -0.5) * uTex).x, b = texture2D(tDep, vUv + vec2(0.5, -0.5) * uTex).x;
  float c = texture2D(tDep, vUv + vec2(-0.5, 0.5) * uTex).x, d = texture2D(tDep, vUv + vec2(0.5, 0.5) * uTex).x;
  gl_FragColor = vec4(lin(min(min(a, b), min(c, d))), 0.0, 0.0, 1.0);
}`;
// Schattentiefe der Nah-Meshes; Verdecker (Kollision) innerhalb des Nahbereichs ausgespart (sonst Akne auf den echten Flächen)
const SHCLIP_VERT = 'varying vec3 vW; void main(){ vec4 w = modelMatrix * vec4(position, 1.0); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }';
const SHCLIP_FRAG = /* glsl */`${NAH_INSIDE_GLSL}
uniform vec3 uCamP; uniform float uNearCut;
varying vec3 vW; void main(){ if (nahInside(vW.xz) > 1.5 || distance(vW.xz, uCamP.xz) < uNearCut) discard; gl_FragColor = vec4(1.0); }`;

// quantisierte glTF-Attribute (meshopt/KHR_mesh_quantization) in Float32 wandeln, damit applyMatrix4 nicht übersteuert
function floatGeo(src) {
  const g = new THREE.BufferGeometry();
  for (const [k, a] of Object.entries(src.attributes)) {
    if (a.array instanceof Float32Array && !a.normalized) { g.setAttribute(k, a.clone()); continue; }
    const f = new Float32Array(a.count * a.itemSize);
    for (let i = 0; i < a.count; i++) for (let c = 0; c < a.itemSize; c++) f[i * a.itemSize + c] = a.getComponent(i, c);
    g.setAttribute(k, new THREE.BufferAttribute(f, a.itemSize));
  }
  if (src.index) g.setIndex(src.index.clone());
  return g;
}

export class Nahbereich {
  constructor(renderer, pc, atmo, base = 'assets/city/nah/') {
    this.r = renderer; this.pc = pc; this.atmo = atmo; this.base = base;
    this.scene = new THREE.Scene(); this.scene.name = 'Nahbereich'; window.__nah = this;   // Konsole/Tests: __nah.probe, PROBE
    this.ready = false; this.tiles = []; this.mats = []; this.world = null; this._wDone = new Set(); this._wMat = new Map();
    this.uWindT = { value: 0 };   // Zeit für den Windschwung der Bäume
    const a = pc.au;
    Object.assign(a, {
      uNahOn: { value: 0 }, uNahD: { value: null },
      uNahFadeW: { value: NAH.fadeW }, uOcc: { value: null }, uOccG: { value: new THREE.Vector3(-86, -86, 172) },
      uShTexN: { value: null }, uShMN: { value: new THREE.Matrix4() }, uShTN: { value: 1 / NAH.fineSize }, uShBN: { value: 0 }, uShOnN: { value: 0 },
      uGiK: { value: 1 }, uEmisK: { value: 1 }, uNahDbg: { value: 0 },
      uKey: { value: 1.2 }, uFill: { value: 0.95 },   // Licht-Balance: direkte Sonne stärker, Himmel/Umgebung schwächer -> plastischer (2026-11-24)
      uTreeMask: { value: null }, uTreeOn: { value: 0 }, uTreeG: { value: new THREE.Vector3(-1024, -1024, 2) },
      // Spiegelungs-Sonde (2026-11-26, GTA-Look): Würfelbild der Nah-Flächen um die Kamera, Kugel-Parallaxe mit Radius uEnvR
      uEnv: { value: null }, uEnvOn: { value: 0 }, uEnvP: { value: new THREE.Vector3() }, uEnvR: { value: PROBE.r },
    });
    this.rtD = new THREE.WebGLRenderTarget(2, 2, { type: THREE.HalfFloatType, depthBuffer: false, generateMipmaps: false,
      minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter });
    a.uNahD.value = this.rtD.texture;
    this.mDepth = new THREE.ShaderMaterial({ vertexShader: QUAD_VERT,
      fragmentShader: DEPTH_FRAG, depthTest: false, depthWrite: false, toneMapped: false,
      uniforms: { tDep: { value: null }, uTex: { value: new THREE.Vector2() }, uNear: { value: 0.1 }, uFar: { value: 1000 } } });
    this.quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), this.mDepth); this.quad.frustumCulled = false;
    this.qcam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
    this.shClip = new THREE.ShaderMaterial({ vertexShader: SHCLIP_VERT, fragmentShader: SHCLIP_FRAG, side: THREE.DoubleSide, colorWrite: false,
      uniforms: { uOcc: a.uOcc, uOccG: a.uOccG, uCamP: a.uCam, uNearCut: { value: 0 } } });
    this.occData = new Uint8Array(64 * 64 * 4);
    this.occTex = new THREE.DataTexture(this.occData, 64, 64, THREE.RGBAFormat); this.occTex.magFilter = this.occTex.minFilter = THREE.NearestFilter; this.occTex.needsUpdate = true;
    a.uOcc.value = this.occTex;
    this.shMat = new THREE.MeshBasicMaterial({ colorWrite: false, side: THREE.DoubleSide });
    this.casterScene = new THREE.Scene();
    this.fine = null;
    this.gl = new GLTFLoader(); this.gl.setMeshoptDecoder(MeshoptDecoder);
    this.TL = new THREE.TextureLoader();
    this.aniso = Math.min(8, this.r.capabilities.getMaxAnisotropy());
    reloadOnContextRestore(renderer);   // freigegebene Geometrie + R8-Lightmaps lassen sich nach Kontextverlust nicht neu hochladen
  }

  // gebackene Kacheln: index.json (mehrere) oder nah.json (eine); nach Entfernung zum Start geladen
  async load(center = new THREE.Vector3()) {
    let tiles;
    const ri = await fetch(this.base + 'index.json', { cache: 'no-cache' });
    if (ri.ok) tiles = (await ri.json()).tiles;
    else tiles = [{ name: '', json: 'nah.json' }];
    const a = this.pc.au;
    // Gesamtrechteck der gebackenen Kacheln (Übergang zu den ungebackenen Welt-Meshes am Rand)
    const dist = (t) => t.box ? Math.hypot(Math.max(t.box[0] - center.x, 0, center.x - t.box[2]), Math.max(t.box[1] - center.z, 0, center.z - t.box[3])) : 0;
    tiles.sort((p, q) => dist(p) - dist(q));
    for (const t of tiles) {
      if (dist(t) > NAH.loadDist) continue;
      try { await this._loadTile(t); } catch (e) { console.warn('Nahbereich: Kachel', t.name, e); continue; }
      if (!this.ready) {
        this.ready = true; a.uNahOn.value = 1;
      }
      this._markOcc(this.tiles[this.tiles.length - 1].idx);
      this._cullWorld();
      this._rebuildCaster();
    }
    this.tris = this.scene.children.reduce((s, m) => s + (m.geometry.index ? m.geometry.index.count : m.geometry.attributes.position.count) / 3, 0);
    console.log(`Nahbereich: ${this.tiles.length} Kacheln, ${this.scene.children.length} Meshes, ${(this.tris / 1e6).toFixed(2)} M Dreiecke`);
    return this;
  }

  async _loadTile(t) {
    const dir = this.base + (t.json.includes('/') ? t.json.slice(0, t.json.lastIndexOf('/') + 1) : '');
    const r = await fetch(this.base + t.json, { cache: 'no-cache' });
    if (!r.ok) throw new Error('fehlt ' + t.json);
    const idx = await r.json();
    if (!this.giSun) this.giSun = new THREE.Vector3().fromArray(idx.sunDir || [0, 1, 0]);
    const lmTex = (url) => new Promise((res, rej) => this.TL.load(dir + url, (tx) => {
      tx.colorSpace = THREE.NoColorSpace; tx.flipY = false; tx.generateMipmaps = false;     // keine Mipmaps: Inseln bluten sonst ineinander
      tx.minFilter = THREE.LinearFilter; tx.magFilter = THREE.LinearFilter; res(tx); }, undefined, rej));
    const vc = new Set(idx.vcMaterials || []);
    const geos = [];
    await Promise.all(idx.parts.map(async (p) => {
      const [g, sky, gi, sun0] = await Promise.all([this.gl.loadAsync(dir + p.glb), lmTex(p.sky), lmTex(p.gi), p.sun ? lmTex(p.sun) : null]);
      const sun = sun0 ? this._toRed(sun0) : null;
      await this._keyTextures(g);
      g.scene.updateMatrixWorld(true);
      g.scene.traverse((o) => {
        if (!o.isMesh) return;
        const geo = o.geometry;
        if (!geo.attributes.uv1) { console.warn('Nahbereich: keine Lightmap-UV', p.glb, o.name); return; }
        geo.setAttribute('lmuv', geo.attributes.uv1);
        const om = o.material;
        const useVC = !!geo.attributes.color && vc.has(om.name);
        if (useVC) geo.setAttribute('vcol', geo.attributes.color);
        const mat = this._material(om, { sky, gi, sun, useVC, skyMax: idx.sky?.max ?? 1.25, giMax: idx.gi?.max ?? 0.6, sunMax: idx.sunLM?.max ?? 1.1 });
        mat.depthWrite = false;              // Tiefe kommt aus dem Vorpass (draw), Hauptdurchgang nur noch Farbe
        const m = new THREE.Mesh(geo, mat); m.name = o.name; m.matrixAutoUpdate = false;
        m.matrix.copy(o.matrixWorld); m.matrixWorld.copy(o.matrixWorld);
        m.userData.mat = mat; m.userData.pre = mat.userData.pre;
        this.scene.add(m);
        // Positionen sind quantisiert (Int16 normiert + Knotenmaßstab): erst nach Float wandeln, dann transformieren
        const pa = geo.attributes.position, pf = new Float32Array(pa.count * 3);
        for (let i = 0; i < pa.count; i++) { pf[i * 3] = pa.getX(i); pf[i * 3 + 1] = pa.getY(i); pf[i * 3 + 2] = pa.getZ(i); }
        // indiziert lassen (ohne Index: fortlaufender Index) – gleiche Dreiecke wie toNonIndexed, aber ~1/3 des Speichers
        const sg = new THREE.BufferGeometry(); sg.setAttribute('position', new THREE.BufferAttribute(pf, 3));
        sg.setIndex(geo.index ? geo.index.clone() : new THREE.BufferAttribute(Uint32Array.from({ length: pa.count }, (_, i) => i), 1));
        sg.applyMatrix4(o.matrixWorld); geos.push(sg);
        if (!KEEP_CPU) releaseAfterUpload(geo);   // CPU-Kopie nach dem Upload freigeben (Cycles-Punkte lesen sie noch)
      });
    }));
    // Schattenwerfer der Kachel: ein Mesh (wenige Draw-Calls in den Kaskaden)
    if (geos.length) {
      const caster = new THREE.Mesh(releaseAfterUpload(mergeGeometries(geos, false)), this.shMat); caster.matrixAutoUpdate = false; caster.frustumCulled = false;
      this.casterScene.add(caster);
    }
    this.tiles.push({ ...t, idx });
  }
  // Kachel als belegt markieren (Zellen des 172-m-Rasters, das die Kachelbox überdeckt)
  _markOcc(idx) {
    const G = this.pc.au.uOccG.value, b = idx.box; if (!b) return;
    for (let i = Math.round((b[0] - G.x) / G.z); i < Math.round((b[2] - G.x) / G.z); i++)
      for (let k = Math.round((b[1] - G.y) / G.z); k < Math.round((b[3] - G.y) / G.z); k++) {
        const u = i + 32, v = k + 32; if (u < 0 || v < 0 || u > 63 || v > 63) continue;
        this.occData[(v * 64 + u) * 4] = 255;
      }
    this.occTex.needsUpdate = true;
  }
  occupied(x, z) { const G = this.pc.au.uOccG.value, u = Math.floor((x - G.x) / G.z) + 32, v = Math.floor((z - G.y) / G.z) + 32;
    return u >= 0 && v >= 0 && u < 64 && v < 64 && this.occData[(v * 64 + u) * 4] > 0; }
  _rebuildCaster() { if (this.atmo.sh) for (const C of this.atmo.sh) C.c.set(1e9, 0, 0); if (this.fine) this.fine.c.set(1e9, 0, 0); }

  _material(om, { sky = null, gi = null, sun = null, useVC = false, skyMax = 1.25, giMax = 0.6, sunMax = 1.1, world = false,
    tree = false, leaf = false, impostor = null } = {}) {
    const a = this.pc.au;
    const name = om.name || '';
    const glass = GLASS.test(name) || !!(om.userData && om.userData.glass) || (om.transparent && om.opacity < 0.6 && !om.map);
    const light = LIGHT.test(name) && om.emissive && om.emissive.getHSL({}).l > 0.05;
    const map = this._sameTex(om.map), nmap = this._sameTex(om.normalMap);
    if (map) { map.anisotropy = this.aniso; }
    const defines = {};
    if (map) defines.USE_MAP = '';
    if (nmap) defines.USE_NMAP = '';
    const det = this._detailFor(name, !!map, glass);   // Glas nur mit eigener Regel (glas: true -> nur Relief/Rauheit, js/pbr.js)
    if (det) defines.USE_DET = '';
    if (useVC) defines.USE_VC = '';
    if (world) defines.NO_LM = '';
    if (sun && !world) defines.USE_SUNLM = '';
    if ((om.alphaTest > 0 || om.transparent) && map) defines.ALPHA_TEST = '';
    if (tree) { defines.TREE = ''; if (TREES.wind) defines.WIND = ''; }
    if (leaf) { defines.LEAF = ''; if (map) defines.ALPHA_TEST = ''; }
    if (impostor) { defines.IMPOSTOR = ''; defines.ALPHA_TEST = ''; delete defines.USE_NMAP; delete defines.TREE; delete defines.USE_DET; }
    const col = om.color ? om.color.clone() : new THREE.Color(1, 1, 1);
    const m = new THREE.ShaderMaterial({
      vertexShader: VERT, fragmentShader: FRAG, defines, side: THREE.DoubleSide, toneMapped: false,
      uniforms: {
        uCam: a.uCam, uSkyUp: a.uSkyUp, uSkySide: a.uSkySide, uBounce: a.uBounce, uSkyZen: a.uSkyZen, uSkyHor: a.uSkyHor,
        uWet: a.uWet, uNight: a.uNight, uWinK: a.uWinK, uLampK: a.uLampK, uLampTex: a.uLampTex, uLampC: a.uLampC,
        uFogAmb: a.uFogAmb, uSunDir: a.uSunDir, uSunCol: a.uSunCol, uFogD: a.uFogD, uFogH: a.uFogH, uHaze: a.uHaze, uSunFog: a.uSunFog, uCamY: a.uCamY, uSkyTex: a.uSkyTex,
        uShTex0: a.uShTex0, uShTex1: a.uShTex1, uShM0: a.uShM0, uShM1: a.uShM1, uShOn: a.uShOn, uShT0: a.uShT0, uShT1: a.uShT1, uShB0: a.uShB0, uShB1: a.uShB1,
        uFigTex: a.uFigTex, uFigM: a.uFigM, uFigOn: a.uFigOn, uFigR: a.uFigR,
        uShTexN: a.uShTexN, uShMN: a.uShMN, uShTN: a.uShTN, uShBN: a.uShBN, uShOnN: a.uShOnN,
        uGiK: a.uGiK, uKey: a.uKey, uFill: a.uFill, uEmisK: a.uEmisK, uDbg: a.uNahDbg, uOcc: a.uOcc, uOccG: a.uOccG, uFadeW: a.uNahFadeW,
        uEnv: a.uEnv, uEnvOn: a.uEnvOn, uEnvP: a.uEnvP, uEnvR: a.uEnvR,
        uSkyMax: { value: skyMax }, uGiMax: { value: giMax },
        tSky: { value: sky }, tGi: { value: gi }, tSun: { value: sun }, uSunMax: { value: sunMax }, tMap: { value: map }, tNorm: { value: nmap },
        uColor: { value: new THREE.Vector3(col.r, col.g, col.b) },
        uRough: { value: glass ? 0.05 : (om.roughness ?? 0.9) * (om.roughnessMap ? 0.9 : 1) },
        uMetal: { value: glass ? 0 : (om.metalness ?? 0) },
        uGlass: { value: glass ? 1 : 0 }, uLight: { value: light ? 1 : 0 },
        uEmis: { value: om.emissive ? new THREE.Vector3(om.emissive.r, om.emissive.g, om.emissive.b).multiplyScalar(om.emissiveIntensity ?? 1) : new THREE.Vector3() },
        uNScale: { value: om.normalScale ? om.normalScale.x : 1 },
        tDetD: { value: det ? det.d : null }, tDetN: { value: det ? det.n : null }, tDetR: { value: det ? det.r : null },
        uDet: { value: det ? det.u : new THREE.Vector4(1, 1, 0, 0) },
        uWindT: this.uWindT,
        uImp: { value: impostor ? impostor.u : new THREE.Vector4(8, 1, 1, 0.5) }, uImpRow: { value: impostor ? impostor.row : 0 },
      },
    });
    // Tiefen-Zwilling für den Vorpass: gleicher Quelltext + DEPTH_PRE, dieselben Uniforms, keine Farbe (js/pbr.js patcht nur m)
    m.userData.pre = new THREE.ShaderMaterial({ vertexShader: VERT, fragmentShader: FRAG, defines: { ...defines, DEPTH_PRE: '' },
      side: THREE.DoubleSide, colorWrite: false, toneMapped: false, uniforms: m.uniforms });
    this.mats.push(m);
    return m;
  }

  // Texturen mit demselben Bild (dank Bild-Cache in js/speicher.js über alle Kachel-/Stadt-GLBs dasselbe Objekt) nur einmal
  // auf die GPU: erste Textur mit gleichem Bild und gleichen Abtast-Einstellungen wiederverwenden (der Shader nutzt vUv direkt,
  // Textur-Transformationen spielen keine Rolle)
  // Eingebettete Bilder der Kachel-GLBs haben keinen gemeinsamen URL: dort zählt der Inhalts-Schlüssel (_keyTextures);
  // 1196 eingebettete Bilder der Kacheln sind nur 129 verschiedene -> Albedo-Texturspeicher ~1/9
  _sameTex(t) {
    if (!t || !t.image) return t || null;
    const list = this._texByImg || (this._texByImg = new Map()), key = t.userData.imgKey || t.image;
    const same = list.get(key) || [];
    const hit = same.find((x) => x.colorSpace === t.colorSpace && x.flipY === t.flipY && x.wrapS === t.wrapS && x.wrapT === t.wrapT
      && x.minFilter === t.minFilter && x.magFilter === t.magFilter && x.generateMipmaps === t.generateMipmaps);
    if (hit) return hit;
    same.push(t); list.set(key, same);
    return t;
  }
  // Sonnen-Lightmap: der Shader liest nur .r -> auf der GPU als 1-Kanal-Textur (R8, 16 statt 64 MB je 4096²-Atlas).
  // Kopie per Vollbild-Durchgang Texel für Texel (Nearest, gleiche Größe): Werte bitgleich, Filterung beim Lesen wie zuvor (linear).
  _toRed(tex) {
    const w = tex.image && tex.image.width, h = tex.image && tex.image.height;
    if (!w || !h) return tex;
    const rt = new THREE.WebGLRenderTarget(w, h, { format: THREE.RedFormat, type: THREE.UnsignedByteType, depthBuffer: false,
      generateMipmaps: false, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter });
    if (!this.mRed) this.mRed = new THREE.ShaderMaterial({ vertexShader: QUAD_VERT, depthTest: false, depthWrite: false, toneMapped: false,
      uniforms: { t: { value: null } }, fragmentShader: 'uniform sampler2D t; varying vec2 vUv; void main(){ gl_FragColor = vec4(texture2D(t, vUv).r, 0.0, 0.0, 1.0); }' });
    tex.minFilter = tex.magFilter = THREE.NearestFilter;
    this.mRed.uniforms.t.value = tex; this.quad.material = this.mRed;
    const r = this.r, prev = r.getRenderTarget();
    r.setRenderTarget(rt); r.render(this.quad, this.qcam); r.setRenderTarget(prev);
    this.quad.material = this.mDepth; this.mRed.uniforms.t.value = null;
    tex.dispose();
    return rt.texture;
  }
  // Inhalts-Schlüssel (Länge + zwei 32-Bit-Hashes der kodierten Bilddaten) je Textur eines geladenen GLB
  async _keyTextures(gltf) {
    const P = gltf.parser, J = P && P.json; if (!J || !J.images) return;
    const jobs = [];
    for (const [obj, ref] of P.associations) {
      if (!obj || !obj.isTexture || !ref || ref.textures === undefined) continue;
      const td = J.textures[ref.textures] || {}, ex = td.extensions || {};
      const im = J.images[td.source ?? ex.EXT_texture_webp?.source ?? ex.KHR_texture_basisu?.source];
      if (!im) continue;
      if (im.uri) { obj.userData.imgKey = 'u:' + im.uri; continue; }
      if (im.bufferView === undefined) continue;
      jobs.push(P.getDependency('bufferView', im.bufferView).then((buf) => {
        const b = new Uint8Array(buf); let h1 = 0x811c9dc5, h2 = 5381;
        for (let i = 0; i < b.length; i++) { h1 = Math.imul(h1 ^ b[i], 16777619); h2 = (Math.imul(h2, 33) + b[i]) | 0; }
        obj.userData.imgKey = `b:${b.length}:${h1 >>> 0}:${h2 >>> 0}`;
      }));
    }
    await Promise.all(jobs);
  }

  // Hochrealistische PBR-Oberflächen (Poly Haven) je Materialname: js/pbr.js (Zuordnung assets/textures/polyhaven/materialien.json,
  // Quelle pipeline/kroepcke_cycles/materialien.json); ersetzt den USE_DET-Block des Shaders je Material (Albedo/Relief/Rauheit)
  _detailFor(name, hasMap, glass = false) {
    return pbrDetail(this, name, hasMap, glass);
  }

  // ungebackene Stadt: Sicht-Meshes der Welt (world.js) bekommen denselben Shader (ohne Lightmap); Karten-Bäume -> Ebene 5
  // Welt-Sichtmeshes werfen im Umkreis selbst Schatten (Kollisionskästen liegen oft über den echten Dächern -> sonst ganze Dächer im Schatten)
  attachWorld(world) { this.world = world; this.shClip.uniforms.uNearCut.value = 560; }
  _renderWorldCasters(cam) {
    if (!this.world || !this.world.root) return;
    this._adoptWorld();
    // nur Tiefe (eigene Szene mit Ersatzmaterial): die Welt-Shader lesen selbst die Schattenkarten -> sonst Rückkopplung
    if (!this.wScene) { this.wScene = new THREE.Scene(); this.wScene.overrideMaterial = this.shMat; }
    const W = this.world.root, p = W.parent, v = W.visible; W.visible = true;
    this.wScene.add(W); this.r.render(this.wScene, cam); if (p) p.add(W); W.visible = v;
  }
  _adoptWorld() {
    const W = this.world; if (!W || !W.chunks) return;
    if (this._nChunks === W.chunks.length) return;
    this._nChunks = W.chunks.length;
    for (const c of W.chunks) {
      if (this._wDone.has(c.root)) continue;
      this._wDone.add(c.root);
      c.root.traverse((o) => {
        if (!o.isMesh) return;
        const mats = [].concat(o.material);
        const nm = (o.name || '') + ' ' + (o.parent?.name || '') + ' ' + mats.map((m) => m?.name || '').join(' ');
        if (TREE.test(nm) && !KEEP.test(nm)) { o.layers.set(5); o.userData.tree = true; return; }
        o.userData.keep = KEEP.test(nm);
        const geo = o.geometry;
        const useVC = !!geo.attributes.color && mats.some((m) => m && m.vertexColors);
        if (useVC && !geo.attributes.vcol) geo.setAttribute('vcol', geo.attributes.color);
        const conv = (m) => {
          const k = m.uuid + (useVC ? 'v' : '');   // Kübelpflanzen (keep) teilen sich das Material – sie bleiben nur bei _cullWorld drin
          if (!this._wMat.has(k)) this._wMat.set(k, this._material(m, { useVC, world: true }));
          return this._wMat.get(k);
        };
        this._lampsFrom(o);
        o.userData.origMat = o.material;
        o.material = Array.isArray(o.material) ? o.material.map(conv) : conv(o.material);
        (this._wMeshes || (this._wMeshes = [])).push({ o, box: new THREE.Box3().setFromObject(o) });
      });
    }
    this._cullWorld();
  }
  // Nachtlicht ohne Punktwolke: Leuchtenköpfe (Materialien lamp_glow, Globusleuchten, …) als Lampen-Orte für atmo.updateLamps
  _lampsFrom(o) {
    const LM = /lamp_glow|globusleu|lamp_glass|^light$|streetlight/i, mats = [].concat(o.material), g = o.geometry, pa = g.attributes.position;
    const whole = /furniture__Light|_leuchte/i.test(o.name || '');   // ganze Leuchten-Objekte (Rhino-Detailmodell)
    if (!pa || (!whole && !mats.some((m) => m && LM.test(m.name || '')))) return;
    const ranges = whole ? [[0, g.index ? g.index.count : pa.count]] : Array.isArray(o.material) ? g.groups.filter((gr) => LM.test(o.material[gr.materialIndex]?.name || '')).map((gr) => [gr.start, gr.start + gr.count])
      : [[0, g.index ? g.index.count : pa.count]];
    const v = new THREE.Vector3(), M = new THREE.Matrix4(), acc = this._lampAcc || (this._lampAcc = new Map());
    const inst = o.isInstancedMesh ? o.count : 1;
    for (let k = 0; k < inst; k++) {
      if (o.isInstancedMesh) { o.getMatrixAt(k, M); M.premultiply(o.matrixWorld); } else M.copy(o.matrixWorld);
      for (const [a, b] of ranges) for (let i = a; i < b; i += 3) {
        v.fromBufferAttribute(pa, g.index ? g.index.getX(i) : i).applyMatrix4(M);
        const key = Math.floor(v.x / 2.5) + ',' + Math.floor(v.z / 2.5);
        const L = acc.get(key) || { x: 0, y: 0, z: 0, n: 0 }; L.x += v.x; L.y += v.y; L.z += v.z; L.n++; acc.set(key, L);
      }
    }
    const lamps = this.pc.lamps; lamps.clear();
    for (const [key, L] of acc) { if (L.y / L.n < 2) continue; const f = 20 / L.n;
      lamps.set(key, { x: L.x * f, y: L.y * f, z: L.z * f, n: 20, r: 250 * 20, g: 215 * 20, b: 160 * 20 }); }
    this.pc.lampsDirty = true;
  }

  // Welt-Meshes ganz innerhalb gebackener Kacheln (mit Rand für den Übergangsstreifen) gar nicht erst zeichnen
  _cullWorld() {
    const m = 1;   // Kachel deckt ihr ganzes Gebiet ab (kein Streifen mehr)
    for (const w of this._wMeshes || []) {
      const b = w.box;
      const inside = this.occupied(b.min.x - m, b.min.z - m) && this.occupied(b.max.x + m, b.min.z - m) && this.occupied(b.min.x - m, b.max.z + m) && this.occupied(b.max.x + m, b.max.z + m)
        && (b.max.x - b.min.x) < 160 && (b.max.z - b.min.z) < 160 && !w.o.userData.keep;
      const inScan = (this.splats || []).some((sp) => sp.box.containsBox(b));
      w.o.layers.set(inside || inScan ? 5 : 0);
    }
  }

  // Straßenbäume: belaubte BlenderKit-Bäume des TIB-Renders (pipeline/kroepcke_cycles/baeume_bk.py), Instanzen an den Standorten
  // aus baeume.json (Instanz = T(x, y0, z) · RotY(rot) · S(sx, sy, sx), identisch im Cycles-Bake). Detailstufen: nah (volle
  // Geometrie, Blatt-Alpha) / mittel (ausgedünnt) / weit (grob) / Impostor (8 Ansichten, Albedo + Normale + Himmelssicht);
  // Schatten in die Kaskaden mit Blatt-Alpha (mittel bis 45 m, weit bis TREES.schatten). Im gebackenen Gebiet stecken die
  // Baumschatten am Boden schon in der Sonnen-Lightmap. Punkte in den Kronen-Kreisen verwirft der Punkt-Shader (uTreeMask).
  async loadTrees() {
    const r = await fetch(this.base + 'baeume/baeume.json', { cache: 'no-cache' });
    if (!r.ok) return;
    const J = await r.json(), g = await this.gl.loadAsync(this.base + 'baeume/baeume.glb');
    if (J.lod) Object.assign(TREES, J.lod);
    const LODS = ['nah', 'mittel', 'weit'];
    const parts = {};
    g.scene.traverse((o) => { if (!o.isMesh) return; const m = o.name.match(/^var([0-9]+)_(nah|mittel|weit|fern)_?([a-z]*)/); if (!m) return;
      (parts[m[1] + m[2]] || (parts[m[1] + m[2]] = [])).push({ o, part: m[3] }); });
    const T = J.baeume, info = J.variantInfo || [];
    const R0 = (v) => info[v]?.einheitsRadius || J.einheitsRadius || 0.42;
    this.treeScene = new THREE.Scene(); this.treeCasterScene = new THREE.Scene();
    const Y = new THREE.Vector3(0, 1, 0);
    this.treeM = T.map((t) => {
      if (t.sx) return new THREE.Matrix4().compose(new THREE.Vector3(t.x, t.y0 ?? t.y, t.z), new THREE.Quaternion().setFromAxisAngle(Y, t.rot), new THREE.Vector3(t.sx, t.sy, t.sx));
      const h = Math.min(t.h, 15), rr = THREE.MathUtils.clamp(t.r, 0.3 * h, 0.45 * h) / R0(t.v);   // ältere kahle Bäume
      return new THREE.Matrix4().compose(new THREE.Vector3(t.x, t.y, t.z), new THREE.Quaternion().setFromAxisAngle(Y, t.rot), new THREE.Vector3(rr, h, rr));
    });
    this.treeT = T; this.treeIM = {};
    const mats = new Map(), cmats = new Map();
    const casterMat = (om, leaf) => {
      if (!leaf || !om.map) return this.shMat;
      if (!cmats.has(om)) cmats.set(om, new THREE.MeshBasicMaterial({ map: om.map, alphaTest: 0.5, side: THREE.DoubleSide, colorWrite: false }));
      return cmats.get(om);
    };
    const add = (key, im) => { im.count = 0; im.frustumCulled = false; im.instanceMatrix.setUsage(THREE.DynamicDrawUsage); (this.treeIM[key] || (this.treeIM[key] = [])).push(im); };
    for (let v = 0; v < J.varianten; v++) {
      const n = Math.max(T.filter((t) => t.v === v).length, 1);
      for (const lod of LODS) {
        for (const { o, part } of parts[v + lod] || []) {
          const leaf = part === 'laub';
          o.updateMatrixWorld(true);
          const gg = floatGeo(o.geometry).applyMatrix4(o.matrixWorld);   // quantisiert -> Float, Knotenmaßstab einrechnen
          const hasAov = !!gg.attributes._aov;
          if (hasAov) gg.setAttribute('aov', gg.attributes._aov);
          const mk = o.material.uuid + (hasAov ? 't' : '');
          if (!mats.has(mk)) mats.set(mk, this._material(o.material, { world: true, tree: hasAov, leaf }));
          const im = new THREE.InstancedMesh(gg, mats.get(mk), n); this.treeScene.add(im); add(v + lod, im);
          if (lod !== 'nah' && part !== 'zweig') {   // Schattenwerfer: mittel (nah) / weit (fern), Blätter mit Alpha
            const ic = new THREE.InstancedMesh(gg, casterMat(o.material, leaf), n); this.treeCasterScene.add(ic); add(v + 'cast' + lod, ic);
          }
        }
      }
    }
    // Impostor (ein Quad je Baum, Ansicht im Vertexshader gewählt)
    if (J.impostor) {
      const I = J.impostor, TL = this.TL;
      const ld = (f, srgb) => new Promise((res) => TL.load(this.base + 'baeume/' + f, (t) => {
        t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.anisotropy = this.aniso; t.generateMipmaps = true;
        t.minFilter = THREE.LinearMipmapLinearFilter; res(t); }, undefined, () => res(null)));
      const [tc, tn] = await Promise.all([ld(I.farbe, true), ld(I.normal, false)]);
      if (tc && tn) {
        const quad = new THREE.PlaneGeometry(1, 1);
        for (let v = 0; v < J.varianten; v++) {
          const n = Math.max(T.filter((t) => t.v === v).length, 1);
          const fm = { name: 'baum_impostor', map: tc, normalMap: tn, alphaTest: 0.5, color: new THREE.Color(1, 1, 1), roughness: 0.75, metalness: 0 };
          const mat = this._material(fm, { world: true, impostor: { u: new THREE.Vector4(I.frames, I.rows, I.ext, I.mitteY ?? 0.5), row: v } });
          add(v + 'imp', (() => { const im = new THREE.InstancedMesh(quad, mat, n); this.treeScene.add(im); return im; })());
        }
      }
    }
    // Maske der Kronen-Kreise für den Punkt-Shader (2 m/px, ±1024 m)
    const N = 1024, data = new Uint8Array(N * N * 4), G = this.pc.au.uTreeG.value;
    for (const t of T) {
      const cr = t.sx ? t.sx * R0(t.v) : t.r;
      const rr = (cr + 0.8) / G.z, cx = (t.x - G.x) / G.z, cz = (t.z - G.y) / G.z;
      for (let k = Math.floor(cz - rr); k <= Math.ceil(cz + rr); k++) for (let i = Math.floor(cx - rr); i <= Math.ceil(cx + rr); i++) {
        if (i < 0 || k < 0 || i >= N || k >= N || (i + 0.5 - cx) ** 2 + (k + 0.5 - cz) ** 2 > rr * rr) continue;
        data[(k * N + i) * 4] = 255;
      }
    }
    const tex = new THREE.DataTexture(data, N, N, THREE.RGBAFormat); tex.needsUpdate = true;
    this.pc.au.uTreeMask.value = tex; this.pc.au.uTreeOn.value = 1;
    this.trees = true; this._treeAt = new THREE.Vector3(1e9, 0, 0);
    console.log(`Bäume: ${T.length} Instanzen, ${J.varianten} Varianten, Stufen bis ${TREES.nah}/${TREES.mittel}/${TREES.weit}/${TREES.impostor} m`);
  }
  _treeLod() {
    const c = this.pc.au.uCam.value;
    if (c.distanceTo(this._treeAt) < 2.5) return;
    this._treeAt.copy(c);
    for (const k in this.treeIM) for (const im of this.treeIM[k]) im.count = 0;
    const put = (key, i) => { for (const im of this.treeIM[key] || []) im.setMatrixAt(im.count++, this.treeM[i]); };
    // Schattenwerfer-Stufe je Baum (0 keiner, 1 mittel, 2 weit): Kaskaden nur neu rendern, wenn sich daran etwas ändert
    // (vorher bei jedem LOD-Wechsel alle 2,5 m -> feine Kaskade + Kaskade 0 ständig neu, sichtbare Ruckler beim Gehen)
    const st = this._castSt || (this._castSt = new Uint8Array(this.treeT.length).fill(255));
    let castChanged = false;
    this.treeT.forEach((t, i) => {
      const d = Math.hypot(t.x - c.x, t.z - c.z);
      const cs = d > TREES.impostor ? 0 : d < 45 ? 1 : d < TREES.schatten ? 2 : 0;
      if (st[i] !== cs) { st[i] = cs; castChanged = true; }
      if (d > TREES.impostor) return;
      put(t.v + (d < TREES.nah ? 'nah' : d < TREES.mittel ? 'mittel' : d < TREES.weit ? 'weit' : 'imp'), i);
      if (cs === 1) put(t.v + 'castmittel', i); else if (cs === 2) put(t.v + 'castweit', i);
    });
    for (const k in this.treeIM) for (const im of this.treeIM[k]) im.instanceMatrix.needsUpdate = true;
    if (!castChanged) return;
    if (this.fine) this.fine.c.set(1e9, 0, 0);
    if (this.atmo.sh) this.atmo.sh[0].c.set(1e9, 0, 0);
  }

  // Eigene Scans als Gaussian Splats (statt feiner Punkte): web/assets/city/scans/<name>_splat.json + .ply (pipeline/scans/*_splat.py).
  // Spark speichert Mitten als float16 -> PLY relativ zum Ursprung, Mesh an den Ursprung. Welt-Meshes ganz im Scan-Bereich weg.
  async loadSplats(scene, names = ['steintor_eingang'], base = 'assets/city/scans/') {
    this.splats = [];
    for (const n of names) {
      try {
        const r = await fetch(base + n + '_splat.json', { cache: 'no-cache' }); if (!r.ok) continue;
        const j = await r.json();
        const m = new SplatMesh({ url: base + j.ply }); await m.initialized;
        m.position.fromArray(j.ursprung); m.layers.set(1); m.name = j.name || n; scene.add(m);
        m.updateMatrixWorld(true);
        let bb = new THREE.Box3(); try { bb.setFromObject(m); } catch { /* Spark ohne Geometrie-Box */ }
        if (bb.isEmpty() || bb.getSize(new THREE.Vector3()).length() > 80) bb = new THREE.Box3().setFromCenterAndSize(new THREE.Vector3().fromArray(j.ursprung), new THREE.Vector3(18, 12, 18));
        this.splats.push({ m, box: bb });
      } catch (e) { console.warn('Scan-Splats', n, e); }
    }
    this._cullWorld();
  }

  // Lichtstärken je Bild (GI an die aktuelle Sonnenhöhe anpassen, Lampen/Emission nachts)
  updateLights() {
    const a = this.pc.au, s = a.uSunDir.value;
    const gs = this.giSun || new THREE.Vector3(0, 0.6, 0);
    const ratio = THREE.MathUtils.clamp(Math.max(s.y, 0) / Math.max(gs.y, 0.05), 0, 1.6);
    a.uGiK.value = THREE.MathUtils.lerp(1, ratio, 0.6) * THREE.MathUtils.smoothstep(s.y, -0.02, 0.08);
    a.uEmisK.value = 0.12 * (this.atmo.pre || 1) * 0.15;
  }

  // nach dem Verdecker-Durchgang in rtMain: Flächen zeichnen (Kacheln + Welt), dann ihre Tiefe für den Punkt-Vertexshader
  // eine Seite der Spiegelungs-Sonde rendern (vor dem Hauptbild; Ziel danach wiederhergestellt)
  updateProbe(camera) {
    if (!PROBE.on) return;
    const a = this.pc.au, r = this.r;
    if (!this.probe) {
      const mk = () => new THREE.WebGLCubeRenderTarget(PROBE.res, { type: THREE.HalfFloatType, generateMipmaps: true,
        minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter, depthBuffer: true });
      this.probe = { rts: [mk(), mk()], front: 0, face: 6, pos: new THREE.Vector3(1e9, 0, 0), next: new THREE.Vector3(), t: 0,
        cam: null };
      this.probe.cam = new THREE.CubeCamera(0.25, 700, this.probe.rts[1]);
    }
    const P = this.probe, now = performance.now() / 1000;
    if (P.face >= 6) {
      const cp = a.uCam.value;
      if (cp.distanceTo(P.pos) < PROBE.move && now - P.t < PROBE.every) return;
      P.next.copy(cp); P.face = 0;
    }
    const back = P.rts[1 - P.front], cc = P.cam;
    if (cc.coordinateSystem !== r.coordinateSystem) { cc.coordinateSystem = r.coordinateSystem; cc.updateCoordinateSystem(); }
    cc.position.copy(P.next); cc.updateMatrixWorld(true);
    const fc = cc.children[P.face], rt = r.getRenderTarget(), ac = r.autoClear;
    const cc0 = r.getClearColor(new THREE.Color()), ca0 = r.getClearAlpha();
    const camSave = a.uCam.value.clone(); a.uCam.value.copy(P.next);
    back.texture.generateMipmaps = P.face === 5;
    r.autoClear = false; r.setRenderTarget(back, P.face); r.setClearColor(0x000000, 0); r.clear();
    const m = fc.layers.mask; fc.layers.set(0);
    if (this.ready) {
      const ch = this.scene.children;
      for (const o of ch) o.material = o.userData.pre;
      r.render(this.scene, fc);
      for (const o of ch) o.material = o.userData.mat;
      r.render(this.scene, fc);
    }
    if (this.trees) r.render(this.treeScene, fc);
    if (this.world && this.world.root) { const W = this.world.root, v = W.visible; W.visible = true; r.render(W, fc); W.visible = v; }
    fc.layers.mask = m;
    back.texture.generateMipmaps = false;
    a.uCam.value.copy(camSave);
    r.setClearColor(cc0, ca0); r.autoClear = ac; r.setRenderTarget(rt);
    if (++P.face === 6) {         // fertig: Ziele tauschen
      P.front = 1 - P.front; P.pos.copy(P.next); P.t = now;
      a.uEnv.value = P.rts[P.front].texture; a.uEnvP.value.copy(P.next); a.uEnvOn.value = 1;
      cc.renderTarget = P.rts[1 - P.front];
    }
  }

  draw(camera) {
    if (!this.ready && !this.world) return;
    const r = this.r, rt = r.getRenderTarget();
    this.updateLights();
    this.uWindT.value = this.windT ?? performance.now() / 1000;
    this.updateProbe(camera);
    const m = camera.layers.mask; camera.layers.set(0);
    if (this.ready) {
      // Kacheln: erst nur Tiefe (billig), dann Farbe mit depthWrite aus -> die teure Schattierung läuft je Pixel nur einmal
      const ch = this.scene.children;
      for (const o of ch) o.material = o.userData.pre;
      r.render(this.scene, camera);
      for (const o of ch) o.material = o.userData.mat;
      r.render(this.scene, camera);
    }
    if (this.trees) { this._treeLod(); r.render(this.treeScene, camera); }
    if (this.world && this.world.root) {
      this._adoptWorld();
      const W = this.world.root, v = W.visible; W.visible = true;
      r.render(W, camera); W.visible = v;
    }
    camera.layers.mask = m;
    this.pc.au.uNahOn.value = 1;
    const w = Math.max(1, rt.width >> 1), h = Math.max(1, rt.height >> 1);
    if (this.rtD.width !== w || this.rtD.height !== h) this.rtD.setSize(w, h);
    const u = this.mDepth.uniforms;
    u.tDep.value = rt.depthTexture; u.uTex.value.set(1 / rt.width, 1 / rt.height); u.uNear.value = camera.near; u.uFar.value = camera.far;
    r.setRenderTarget(this.rtD); r.render(this.quad, this.qcam);
    r.setRenderTarget(rt);
    this.atmo.flushSky();   // Himmel jetzt auf die noch leeren Pixel (vor Cycles-Punkten und Partikeln, die ihn lesen bzw. darauf mischen)
  }

  // Schattenkaskaden: Verdecker (Kollision) im gebackenen Bereich aussparen, Kachel-Meshes dazu
  renderCasters(occScene, cam) {
    const prev = occScene.overrideMaterial; occScene.overrideMaterial = this.shClip;
    this.r.render(occScene, cam); occScene.overrideMaterial = prev;
    this._renderWorldCasters(cam);
    if (this.ready) this.r.render(this.casterScene, cam);
    if (this.trees) this.r.render(this.treeCasterScene, cam);
  }

  // feine Kaskade (Kachel-Meshes, ~1,3 cm/Texel) um die Kamera, in Blickrichtung vorgeschoben
  updateFine(camera) {
    const a = this.pc.au, sd = a.uSunDir.value;
    if (!this.ready || !camera || sd.y < 0.02 || (this.atmo.night || 0) > 0.5) { a.uShOnN.value = 0; return; }
    const cam = a.uCam.value, H = NAH.fineHalf;
    if (!(this.occupied(cam.x, cam.z) || this.occupied(cam.x + H, cam.z) || this.occupied(cam.x - H, cam.z) || this.occupied(cam.x, cam.z + H) || this.occupied(cam.x, cam.z - H))) { a.uShOnN.value = 0; return; }
    if (!this.fine) {
      const S = NAH.fineSize, rt = new THREE.WebGLRenderTarget(S, S, { depthBuffer: true, generateMipmaps: false });
      rt.depthTexture = new THREE.DepthTexture(S, S); rt.depthTexture.type = THREE.UnsignedIntType;
      rt.depthTexture.minFilter = rt.depthTexture.magFilter = THREE.NearestFilter;
      this.fine = { rt, cam: new THREE.OrthographicCamera(), c: new THREE.Vector3(1e9, 0, 0), sun: new THREE.Vector3(), fwd: new THREE.Vector3(), want: new THREE.Vector3(), p: new THREE.Vector3() };
      a.uShTexN.value = rt.depthTexture; a.uShTN.value = 1 / S;
    }
    const F = this.fine, half = H, range = 420;
    const fwd = camera.getWorldDirection(F.fwd); fwd.y = 0; if (fwd.lengthSq() < 1e-6) fwd.set(0, 0, -1); fwd.normalize();
    const want = F.want.copy(cam).addScaledVector(fwd, half * 0.55);
    if (F.sun.distanceTo(sd) < 1e-4 && Math.hypot(want.x - F.c.x, want.z - F.c.z) < half * 0.3 && Math.abs(want.y - F.c.y) < 10) { a.uShOnN.value = 1; return; }
    F.sun.copy(sd); F.c.copy(want);
    const o = F.cam;
    o.left = -half; o.right = half; o.top = half; o.bottom = -half; o.near = 1; o.far = range;
    o.position.copy(want).addScaledVector(sd, range * 0.5); o.up.set(0, 1, 0); if (Math.abs(sd.y) > 0.99) o.up.set(0, 0, 1);
    o.lookAt(want); o.updateMatrixWorld();
    const tex = 2 * half / F.rt.width, p = F.p.copy(want).applyMatrix4(o.matrixWorldInverse);
    p.x = Math.round(p.x / tex) * tex; p.y = Math.round(p.y / tex) * tex; p.applyMatrix4(o.matrixWorld);
    o.position.copy(p).addScaledVector(sd, range * 0.5); o.lookAt(p); o.updateMatrixWorld(); o.updateProjectionMatrix();
    const r = this.r, prevRT = r.getRenderTarget();
    r.setRenderTarget(F.rt); r.clear(); r.render(this.casterScene, o); this._renderWorldCasters(o); if (this.trees) r.render(this.treeCasterScene, o); r.setRenderTarget(prevRT);
    a.uShMN.value.multiplyMatrices(o.projectionMatrix, o.matrixWorldInverse);
    a.uShBN.value = 0.02 / (range - 1);
    a.uShOnN.value = 1;
  }
}
