# Kröpcke-Boden im Atmosphäre-Modus: Pflaster + Cycles-Himmelssicht im Verdecker-Shader

Assets (fertig, von `pipeline/kroepcke_cycles/bake_ao.py`):

| Datei | Inhalt |
|---|---|
| `web/assets/textures/kroepcke_ao.png` | 2048², 8-bit Grau, **linear**: Himmelssicht (kosinusgewichtet, weißer Himmel, keine Sonne) der von oben sichtbaren Fläche. 1 = freier Himmel |
| `web/assets/textures/kroepcke_ao_info.png` | 2048² RGB: R = Höhe Spiel-Y der Draufsicht-Fläche `(y+12)/48`, G = Asphalt-Maske, B = Geometrie getroffen |
| `web/assets/textures/kroepcke_ao.json` | Ausdehnung `minX=-80, minZ=-80, maxX=80, maxZ=80` (7,8 cm/px), Kodierung |
| `web/assets/textures/polyhaven/granite_tile/*_1k.jpg` | Platten (2,30 m), diff/nor_gl/rough, CC0 |
| `web/assets/textures/polyhaven/asphalt_02/*_1k.jpg` | Asphalt (3,00 m), diff/nor_gl/rough, CC0 |

UV (three.js, `flipY = true`): `u = (x - minX) / (maxX - minX)`, `v = 1 - (z - minZ) / (maxZ - minZ)`.

## 0. WICHTIG: Am Kröpcke-Platz fehlt bislang der Boden-Verdecker

Der Platz um die Uhr (etwa x −60…60, z −10…80) hat **kein Kollisions-Mesh** – nur das Höhenraster
`ground/heightfield.bin` (`world.hf`). `setOccluders(world.colliders)` zeichnet dort also gar keinen Boden, die
Lücken zwischen den Punkten zeigen dort nichts davon. Probe (Blender-Raycast über alle Kollisions-/Detail-GLBs):
Spiel (10, z 20), (−10, z 30), (5, z 8) → kein Treffer; Höhenraster dort −0,12…−0,26 m.
Deshalb einen Höhenraster-Verdecker dazugeben (≈ 103 k Vertices bei ±160 m, 1-m-Raster):

```js
// Höhenraster -> Verdecker-Mesh (nur um den Kröpcke), 3 cm unter dem echten Boden gegen Z-Fighting mit collision_ground
function hfOccluder(hf, minX = -160, minZ = -160, maxX = 160, maxZ = 160) {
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
```
(Der Name enthält keins der Filterwörter aus `pointcloud.js`/`atmo.js` und wird nicht weggefiltert.)

## 1. Texturen laden (in `AtmoCloud`, z. B. im Konstruktor oder `init()`)

```js
// Kröpcke-Boden: Poly-Haven-Platten/Asphalt + Cycles-Himmelssicht (pipeline/kroepcke_cycles)
const TL = new THREE.TextureLoader(), TX = 'assets/textures/';
const aniso = Math.min(8, this.renderer?.capabilities?.getMaxAnisotropy?.() || 4);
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
```

## 2. Uniform-Liste des Verdecker-Materials (`setOccluders`, `uniforms: { … }` ergänzen)

```js
uKOn: a.uKOn, uKBox: a.uKBox, uKH: a.uKH, uKAO: a.uKAO, uKInfo: a.uKInfo,
uPaveD: a.uPaveD, uPaveN: a.uPaveN, uPaveR: a.uPaveR, uAsphD: a.uAsphD, uAsphN: a.uAsphN,
uPaveGain: a.uPaveGain, uAsphGain: a.uAsphGain, uKTint: a.uKTint, uWet: a.uWet,
```

## 3. `OCC_FRAG` – vollständiger Ersatz

(`uSunDir`, `uSunCol` kommen aus `FOG_GLSL`; `shadowAt`, `figShadow` aus `SHADOW_GLSL`; Rest wie bisher.)

```glsl
uniform vec3 uCam, uSkyUp, uSkySide, uBounce;
uniform sampler2D uKAO, uKInfo, uPaveD, uPaveN, uPaveR, uAsphD, uAsphN;
uniform vec4 uKBox; uniform vec2 uKH; uniform vec3 uKTint;
uniform float uKOn, uPaveGain, uAsphGain, uWet;
${FOG_GLSL}
${SHADOW_GLSL}
varying vec3 vW;
// OpenGL-Normal-Map auf horizontaler Fläche (u = +X, v = +Z, flipY) -> Weltnormale
vec3 kNrm(sampler2D t, vec2 uv){ vec3 m = texture2D(t, uv).xyz * 2.0 - 1.0; return vec3(m.x, m.z, m.y); }
void main(){
  vec3 n = normalize(cross(dFdx(vW), dFdy(vW))); vec3 V = uCam - vW; float d = length(V); V /= max(d, 1e-3);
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
}
```

## Hinweise

- Außerhalb der Karte (|x| oder |z| > 80 m) und bei `uKOn = 0` ist das Ergebnis exakt der bisherige Shader.
- `skyAO` dunkelt nur Himmel/Bounce ab (die Sonne hat ihre eigenen Schattenkaskaden) – Fuß von Fassaden, Treppenabgänge,
  Passerelle-Grube und Pflanzkübel an der Uhr werden weich dunkler.
- Höhenabgleich: Die Info-Karte enthält die Höhe der von oben sichtbaren Fläche; Flächen, die mehr als ~1 m davon
  abweichen (Untergeschoss, Decken, Dächer über der Karte), bekommen kein AO (bleiben wie bisher).
- Kosten: 1 + 1 Textur-Lookups außerhalb, ~9 auf horizontalen Flächen im Kartenbereich (nur Lücken-/Verdeckerpixel).
- Helligkeit feinjustieren über `uPaveGain` (Platten) und `uKTint`; Debug: `__game.pc.au.uKOn.value = 0/1` zum Vergleich.
- Neu backen (headless, ~1 min auf RTX): `blender -b --factory-startup -P pipeline/kroepcke_cycles/bake_ao.py -- --ohne-referenz`
  (`--res 4096`, `--half 120` für größere Fläche; danach `kroepcke_ao.json` liefert die neue Ausdehnung automatisch).
- Ziel-Look: `screenshots_2026-11-23/cycles_kroepcke_referenz.jpg`.
