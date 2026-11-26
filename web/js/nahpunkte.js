// Darstellungsmodus „Cycles-Punkte“ (?atmo&bakepunkte, Taste P nach der Atmosphäre): die gebackenen Nahbereich-Kacheln
// (js/nahbereich.js) als sehr dichte Punktwolke wie ein hochaufgelöster, fotogrammetrischer Laserscan im Cycles-Licht.
//
// Warum zur Laufzeit statt Offline-Punktdateien: die gebackenen Kacheln haben ~1,6 Mio. m² Oberfläche; bei 1,5–2 cm
// Punktabstand wären das 4–7 Mrd. Punkte (30–55 GB selbst quantisiert). Stattdessen tastet ein Worker (nahpunkte_worker.js)
// die schon geladenen Kachel-Dreiecke nur dort ab, wo die Kamera sie gerade braucht (LOD-Baum wie Potree, additiv,
// Ebenen 64 m … 2 m mit 48 cm … 1,5 cm Abstand). Null zusätzliche Daten, immer passend zu den aktuellen Kacheln.
//
// Farbe: jeder Punkt nimmt die fertig beleuchtete Farbe der Nah-Fläche an seiner Stelle aus dem Hauptbild (rtMain, vor der
// Postkette) – also exakt Albedo/PBR-Detail/Lightmaps sky+gi+sun/Glanz/Glas/Luftperspektive aus nahbereich.js, ohne den
// Shader zu kopieren (Änderungen am Licht dort wirken automatisch). Der Punkt prüft dabei die Tiefe: liegt an seiner
// Bildstelle eine andere Fläche (verdeckt, Blatt-Alpha, Glas…), wird er verworfen. Die Flächen selbst bleiben darunter als
// Lückenfüller gezeichnet -> keine Löcher, kein Durchblick durch Boden/Wände; die Punkte liegen um ihren Radius vor der
// Fläche (gewinnen den Tiefentest), stehen an Silhouetten über (Scan-Saum) und zeigen die Punktstruktur.
// Ablauf je Bild (main.js renderPoints, nach nah.draw): rtMain -> Kopie (Farbe + lineare Tiefe, Float) -> Punkte in rtMain
// (Alpha-Marker 2…2,45 = feste Fläche wie nahbereich.js, siehe atmo.js VIS/COMP) -> normale Atmo-Postkette, Figuren danach.
// Bäume (baeume.glb, Stufen nah/mittel) bekommen eigene Punktmengen je Variante, mit demselben Windschwung wie die Meshes.
// Außerhalb des Punktradius (BP.range) und außerhalb der gebackenen Kacheln bleibt das Bild des Atmosphäre-Modus.
// Fehlersuche/Tuning: window.__bp (BP.kpx Punktabstand px, BP.size Scheibengröße × Abstand, BP.rim Randabdunklung, stats()).
import * as THREE from 'three';
import { TREES } from './nahbereich.js';

export const BP = {
  smin: 0.015,      // feinster Punktabstand (m), nah an der Kamera
  levels: 6,        // LOD-Ebenen: Knoten 64 m (48 cm) … 2 m (1,5 cm)
  root: 64,
  kpx: 2.0,         // Punktabstand im Bild (CSS-px) außerhalb des Nahbereichs (Mindestwert der Automatik)
  kpxMax: 5,        // Automatik: Punktabstand bis hierher vergrößern, wenn das Budget überschritten wird
  budget: 4.5e6,    // Punkte (vor Verwerfen im Vertexshader) je Bild
  size: 1.25,       // Scheibendurchmesser = size × Punktabstand (Flächen darunter füllen Restlücken)
  rim: 0.15,        // Randabdunklung der Scheiben (Punktstruktur sichtbar)
  jit: 0.035,       // Helligkeitsstreuung je Punkt (Scanner-Rauschen)
  range: 50,        // Punktradius (m); dahinter die Flächen (Punktstruktur dort ohnehin < 3 px)
  fade: 12,
  ingest: 140,      // Dreiecke in diesem Umkreis (xz) um den Ingest-Mittelpunkt im Worker halten
  maxPts: 18e6,     // Obergrenze geladener Punkte (GPU ~12 B/Pt)
  treeSmin: 0.02,   // Bäume: feinster Abstand (m)
  maxPx: 72,
};

const VERT = /* glsl */`
precision highp float; precision highp int; precision highp sampler2D;
in vec4 position;       // Uint16 normiert: xyz in der Knoten-Box [0,1], w = Rang ρ
in vec4 nrm;            // Int8 normiert: Flächennormale, w = Blatt-Zufall (aov.y, Bäume) bzw. -1 Rinde
uniform mat4 modelMatrix, viewMatrix, projectionMatrix; uniform vec3 cameraPosition;
uniform sampler2D tCopy; uniform vec2 uRes;
uniform float uKappa, uSmin, uSize, uPxA, uRange, uFade, uMaxPx, uNear, uRhoK, uJit;
uniform vec3 uHideMin, uHideMax;
#ifdef TREE
uniform vec3 uBmin, uBsize; uniform float uWindT;
#endif
out vec3 vCol; out float vMark, vZ, vTol;
void cull(){ gl_Position = vec4(2.0, 2.0, 2.0, 1.0); gl_PointSize = 0.0; vCol = vec3(0.0); vMark = vZ = vTol = 0.0; }
void main(){
  vec3 W = (modelMatrix * vec4(position.xyz, 1.0)).xyz;
#ifdef TREE
  {   // Windschwung wie nahbereich.js VERT (Einheitsbaum, Höhe 1)
    vec3 u = uBmin + position.xyz * uBsize;
    vec3 ip = (modelMatrix * vec4(-uBmin / uBsize, 1.0)).xyz;
  #ifdef WIND
    float ph = dot(ip.xz, vec2(0.131, 0.071)), hg = max(u.y, 0.0);
    float sw = sin(uWindT * 0.83 + ph) * 0.65 + sin(uWindT * 1.71 + ph * 1.7) * 0.35;
    u.xz += vec2(0.0042, 0.0026) * sw * hg * hg;
    if (nrm.w >= 0.0) u += vec3(0.6, 0.35, 0.5) * 0.0011 * sin(uWindT * 5.3 + nrm.w * 43.0 + ph) * hg;
  #endif
    W = (modelMatrix * vec4((u - uBmin) / uBsize, 1.0)).xyz;
  }
#endif
  if (all(greaterThan(W, uHideMin)) && all(lessThan(W, uHideMax))) { cull(); return; }   // Kiosk innen: dort echte Splats
  vec4 V = viewMatrix * vec4(W, 1.0); float z = -V.z;
  if (z < uNear) { cull(); return; }
  float dist = length(W - cameraPosition);
  float s = max(uSmin, uKappa * dist);                 // gewünschter Punktabstand hier
  float thr = (uSmin / s) * (uSmin / s);
  float rho = position.w * uRhoK;
  if (rho >= thr) { cull(); return; }
  float fr = 1.0 - smoothstep(uRange - uFade, uRange, dist);
  if (fr <= 0.0) { cull(); return; }
  vec4 C = projectionMatrix * V; vec2 ndc = C.xy / C.w;
  if (any(greaterThan(abs(ndc), vec2(1.03)))) { cull(); return; }
  // Farbe der Fläche an dieser Bildstelle (2×2 bilinear, nur Texel mit passender Tiefe)
  vec3 n = normalize(mat3(modelMatrix) * nrm.xyz);
  float nv = abs(dot(n, normalize(cameraPosition - W)));
  float tol = 0.012 + z * 0.004 + z * uPxA * 1.6 / max(nv, 0.07);
  vec2 px = (ndc * 0.5 + 0.5) * uRes - 0.5; vec2 fl = floor(px), f = px - fl; ivec2 i0 = ivec2(fl), mx = ivec2(uRes) - 1;
  // schneller Vortest am nächsten Pixel: deutlich verdeckt / andere Fläche -> verwerfen, bevor 4 Texel gelesen werden
  if (abs(texelFetch(tCopy, clamp(ivec2(px + 0.5), ivec2(0), mx), 0).a - z) > tol * 3.0 + 0.05) { cull(); return; }
  vec4 acc = vec4(0.0);
  for (int j = 0; j < 4; j++) {
    ivec2 o = ivec2(j & 1, j >> 1);
    vec4 t = texelFetch(tCopy, clamp(i0 + o, ivec2(0), mx), 0);
    float w = (o.x == 1 ? f.x : 1.0 - f.x) * (o.y == 1 ? f.y : 1.0 - f.y) + 1e-4;
    if (abs(t.a - z) < tol) acc += vec4(t.rgb * w, w);
  }
  if (acc.a < 0.12) { cull(); return; }
  float jh = fract(sin(dot(position.xyz * 512.0 + position.w, vec3(12.9898, 78.233, 37.719))) * 43758.5453);
  vCol = acc.rgb / acc.a * (1.0 + uJit * (jh * 2.0 - 1.0));
  float dw = uSize * s;                                 // Scheibendurchmesser (m)
  // Tiefenspanne der Fläche unter der Scheibe (geneigt -> größer): Fragmente außerhalb gehören zu anderen Flächen
  vZ = z; vTol = 0.015 + z * 0.003 + 0.5 * dw * sqrt(max(1.0 - nv * nv, 0.0)) / max(nv, 0.1) + z * uPxA * 1.5 / max(nv, 0.07);
  V.z += min(0.4 * dw, 0.25 * z);                       // vor die eigene Fläche (gewinnt den Tiefentest)
  gl_Position = projectionMatrix * V;
  gl_PointSize = clamp(dw / (z * uPxA) * mix(0.35, 1.0, fr), 1.0, uMaxPx);
  vMark = 2.0 + 0.45 * (1.0 - 0.9 * smoothstep(30.0, 320.0, dist));   // wie nahbereich.js FRAG: feste Fläche
}`;
const FRAG = /* glsl */`
precision highp float;
precision highp sampler2D;
in vec3 vCol; in float vMark, vZ, vTol; uniform float uRim, uSkyZ; uniform sampler2D tCopy; out vec4 fragColor;
void main(){
  vec2 q = gl_PointCoord * 2.0 - 1.0; float r2 = dot(q, q);
  if (r2 > 1.0) discard;
  // Scheibe nur über der eigenen Fläche (scharfe Fenster-/Kantenränder); über dem Himmel darf sie überstehen (Scan-Saum)
  float zb = texelFetch(tCopy, ivec2(gl_FragCoord.xy), 0).a;
  if (abs(zb - vZ) > vTol && zb < uSkyZ) discard;
  fragColor = vec4(vCol * (1.0 - uRim * r2 * r2), vMark);
}`;
// Kopie des Hauptbilds: Farbe + lineare Sichttiefe (Half-Float), weil rtMain beim Zeichnen der Punkte nicht gelesen werden darf
const COPY_FRAG = /* glsl */`
varying vec2 vUv; uniform sampler2D tCol, tDep; uniform float uNear, uFar;
void main(){ float d = texture2D(tDep, vUv).x; gl_FragColor = vec4(texture2D(tCol, vUv).rgb, uNear * uFar / (uFar - d * (uFar - uNear))); }`;

const sL = (l) => BP.smin * Math.pow(2, BP.levels - 1 - l);   // Punktabstand der Ebene l
const nodeSize = (l) => BP.root / Math.pow(2, l);

export class NahPunkte {
  constructor(renderer, nah, atmo) {
    this.r = renderer; this.nah = nah; this.atmo = atmo; this.pc = nah.pc;
    this.scene = new THREE.Scene(); this.scene.name = 'NahPunkte'; this.scene.matrixWorldAutoUpdate = false;
    this.nodes = new Map(); this.roots = new Map(); this.sent = new Map(); this.inflight = 0; this.frame = 0;
    this.trees = null; this.treeObjs = new Map();
    this.worker = new Worker(new URL('./nahpunkte_worker.js', import.meta.url), { type: 'module' });
    this.worker.onmessage = (e) => this._msg(e.data);
    this.worker.postMessage({ type: 'cfg', smin: BP.smin, levels: BP.levels, root: BP.root });
    const ft = THREE.HalfFloatType;   // Tiefe in Alpha: Half reicht (rel. 1/2048 < Toleranz), halbe Bandbreite gegenüber Float
    this.rtCopy = new THREE.WebGLRenderTarget(2, 2, { type: ft, depthBuffer: false, generateMipmaps: false,
      minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter });
    this.mCopy = new THREE.ShaderMaterial({ vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }',
      fragmentShader: COPY_FRAG, depthTest: false, depthWrite: false, toneMapped: false,
      uniforms: { tCol: { value: null }, tDep: { value: null }, uNear: { value: 0.1 }, uFar: { value: 1000 } } });
    this.quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), this.mCopy); this.quad.frustumCulled = false;
    this.qcam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
    const a = this.pc.au;
    this.u = {
      tCopy: { value: this.rtCopy.texture }, uRes: { value: new THREE.Vector2(1, 1) }, uKappa: { value: 0.004 }, uSmin: { value: BP.smin },
      uSize: { value: BP.size }, uPxA: { value: 0.0015 }, uRange: { value: BP.range }, uFade: { value: BP.fade }, uMaxPx: { value: BP.maxPx },
      uNear: { value: 0.05 }, uRim: { value: BP.rim }, uJit: { value: BP.jit }, uSkyZ: { value: 1000 },
      uHideMin: a.uHideMin || { value: new THREE.Vector3(1e9, 1e9, 1e9) }, uHideMax: a.uHideMax || { value: new THREE.Vector3(-1e9, -1e9, -1e9) },
    };
    this.mat = this._mat({});
    this._fr = new THREE.Frustum(); this._pm = new THREE.Matrix4(); this._b = new THREE.Box3(); this._v = new THREE.Vector3();
    this.stat = { nodes: 0, pts: 0, drawn: 0, calls: 0, gen: 0, genMs: 0 };
    this.BP = BP; window.__bp = this;   // Tuning: __bp.BP.kpx usw.
  }

  _mat({ tree = null }) {
    const defines = {};
    if (tree) { defines.TREE = ''; if (TREES.wind) defines.WIND = ''; }
    return new THREE.RawShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: VERT, fragmentShader: FRAG, defines,
      uniforms: { ...this.u, uRhoK: { value: 1 },
        ...(tree ? { uBmin: { value: new THREE.Vector3().fromArray(tree.bmin) }, uBsize: { value: new THREE.Vector3().fromArray(tree.bsize) }, uWindT: this.nah.uWindT } : {}) },
      depthTest: true, depthWrite: true, transparent: false });
  }

  _msg(m) {
    if (m.type === 'meshDone') {
      for (const rk of m.roots) this.roots.set(rk.join(','), rk);
      // schon erzeugte Knoten in Behältern (8 m), in die das neue Mesh Dreiecke gelegt hat, neu abtasten (altes bleibt bis dahin sichtbar)
      const bs = new Set(m.bins), B = 8;
      for (const N of this.nodes.values()) {
        if (!N.ready) continue;
        let hit = false;
        for (let x = Math.floor(N.o[0] / B); !hit && x < Math.ceil((N.o[0] + N.size) / B); x++)
          for (let y = Math.floor(N.o[1] / B); !hit && y < Math.ceil((N.o[1] + N.size) / B); y++)
            for (let z = Math.floor(N.o[2] / B); !hit && z < Math.ceil((N.o[2] + N.size) / B); z++) if (bs.has(x + ',' + y + ',' + z)) hit = true;
        if (hit) N.stale = true;
      }
      this.pendingMeshes = Math.max(0, (this.pendingMeshes || 0) - 1);
      this.stat.ingestMs = (this.stat.ingestMs || 0) + m.ms; this.stat.ingested = (this.stat.ingested || 0) + 1;
    } else if (m.type === 'node') {
      this.inflight--;
      const N = this.nodes.get(m.key); if (!N) return;
      N.pending = false; N.mask = m.mask; N.ready = true;
      this.stat.gen++;
      if (N.obj) { this.stat.pts -= N.n; N.obj.geometry.dispose(); N.obj = null; }
      N.n = m.n; N.rho = m.pts;
      if (m.n > 0) {
        const g = new THREE.BufferGeometry();
        g.setAttribute('position', new THREE.BufferAttribute(m.pts, 4, true));
        g.setAttribute('nrm', new THREE.BufferAttribute(m.nrm, 4, true));
        g.boundingSphere = new THREE.Sphere(new THREE.Vector3(0.5, 0.5, 0.5), 0.87);
        const p = new THREE.Points(g, this.mat); p.frustumCulled = false; p.matrixAutoUpdate = false;
        p.matrix.makeScale(N.size, N.size, N.size).setPosition(N.o[0], N.o[1], N.o[2]); p.matrixWorld.copy(p.matrix);
        N.obj = p; this.stat.pts += m.n;
      }
    } else if (m.type === 'tree') {
      const S = this.trees && this.trees.sets.get(m.key); if (!S) return;
      S.pos = new THREE.BufferAttribute(m.pts, 4, true); S.nrm = new THREE.BufferAttribute(m.nrm, 4, true);
      S.rho = m.pts; S.n = m.n; S.bmin = m.bmin; S.bsize = m.bsize; S.smin = m.smin; S.mat = this._mat({ tree: m });
      S.ready = true;
      this.stat.pts += m.n;
      console.log(`Cycles-Punkte: Baum ${m.key}: ${(m.n / 1e6).toFixed(2)} M Punkte, Abstand ${(m.smin * 1000).toFixed(2)} mE`);
    } else if (m.type === 'error') {
      console.warn('Cycles-Punkte Worker:', m.msg);
      if (m.id && !m.key) this.pendingMeshes = Math.max(0, (this.pendingMeshes || 0) - 1);
      if (m.key && this.nodes.get(m.key)) { this.inflight--; const N = this.nodes.get(m.key); N.pending = false; N.ready = true; N.n = 0; N.mask = 0; }
    }
  }

  // Kachel-Meshes im Umkreis an den Worker geben (Rohdaten kopieren; der Worker entquantisiert und transformiert)
  _ingest(cam) {
    // Kachel-Meshes + Kübelpflanzen der Welt (bleiben im gebackenen Gebiet als Mesh, nahbereich.js KEEP)
    const ch = this.nah.scene.children, wk = this.nah._wMeshes || [];
    if (ch.length + wk.length !== this._nCh) {          // neue Meshes: Box merken
      this._nCh = ch.length + wk.length;
      for (const o of [...ch, ...wk.filter((w) => w.o.userData.keep && !w.o.isInstancedMesh).map((w) => w.o)]) {
        const pa = o.isMesh && o.geometry && o.geometry.attributes.position;
        if (!pa || this.sent.has(o) || !(pa.isInterleavedBufferAttribute ? pa.data.array : pa.array)) continue;   // ohne CPU-Kopie (nach dem Hochladen freigegeben): weglassen
        const g = o.geometry; if (!g.boundingBox) g.computeBoundingBox();
        this.sent.set(o, { box: g.boundingBox.clone().applyMatrix4(o.matrixWorld), on: false, id: this.sent.size + 1 });
      }
    }
    // Der Worker behält nur Dreiecke im Umkreis BP.ingest um den Ingest-Mittelpunkt; entfernt sich die Kamera > 60 m davon,
    // alles neu um die neue Stelle (seltener Vorgang, alte Punkte bleiben bis zur Neuabtastung sichtbar)
    if (!this._ic || Math.hypot(cam.x - this._ic.x, cam.z - this._ic.z) > 60) {
      if (this._ic) for (const S of this.sent.values()) if (S.on) { this.worker.postMessage({ type: 'drop', id: S.id }); S.on = false; }
      this._ic = cam.clone(); this._cand = null;
    }
    if ((this.frame % 15) !== 1 && this._cand && !this._cand.length) return;
    // nächstgelegene zuerst; Knoten-Aufträge warten ohnehin, bis die Nähe eingelesen ist (busy)
    const cand = [];
    for (const [o, S] of this.sent) {
      const d = S.box.distanceToPoint(cam);
      if (!S.on && d < BP.ingest) cand.push([d, o, S]);

    }
    cand.sort((p, q) => p[0] - q[0]); this._cand = cand;
    const t0 = performance.now();
    for (const [, o, S] of cand) {
      if ((this.pendingMeshes || 0) >= 48 || performance.now() - t0 > 8) break;   // Worker braucht ~3–7 ms je Mesh
      const a = o.geometry.attributes.position, il = !!a.isInterleavedBufferAttribute, src = il ? a.data.array : a.array;
      if (!src || (o.geometry.index && !o.geometry.index.array)) { S.on = true; continue; }   // Daten inzwischen freigegeben
      const data = src.slice(), idx = o.geometry.index ? o.geometry.index.array.slice() : null;
      this.worker.postMessage({ type: 'mesh', id: S.id, data, stride: il ? a.data.stride : a.itemSize, offset: il ? a.offset : 0,
        norm: !!a.normalized, idx, m: Array.from(o.matrixWorld.elements), c: [this._ic.x, this._ic.y, this._ic.z], r: BP.ingest }, idx ? [data.buffer, idx.buffer] : [data.buffer]);
      S.on = true; this.pendingMeshes = (this.pendingMeshes || 0) + 1;
    }
  }

  // Baum-Punktmengen (Varianten × Stufe nah/mittel) einmalig erzeugen
  _initTrees() {
    const nah = this.nah; if (!nah.trees || !nah.treeIM || this.trees) return;
    const sets = new Map();
    const nVar = 1 + Math.max(...nah.treeT.map((t) => t.v));
    for (let v = 0; v < nVar; v++) {
      const T = nah.treeT.filter((t) => t.v === v && t.sx); if (!T.length) continue;
      const sc = T.reduce((s, t) => s + (t.sx + t.sy) / 2, 0) / T.length;
      for (const lod of ['nah', 'mittel']) {
        const ims = nah.treeIM[v + lod]; if (!ims || !ims.length) continue;
        const parts = ims.map((im) => {
          const g = im.geometry, p = g.attributes.position, aov = g.attributes.aov;
          const pos = new Float32Array(p.count * 3); for (let i = 0; i < p.count; i++) { pos[i * 3] = p.getX(i); pos[i * 3 + 1] = p.getY(i); pos[i * 3 + 2] = p.getZ(i); }
          let av = null; if (aov) { av = new Float32Array(aov.count * 2); for (let i = 0; i < aov.count; i++) { av[i * 2] = aov.getX(i); av[i * 2 + 1] = aov.getY(i); } }
          return { pos, idx: g.index ? Uint32Array.from(g.index.array) : null, aov: av, leaf: im.material && im.material.defines && 'LEAF' in im.material.defines };
        });
        const key = v + lod;
        const sminW = lod === 'nah' ? BP.treeSmin : Math.max(BP.treeSmin, 0.004 * TREES.nah);
        sets.set(key, { key, v, lod, sc, ready: false });
        this.worker.postMessage({ type: 'tree', key, sets: parts, smin: sminW / sc, cap: lod === 'nah' ? 6e5 : 1.2e5 });
      }
    }
    this.trees = { sets };
  }

  _need(l, d, kappa) { return l === 0 || Math.max(BP.smin, kappa * d) < sL(l - 1); }

  update(camera) {
    const cam = camera.position; this.frame++;
    this._ingest(cam);
    if (!this.trees && this.nah.trees) this._initTrees();
    const H = this.atmo.rtMain.height || 720, dpr = this.r.getPixelRatio() || 1;
    const pxA = 2 * Math.tan(THREE.MathUtils.degToRad(camera.fov) / 2) / (H / (camera.zoom || 1));   // je Geräte-Pixel
    // Automatik: Punktabstand (CSS-px) so, dass die gezeichnete Punktzahl ungefähr im Budget bleibt
    if (this.kpx === undefined) this.kpx = BP.kpx;
    const dr = this._drawn || 0;
    if (dr > BP.budget * 1.1) this.kpx = Math.min(BP.kpxMax, this.kpx * 1.03);
    else if (dr < BP.budget * 0.8) this.kpx = Math.max(BP.kpx, this.kpx / 1.015);
    const kappa = this.kpx * dpr * pxA;
    Object.assign(this._k || (this._k = {}), { pxA, kappa });
    this._pm.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse); this._fr.setFromProjectionMatrix(this._pm);
    const want = [], draw = []; let drawn = 0;
    const visit = (l, ix, iy, iz) => {
      const sz = nodeSize(l), o = [ix * sz, iy * sz, iz * sz];
      this._b.min.set(o[0], o[1], o[2]); this._b.max.set(o[0] + sz, o[1] + sz, o[2] + sz);
      const d = this._b.distanceToPoint(cam);
      if (d > BP.range) return;
      if (!this._need(l, d, kappa)) return;
      if (!this._fr.intersectsBox(this._b)) return;
      const key = l + '/' + ix + '/' + iy + '/' + iz;
      let N = this.nodes.get(key);
      if (!N) { N = { key, l, o, size: sz, ready: false, pending: false, n: 0, mask: 0, obj: null, used: 0 }; this.nodes.set(key, N); }
      N.used = this.frame;
      if ((!N.ready || N.stale) && !N.pending) want.push([l + d / 40, N]);
      if (N.obj) {   // Präfix (Punkte nach ρ sortiert) bis zur nötigen Dichte am nächsten Punkt des Knotens
        const lim = Math.min(1, (BP.smin / Math.max(BP.smin, kappa * d)) ** 2) * 65535, r = N.rho;
        let lo = 0, hi = N.n; while (lo < hi) { const mid = (lo + hi) >> 1; if (r[mid * 4 + 3] < lim) lo = mid + 1; else hi = mid; }
        if (lo > 0) { N.obj.geometry.setDrawRange(0, lo); draw.push(N.obj); drawn += lo; }
      }
      if (N.ready && l < BP.levels - 1) for (let c = 0; c < 8; c++) if (N.mask & (1 << c)) visit(l + 1, ix * 2 + (c & 1), iy * 2 + ((c >> 1) & 1), iz * 2 + ((c >> 2) & 1));
    };
    for (const [, [ix, iy, iz]] of this.roots) visit(0, ix, iy, iz);
    // Erzeugung anfordern: grob vor fein, nah vor fern
    want.sort((p, q) => p[0] - q[0]);
    // solange Kachel-Meshes in der Nähe noch in den Worker wandern: warten (sonst wird jeder Knoten mehrfach neu abgetastet)
    const busy = (this.pendingMeshes || 0) > 0 || (this._cand || []).some((c) => c[0] < 120);
    for (const [, N] of want) {
      if (this.inflight >= 8) break;
      if (busy && (N.ready || N.l > 1)) continue;
      N.pending = true; N.stale = false; this.inflight++;
      this.worker.postMessage({ type: 'node', key: N.key, l: N.l, o: N.o, size: N.size });
    }
    // Bäume (nur Stufen nah/mittel, wie nahbereich.js _treeLod)
    if (this.trees) drawn += this._trees(cam, kappa, draw);
    this._drawn = drawn; this.stat.drawnPre = drawn; this.stat.kpx = +this.kpx.toFixed(2);
    this.scene.children = draw;
    this.stat.calls = draw.length;
    // Speicher: älteste ungenutzte Knoten freigeben
    if ((this.frame & 31) === 0 && this.stat.pts > BP.maxPts) {
      const old = [...this.nodes.values()].filter((N) => N.used < this.frame - 30 && !N.pending).sort((p, q) => p.used - q.used);
      for (const N of old) { if (this.stat.pts <= BP.maxPts * 0.85) break; this._evict(N); }
    }
    if ((this.frame & 255) === 0) for (const N of [...this.nodes.values()]) if (N.used < this.frame - 600 && !N.pending) this._evict(N);
  }
  _evict(N) { if (N.obj) { N.obj.geometry.dispose(); this.stat.pts -= N.n; } this.nodes.delete(N.key); }

  _trees(cam, kappa, draw) {
    const nah = this.nah, T = nah.treeT, M = nah.treeM, c0 = nah._treeAt || cam; let drawn = 0;
    for (let i = 0; i < T.length; i++) {
      const t = T[i]; if (!t.sx) continue;
      const dl = Math.hypot(t.x - c0.x, t.z - c0.z);
      const lod = dl < TREES.nah ? 'nah' : dl < TREES.mittel ? 'mittel' : null;
      if (!lod) continue;
      const S = this.trees.sets.get(t.v + lod); if (!S || !S.ready) continue;
      const R = Math.max(t.sx, t.sy) * 0.55, cy = (t.y0 ?? t.y) + t.sy * 0.5;
      this._v.set(t.x, cy, t.z);
      const dc = Math.max(0, this._v.distanceTo(cam) - R);
      if (dc > BP.range) continue;
      if (!this._fr.intersectsSphere(new THREE.Sphere(this._v, R))) continue;
      // je Baum und Punktmenge ein Points-Objekt; die Geometrien teilen die Puffer der Menge (nie dispose(): das löscht geteilte Puffer)
      let O = this.treeObjs.get(i + '/' + S.key);
      if (!O) {
        const g = new THREE.BufferGeometry(); g.setAttribute('position', S.pos); g.setAttribute('nrm', S.nrm);
        g.boundingSphere = new THREE.Sphere(new THREE.Vector3(0.5, 0.5, 0.5), 0.87);
        const p = new THREE.Points(g, S.mat); p.frustumCulled = false; p.matrixAutoUpdate = false;
        const B = new THREE.Matrix4().makeScale(S.bsize[0], S.bsize[1], S.bsize[2]).setPosition(S.bmin[0], S.bmin[1], S.bmin[2]);
        p.matrix.multiplyMatrices(M[i], B); p.matrixWorld.copy(p.matrix);
        const sw = S.smin * (t.sx + t.sy) / 2, rk = (BP.smin / sw) ** 2;
        p.onBeforeRender = () => { S.mat.uniforms.uRhoK.value = rk; S.mat.uniformsNeedUpdate = true; };
        O = { key: S.key, obj: p, sw }; this.treeObjs.set(i + '/' + S.key, O);
      }
      // Präfix: Punkte mit ρ < (Abstand der Menge / gewünschter Abstand)²
      const lim = Math.min(1, (O.sw / Math.max(BP.smin, kappa * dc)) ** 2) * 65535;
      let lo = 0, hi = S.n; const r = S.rho;
      while (lo < hi) { const mid = (lo + hi) >> 1; if (r[mid * 4 + 3] < lim) lo = mid + 1; else hi = mid; }
      O.obj.geometry.setDrawRange(0, lo);
      if (lo > 0) { draw.push(O.obj); drawn += lo; }
    }
    return drawn;
  }

  // nach nah.draw (rtMain mit Flächen + Tiefe): Kopie, dann Punkte darüber
  draw(camera) {
    if (!this.nah.ready || this.off) return;   // __bp.off = true: Vergleich mit dem reinen Atmosphäre-Bild
    const r = this.r, rt = r.getRenderTarget(), A = this.atmo.rtMain;
    if (rt !== A) return;
    const t0 = performance.now();
    try { this.update(camera); } catch (e) {   // Fehler hier dürfen das Spielbild nie anhalten
      if (!this._errLogged) { console.warn('Cycles-Punkte:', e); this._errLogged = true; }
    }
    this.stat.cpuMs = performance.now() - t0;
    if (!this.scene.children.length) return;
    if (this.rtCopy.width !== A.width || this.rtCopy.height !== A.height) this.rtCopy.setSize(A.width, A.height);
    const cu = this.mCopy.uniforms; cu.tCol.value = A.texture; cu.tDep.value = A.depthTexture; cu.uNear.value = camera.near; cu.uFar.value = camera.far;
    r.setRenderTarget(this.rtCopy); r.render(this.quad, this.qcam);
    const u = this.u;
    u.uRes.value.set(A.width, A.height); u.uKappa.value = this._k.kappa; u.uPxA.value = this._k.pxA;
    u.uSize.value = BP.size; u.uRange.value = BP.range; u.uFade.value = BP.fade; u.uRim.value = BP.rim; u.uJit.value = BP.jit;
    u.uMaxPx.value = BP.maxPx; u.uNear.value = camera.near * 1.5; u.uSmin.value = BP.smin; u.uSkyZ.value = camera.far * 0.9;
    r.setRenderTarget(A);
    const m = camera.layers.mask; camera.layers.set(0);
    r.render(this.scene, camera);
    camera.layers.mask = m;
  }

  stats() {
    let drawn = 0; for (const p of this.scene.children) drawn += p.geometry.drawRange.count === Infinity ? p.geometry.attributes.position.count : Math.min(p.geometry.drawRange.count, p.geometry.attributes.position.count);
    return { ...this.stat, drawn, nodes: this.nodes.size, roots: this.roots.size, inflight: this.inflight, pendingMeshes: this.pendingMeshes };
  }
}
