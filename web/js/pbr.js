// Hochrealistische PBR-Oberflächen für den Atmosphäre-Modus (Flächen in js/nahbereich.js).
// Zuordnung Material -> Poly-Haven-Set (CC0) aus assets/textures/polyhaven/materialien.json
// (Quelle: pipeline/kroepcke_cycles/materialien.json, Texturen: pipeline/kroepcke_cycles/pbr_texturen.py).
//
// Je Set zwei Texturen: <id>_diff_<k>k.webp (sRGB-Albedo inkl. AO) und <id>_nr_<k>k.jpg (R,G = Normal-XY OpenGL, B = Rauheit).
// Projektion ohne UVs in Weltkoordinaten, je Fläche entlang ihrer eigenen Ebene (Fassaden in beliebiger Ausrichtung ohne
// Verzerrung, Dachschrägen in Falllinie, Boden in X/Z) -> 2 Texturzugriffe je Pixel (4 im Übergang des Anti-Kachel-Versatzes).
// Gradienten analytisch (textureGrad) -> Mipmaps + Anisotropie greifen auch an Flächenkanten, kein Flimmern, keine Nahtlinien.
// Modi: ersetzen (Albedo aus der Textur), faerben (Struktur aus der Textur, mittlere Farbe aus dem Stadtmodell),
// detail (Albedo des Stadtmodells, nur Helligkeitsmuster/Relief/Rauheit). In der Ferne weich ausgeblendet.
// Einbau: Nahbereich._detailFor ruft pbrDetail(this, name, hasMap); der Fragment-Shader-Block USE_DET wird je Material ersetzt.
// URL: &nopbr = aus, &pbrq=1|2|4 = höchste Texturauflösung in k (Standard 2), &pbrregeln=<datei>.json = andere Regeldatei aus assets/textures/polyhaven/ (A/B). Konsole: __pbr.an(false|true), __pbr.info().
import * as THREE from 'three';

const BASE = 'assets/textures/polyhaven/';
const P = new URLSearchParams(location.search);
const OFF = P.has('nopbr');
const QMAX = Math.max(1, Math.min(4, Number(P.get('pbrq')) || 2));   // Standard 2k (nur wo die Regel es will), 4k nur mit &pbrq=4

// Regeln + Set-Metadaten vorab laden (klein); Texturen erst bei Bedarf
let RULES = [], SETS = {};
if (!OFF) {
  try {
    const r = await fetch(BASE + (/^[\w-]+\.json$/.test(P.get('pbrregeln') || '') ? P.get('pbrregeln') : 'materialien.json'), { cache: 'no-cache' });   // &pbrregeln=<datei>.json: A/B-Vergleich
    if (r.ok) RULES = (await r.json()).filter((x) => x && x.match && x.set).map((x) => ({ ...x, re: new RegExp(x.match, 'i') }));
    const ids = [...new Set(RULES.map((x) => x.set))];
    await Promise.all(ids.map(async (s) => {
      try { const q = await fetch(s + '/pbr.json', { cache: 'no-cache' }); if (q.ok) SETS[s] = await q.json(); } catch { /* Set fehlt */ }
    }));
    RULES = RULES.filter((x) => SETS[x.set]);
  } catch (e) { console.warn('PBR: materialien.json', e); RULES = []; }
}

const MODE = { detail: 0, faerben: 1, ersetzen: 2 };
const TEX = new Map();          // set@k -> { d, n, ready, onReady[] }
const RULE_STATE = new Map();   // Regel -> { det, uni }
const U2R = new WeakMap();      // det.u (Vector4) -> Regelzustand
const MAPMEAN = new WeakMap();  // Bild -> Vector3 (mittlere lineare Farbe der Modelltextur)
const stats = { materials: 0, patched: 0, failed: 0, sets: new Set() };
const NAMES = new Map();      // Materialname -> { n: Anzahl, set: Set-Ordner | null, glas } (Bestandsaufnahme, __pbr.info().namen)

const GLSL_HEAD = /* glsl */`
uniform vec4 uPbrM, uPbrC, uPbrF, uPbrX, uPbrW, uPbrG; uniform vec3 uPbrMap; uniform sampler2D uPbrHf;
float pbrH(vec2 p){ vec3 q = fract(vec3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
float pbrN(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
  return mix(mix(pbrH(i), pbrH(i + vec2(1.0, 0.0)), f.x), mix(pbrH(i + vec2(0.0, 1.0)), pbrH(i + vec2(1.0, 1.0)), f.x), f.y); }
`;
// ersetzt den Block "#ifdef USE_DET … #endif" in nahbereich.js (FRAG). Verfügbar dort: base, n, ng, d, vW, detR, uRough, uColor, vCol, uCamY.
const GLSL_BLOCK = /* glsl */`#ifdef USE_DET
  {
    // PBR (js/pbr.js): uPbrM = (Modus 0 detail/1 färben/2 ersetzen, Anteil, Relief, an), uPbrC = (Albedo-Faktor rgb, Rauheit-Anteil),
    // uPbrF = (Ausblenden Start, Ende, Anti-Kachel + 2·gedreht, Anteil Modelltextur-Muster), uPbrX = (Rauheit Faktor, Versatz, Makro-Variation, Helligkeit),
    // uDet = (Kachel m, Kontrast, Textur-Luminanzmittel, Farbabweichung), uPbrW = Verwitterung (Fassade, Sockelschmutz, Laufspuren, Boden-Schmutz),
    // uPbrG/uPbrHf = Höhenraster des Bodens (Ursprung x, z, Kantenlänge m, an) für „Höhe über Gelände“
    float pFk = (1.0 - smoothstep(uPbrF.x, uPbrF.y, d)) * uPbrM.w;
    if (pFk > 0.001) {
      vec3 pT, pB;
      if (abs(ng.y) > 0.9) { pT = vec3(1.0, 0.0, 0.0); pB = vec3(0.0, 0.0, -1.0); }      // Boden/Flachdach: Welt-X/-Z
      else { pT = normalize(vec3(ng.z, 0.0, -ng.x)); pB = cross(ng, pT); }                  // Wand/Schräge: waagerecht + Falllinie
      if (mod(floor(uPbrF.z / 2.0), 2.0) > 0.5) { vec3 pTmp = pT; pT = pB; pB = -pTmp; }                         // Textur um 90° gedreht (z. B. liegende Bretter)
      float pS = 1.0 / uDet.x;
      vec2 pUv = vec2(dot(vW, pT), dot(vW, pB)) * pS;
      vec3 pDx = dFdx(vW), pDy = dFdy(vW);
      vec2 pGx = vec2(dot(pDx, pT), dot(pDx, pB)) * pS, pGy = vec2(dot(pDy, pT), dot(pDy, pB)) * pS;
      vec2 pO1 = vec2(0.0), pO2 = vec2(0.0); float pBw = 0.0;
      if (mod(uPbrF.z, 2.0) > 0.5) {   // Anti-Kachel: zufälliger Versatz je Rauschzelle, weich überblendet (nur fugenlose Texturen)
        float l = pbrN(pUv * 0.45 + 17.0) * 7.0, li = floor(l);
        pBw = smoothstep(0.3, 0.7, l - li);
        pO1 = sin(vec2(3.0, 7.0) * li); pO2 = sin(vec2(3.0, 7.0) * (li + 1.0));
      }
      vec4 pA = textureGrad(tDetD, pUv + pO1, pGx, pGy), pQ = textureGrad(tDetN, pUv + pO1, pGx, pGy);
      if (pBw > 0.002) { pA = mix(pA, textureGrad(tDetD, pUv + pO2, pGx, pGy), pBw); pQ = mix(pQ, textureGrad(tDetN, pUv + pO2, pGx, pGy), pBw); }
      vec2 pM = pUv * uDet.x;   // Meter in der Flächenebene
      // Makro-Variation in zwei Oktaven (≈ 4 m und 1,3 m): trägt die Oberfläche auch aus 20–80 m, wo die Textur im Mip verschwimmt
      float pN1 = pbrN(pM * 0.23), pN2 = pbrN(pM * 0.77 + 5.3);
      float pMv = 1.0 + uPbrX.z * ((pN1 * 0.65 + pN2 * 0.35) * 2.0 - 1.0);
      const vec3 pLW = vec3(0.2126, 0.7152, 0.0722);
      vec3 pR = min(pA.rgb * uPbrC.rgb, vec3(3.0));
      vec3 pAlb;
      if (uPbrM.x > 1.5) {                                                   // ersetzen (Kontrast um das Luminanzmittel)
        pAlb = pR * max(1.0 + (dot(pA.rgb, pLW) / max(uDet.z, 1e-3) - 1.0) * (uDet.y - 1.0), 0.2) * pMv;
      } else if (uPbrM.x > 0.5) {                                            // färben
        vec3 pC = uColor * uPbrMap;
#ifdef USE_VC
        pC *= vCol;
#endif
        if (uPbrF.z > 3.5) pC = base.rgb;   // farbe_pixel: Farbe je Pixel aus dem Modell (Palettentexturen: jede Fläche eigene Farbe, Mittel wäre falsch)
        // Struktur additiv um die Zielfarbe (behält Kontrast und Farbabweichung der Textur, z. B. graue Fugen in rotem Klinker)
        vec3 pTm = 1.0 / max(uPbrC.rgb, vec3(1e-3));
        pC = mix(pTm, pC, uPbrM.y) * uPbrX.w;
        float pK = dot(pC, pLW) / max(dot(pTm, pLW), 1e-3);
        vec3 pDv = pA.rgb - pTm; pDv = mix(vec3(dot(pDv, pLW)) * pTm / max(dot(pTm, pLW), 1e-3), pDv, uDet.w);   // Farbabweichung der Textur (uDet.w) vs. nur Helligkeit
        pAlb = max(pC + pDv * (pK * uDet.y), pC * 0.15) * pMv;
      } else {                                                               // detail
        float pL = 1.0 + (dot(pR, pLW) - 1.0) * uDet.y;
        pAlb = base.rgb * mix(1.0, clamp(pL, 0.3, 2.2) * pMv * uPbrX.w, uPbrM.y);
      }
      if (uPbrF.w > 0.0) {   // Plattenteilung/Fugen der Modelltextur dazu (trägt in der Ferne, wo die feinen Fugen der Textur im Mip verschwinden)
        vec3 pCm = uColor * uPbrMap;
#ifdef USE_VC
        pCm *= vCol;
#endif
        float pMr = dot(base.rgb, pLW) / max(dot(pCm, pLW), 1e-3);
        pAlb *= mix(1.0, clamp(pMr, 0.3, 1.8), uPbrF.w);
      }
      // Verwitterung: Fassaden (Sockelschmutz, unten dunkler, Laufspuren unter Simsen, Flecken), Boden (Schmutz, Kaugummi)
      float pW = 1.0, pDirt = 0.0;
      if (abs(ng.y) < 0.6 && uPbrW.x + uPbrW.y + uPbrW.z > 0.0) {
        float gY = uPbrG.w > 0.5 ? texture2D(uPbrHf, (vW.xz - uPbrG.xy) / uPbrG.z).r : uCamY - 1.6;
        float hA = vW.y - gY;
        float sock = 1.0 - smoothstep(0.05, 0.7 + 0.9 * pN2, hA);
        float low = 1.0 - smoothstep(0.0, 7.0, hA);
        float st = floor((hA - 0.9) / 3.3), below = (1.0 - fract((hA - 0.9) / 3.3)) * 3.3;
        float col = smoothstep(0.55, 0.85, pbrN(vec2(pM.x * 2.3, st * 7.1 + 0.5)));
        float run = col * exp(-below / (0.4 + 2.2 * pN1)) * step(1.2, hA);
        float pPat = smoothstep(0.35, 0.8, pbrN(pM * 0.11 + 11.0) * 0.7 + pN2 * 0.3);
        pDirt = uPbrW.y * 0.5 * sock + uPbrW.x * (0.16 * low + 0.2 * pPat) + uPbrW.z * 0.4 * run;
      } else if (ng.y > 0.9 && uPbrW.w > 0.0) {
        float pPat = smoothstep(0.3, 0.85, pN1 * 0.55 + pbrN(pM * 0.09 + 2.0) * 0.45);
        pDirt = uPbrW.w * 0.25 * pPat;
        if (d < 20.0) {   // Kaugummi-/Fleckenpunkte, dünn gestreut
          vec2 c = floor(pM / 0.16); float h = pbrH(c + 7.7);
          if (h < 0.05 * uPbrW.w) {
            vec2 o = vec2(pbrH(c + 1.3), pbrH(c + 4.1)) * 0.1 + 0.03;
            float r = length(fract(pM / 0.16) * 0.16 - o), rad = 0.006 + 0.01 * pbrH(c + 2.9);
            pDirt = max(pDirt, (0.35 + 0.3 * pbrH(c + 9.1)) * (1.0 - smoothstep(rad * 0.6, rad, r)) * (1.0 - smoothstep(12.0, 20.0, d)));
          }
        }
      }
      pDirt = clamp(pDirt, 0.0, 0.8);
      pAlb *= mix(vec3(1.0), vec3(0.42, 0.39, 0.34), pDirt);   // Schmutz: dunkel, leicht bräunlich-grau
      base.rgb = mix(base.rgb, pAlb, pFk);
      vec2 pN = (pQ.rg * 2.0 - 1.0) * (uPbrM.z * pFk);
      n = normalize(n + pT * pN.x + pB * pN.y);
      float pRt = clamp(pQ.b * uPbrX.x + uPbrX.y + pDirt * 0.15, 0.04, 1.0);
      float pR0 = mix(uRough, pRt, uPbrC.w * pFk);
      detR = max(uRough + (pR0 - uRough) / 0.6, 0.0);   // nahbereich.js: rough0 = mix(uRough, detR, 0.6) = pR0
    }
  }
#endif
`;
const BLOCK_RE = /#ifdef USE_DET\n[\s\S]*?\n#endif\n(?=\s*vec3 alb)/;

function linMean(img) {
  if (!img || !(img.width > 0)) return null;
  if (MAPMEAN.has(img)) return MAPMEAN.get(img);
  let v = new THREE.Vector3(1, 1, 1);
  try {
    // 128 px: Fugen/Kontraste bleiben erhalten (Mittel in sRGB verkleinert unterschätzt das lineare Mittel)
    const S = 128, c = document.createElement('canvas'); c.width = c.height = S;
    const x = c.getContext('2d', { willReadFrequently: true }); x.drawImage(img, 0, 0, S, S);
    const p = x.getImageData(0, 0, S, S).data, s = [0, 0, 0], L = new Float32Array(256);
    for (let i = 0; i < 256; i++) { const u = i / 255; L[i] = u <= 0.04045 ? u / 12.92 : Math.pow((u + 0.055) / 1.055, 2.4); }
    for (let i = 0; i < p.length; i += 4) { s[0] += L[p[i]]; s[1] += L[p[i + 1]]; s[2] += L[p[i + 2]]; }
    v = new THREE.Vector3(s[0] / (S * S), s[1] / (S * S), s[2] / (S * S));
  } catch { /* fremde Herkunft o. Ä.: neutral */ }
  MAPMEAN.set(img, v);
  return v;
}

function texturesFor(set, k, aniso) {
  const key = set + '@' + k;
  if (TEX.has(key)) return TEX.get(key);
  const meta = SETS[set], id = meta.id;
  const e = { d: null, n: null, ready: false, wait: [], left: 2 };
  const done = () => { if (--e.left === 0) { e.ready = true; for (const f of e.wait) f(); e.wait.length = 0; } };
  const L = new THREE.TextureLoader();
  const mk = (file, srgb, an) => {
    const t = L.load(set + '/' + file.replace('{k}', k), done, undefined, (err) => console.warn('PBR: Textur fehlt', file, err));
    t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = an;
    t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.generateMipmaps = true;
    t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.name = 'pbr_' + id;
    return t;
  };
  e.d = mk(meta.dateien.diff, true, aniso); e.n = mk(meta.dateien.nr, false, Math.min(aniso, 4));   // Normalen/Rauheit: halbe Anisotropie reicht
  TEX.set(key, e); stats.sets.add(key);
  return e;
}

function ruleState(rule, aniso) {
  if (RULE_STATE.has(rule)) return RULE_STATE.get(rule);
  const meta = SETS[rule.set];
  const ks = meta.aufloesungen_k || [1];
  const want = Math.min(rule.aufloesung || 1, QMAX);
  const k = ks.filter((x) => x <= want).pop() || ks[0];
  const tx = texturesFor(rule.set, k, aniso);
  const m = meta.albedo_mittel || [0.3, 0.3, 0.3];
  const lum = Math.max(0.2126 * m[0] + 0.7152 * m[1] + 0.0722 * m[2], 1e-3);
  const mode = MODE[rule.mode] ?? 0, tint = rule.tint || [1, 1, 1], gain = rule.gain ?? 1;
  // ersetzen: Ziel-Albedo (Luminanz) × tint; texfarbe = wie viel vom Farbstich der Textur bleibt (0 = neutral grau × tint)
  const tf = rule.texfarbe ?? 0.35, alb = rule.albedo ?? lum;
  const rep = (c) => tint[c] * gain * alb / Math.max(lum + (m[c] - lum) * tf, 1e-3);
  const C = mode === 2 ? new THREE.Vector4(rep(0), rep(1), rep(2), rule.rauheit_k ?? 0.7)
    : new THREE.Vector4(1 / Math.max(m[0], 1e-3), 1 / Math.max(m[1], 1e-3), 1 / Math.max(m[2], 1e-3), rule.rauheit_k ?? 0.7);
  const fern = rule.fern_m || [250, 450], rr = rule.rauheit || [1, 0];
  const uni = {
    uPbrM: { value: new THREE.Vector4(mode, mode === 1 ? (rule.farbe_k ?? 1) : (rule.detail_k ?? 0.5), rule.relief ?? 1, tx.ready ? 1 : 0) },
    uPbrC: { value: C },
    uPbrF: { value: new THREE.Vector4(fern[0], Math.max(fern[1], fern[0] + 1), (rule.variation === 'frei' ? 1 : 0) + (rule.drehen ? 2 : 0) + (rule.farbe_pixel ? 4 : 0), rule.modell_k ?? 0) },
    uPbrX: { value: new THREE.Vector4(rr[0], rr[1], rule.makro ?? 0.08, mode === 2 ? 1 : gain) },
    // Verwitterung: [Fassade (Flecken, unten dunkler), Sockelschmutz, Laufspuren, Boden-Schmutz/Kaugummi]
    uPbrW: { value: new THREE.Vector4(...(rule.verwitterung || [0, 0, 0, 0])) },
  };
  if (!tx.ready) tx.wait.push(() => { uni.uPbrM.value.w = ON ? 1 : 0; });
  // det wie bisher von _material erwartet: d/n/r -> tDetD/tDetN/tDetR, u -> uDet (x = Kachelgröße)
  const det = { d: tx.d, n: tx.n, r: tx.n, u: new THREE.Vector4(rule.kachel_m || meta.groesse_m?.[0] || 2, rule.kontrast ?? 1, 0.2126 * m[0] + 0.7152 * m[1] + 0.0722 * m[2], rule.farbabweichung ?? 1) };
  const st = { rule, det, uni, tx, k };
  U2R.set(det.u, st); RULE_STATE.set(rule, st);
  return st;
}

let ON = true;
// Höhenraster des Bodens (world.hf, 1 m) als 2-m-Textur: Höhe über Gelände für Sockelschmutz und Laufspuren an Fassaden
const HF = { tex: { value: null }, g: { value: new THREE.Vector4(0, 0, 1, 0) }, done: false };
function ensureHeight(nah) {
  if (HF.done) return;
  const h = nah && nah.world && nah.world.hf; if (!h) return;
  HF.done = true;
  const st = 2, w = Math.ceil(h.w / st), hh = Math.ceil(h.h / st), a = new Uint16Array(w * hh);
  for (let z = 0; z < hh; z++) for (let x = 0; x < w; x++) {
    const v = h.data[Math.min(z * st, h.h - 1) * h.w + Math.min(x * st, h.w - 1)];
    a[z * w + x] = THREE.DataUtils.toHalfFloat(Number.isFinite(v) ? v : 0);
  }
  const t = new THREE.DataTexture(a, w, hh, THREE.RedFormat, THREE.HalfFloatType);
  t.minFilter = t.magFilter = THREE.LinearFilter; t.wrapS = t.wrapT = THREE.ClampToEdgeWrapping; t.needsUpdate = true;
  HF.tex.value = t; HF.g.value.set(h.x0 - h.res * st * 0.5, h.z0 - h.res * st * 0.5, w * h.res * st, 1);
}
function patchMaterial(m) {
  const u = m && m.uniforms && m.uniforms.uDet && m.uniforms.uDet.value;
  const st = u && U2R.get(u);
  if (!st || m.userData.pbr) return;
  m.userData.pbr = st.rule.set;
  if (!BLOCK_RE.test(m.fragmentShader) || m.fragmentShader.lastIndexOf('void main(') < 0) {
    // Shader von nahbereich.js geändert: Detail neutral schalten statt falsch zu zeichnen
    m.uniforms.uDet = { value: new THREE.Vector4(1, 1, 0, 0) }; stats.failed++;
    if (stats.failed === 1) console.warn('PBR: USE_DET-Block im Nah-Shader nicht gefunden – PBR aus');
    return;
  }
  let fs = m.fragmentShader.replace(BLOCK_RE, GLSL_BLOCK);
  const i = fs.lastIndexOf('void main(');
  m.fragmentShader = fs.slice(0, i) + GLSL_HEAD + fs.slice(i);
  Object.assign(m.uniforms, st.uni, { uPbrHf: HF.tex, uPbrG: HF.g });
  const mean = new THREE.Vector3(1, 1, 1);
  m.uniforms.uPbrMap = { value: mean };
  const map = m.uniforms.tMap && m.uniforms.tMap.value;
  if (map) {
    const take = () => { const v = linMean(map.image); if (v) { mean.copy(v); return true; } return false; };
    if (!take()) { const t0 = performance.now(); const iv = setInterval(() => { if (take() || performance.now() - t0 > 30000) clearInterval(iv); }, 500); }
  }
  m.needsUpdate = true;
  stats.patched++;
}

function hook(nah) {
  const arr = nah.mats;
  if (!arr || arr.__pbr) return;
  const push = arr.push;
  Object.defineProperty(arr, '__pbr', { value: true });
  arr.push = function (...ms) { for (const m of ms) patchMaterial(m); return push.apply(this, ms); };
}

// Ersatz für Nahbereich._detailFor: liefert det {d, n, r, u} oder null (kein PBR für dieses Material)
export function pbrDetail(nah, name, hasMap, glas = false) {
  if (OFF || !RULES.length) return null;
  const base = String(name || '').replace(/\.\d{3}$/, '');
  const rule = RULES.find((r) => r.re.test(base) && (!r.nurOhneTextur || !hasMap) && (!!r.glas === !!glas));
  const nm = NAMES.get(base) || { n: 0, set: null, glas: !!glas, map: !!hasMap }; nm.n++; nm.set = rule ? rule.set.split('/').pop() : null; NAMES.set(base, nm);
  if (!rule) return null;
  hook(nah); ensureHeight(nah);
  stats.materials++;
  return ruleState(rule, nah.aniso || 8).det;
}

function info() {
  let bytes = 0;
  for (const [, e] of TEX) for (const t of [e.d, e.n]) if (t.image && t.image.width) bytes += t.image.width * t.image.height * 4 * 4 / 3;
  return { regeln: RULES.length, sets: [...stats.sets], materialien: stats.materials, gepatcht: stats.patched, fehler: stats.failed,
    texturMB: Math.round(bytes / 1048576), qmax: QMAX,
    namen: Object.fromEntries([...NAMES].sort((a, b) => b[1].n - a[1].n)), ohneRegel: [...NAMES].filter(([, v]) => !v.set).map(([k]) => k) };
}
// A/B-Vergleich ohne Neuladen: __pbr.an(false) zeigt die Stadtmodell-Oberflächen ohne PBR
function an(on = true) { ON = !!on; for (const [, st] of RULE_STATE) st.uni.uPbrM.value.w = ON && st.tx.ready ? 1 : 0; return ON; }
if (typeof window !== 'undefined') window.__pbr = { info, an, RULES, SETS };
