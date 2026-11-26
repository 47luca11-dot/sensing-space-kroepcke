// Arbeitsspeicher: statische Geometrie braucht ihre CPU-Kopie nach dem Hochladen auf die GPU nicht mehr.
// releaseAfterUpload(geo) rechnet Hüllkörper vorab (Frustum-Culling, Box3.setFromObject) und gibt danach je Attribut/Index
// das Array frei, sobald three.js es hochgeladen hat (offizielles onUpload-Muster). Nur für Geometrie, die später weder auf
// der CPU gelesen (Raycast, Abtasten) noch verändert wird – die Kollision hat eigene Kopien (world.colliders / BVH).
import * as THREE from 'three';

// Dieselben Texturbilder (textures/plaster.jpg, tex/pavers.jpg …) werden von Hunderten Stadt-GLBs referenziert. Ohne Cache lädt
// und dekodiert jede Datei sie erneut (Hunderte parallele Anfragen/Dekodierungen – dabei schlugen einzelne fehl:
// „GLTFLoader: Couldn't load texture …“). THREE.Cache nur für diese gemeinsamen Bildordner (…/textures/, …/tex/):
// GLB-/Binärdateien und Einzelbilder (Lightmaps) sollen nicht dauerhaft im Speicher bleiben.
THREE.Cache.enabled = true;
{
  const add = THREE.Cache.add.bind(THREE.Cache);
  THREE.Cache.add = (key, file) => { if (/\/(textures|tex)\/[^/]+\.(jpe?g|png|webp)$/i.test(String(key))) add(key, file); };
}

function drop() { this.array = null; }

// Nach einem WebGL-Kontextverlust (GPU-Reset, Speicherdruck im Hintergrund-Tab) lädt three.js alles neu hoch – freigegebene
// Geometrie und die per Durchgang erzeugten 1-Kanal-Lightmaps (nahbereich.js _toRed) gibt es dann nicht mehr. Statt mit
// Fehlern weiterzulaufen, lädt die Seite nach der Wiederherstellung neu (gleiche URL = gleiche Figur/Ansicht).
const watched = new WeakSet();
export function reloadOnContextRestore(renderer) {
  const c = renderer && renderer.domElement;
  if (!c || watched.has(c)) return;
  watched.add(c);
  c.addEventListener('webglcontextrestored', () => { console.warn('WebGL-Kontext wiederhergestellt – Seite wird neu geladen'); location.reload(); });
}

export function releaseAfterUpload(g) {
  if (!g || g.userData.__release) return g;
  g.userData.__release = true;
  if (!g.boundingBox) g.computeBoundingBox();
  if (!g.boundingSphere) g.computeBoundingSphere();
  for (const k in g.attributes) { const a = g.attributes[k]; (a.isInterleavedBufferAttribute ? a.data : a).onUpload(drop); }
  if (g.index) g.index.onUpload(drop);
  return g;
}
