// Schneidet im ausgelieferten Detailmodell (web/assets/city/detail/{street,ground,street_furniture}.glb) die Dreiecke im
// Fußabdruck von Kröpcke-Eingang G aus (data/detail_replace/ubahn_G.json). Grund: die Detail-Straße lag bisher ungeschnitten
// über der Öffnung von G (blender/apply_landmark_replace.py ist für die U-Bahn-Fußabdrücke nie bis web/assets gelaufen);
// das Pflaster ringsum liefert schon ground/ubahn (Flicken im Fußabdruck). Nur G – die anderen Eingänge bleiben unberührt.
//   NODE_PATH=<npx-Cache>/node_modules node pipeline/scans/kroepcke_eingang_detailschnitt.mjs
// Sicherung der Originale: data/detail_backup_vor_G/ (einmalig).
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..');
const req = createRequire((process.env.NODE_PATH || '').split(path.delimiter)[0] + '/');
const { NodeIO } = req('@gltf-transform/core');
const { ALL_EXTENSIONS } = req('@gltf-transform/extensions');
const { MeshoptDecoder, MeshoptEncoder } = req('meshoptimizer');
await MeshoptDecoder.ready; await MeshoptEncoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });

const J = JSON.parse(fs.readFileSync(path.join(ROOT, 'data/detail_replace/ubahn_G.json'), 'utf8'));
const polys = J.footprints, y0 = J.ymin ?? -2, y1 = J.ymax ?? 60;
const inside = (poly, x, z) => { let c = false; for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) { const [xi, zi] = poly[i], [xj, zj] = poly[j]; if ((zi > z) !== (zj > z) && x < (xj - xi) * (z - zi) / ((zj - zi) || 1e-12) + xi) c = !c; } return c; };
const BAK = path.join(ROOT, 'data/detail_backup_vor_G'); fs.mkdirSync(BAK, { recursive: true });
for (const name of J.files) {
  const fn = path.join(ROOT, 'web/assets/city/detail', name + '.glb');
  if (!fs.existsSync(fn)) continue;
  const bak = path.join(BAK, name + '.glb'); if (!fs.existsSync(bak)) fs.copyFileSync(fn, bak);
  const doc = await io.read(bak);                    // immer vom Original aus schneiden (wiederholbar)
  let removed = 0;
  for (const node of doc.getRoot().listNodes()) {
    const mesh = node.getMesh(); if (!mesh) continue;
    const M = node.getWorldMatrix();
    for (const prim of mesh.listPrimitives()) {
      const pos = prim.getAttribute('POSITION'), ind = prim.getIndices(); if (!pos || !ind) continue;
      const P = pos.getArray(), I = ind.getArray(), keep = [];
      const q = !pos.getNormalized() ? 1 : P instanceof Int16Array ? 1 / 32767 : P instanceof Uint16Array ? 1 / 65535 : P instanceof Int8Array ? 1 / 127 : P instanceof Uint8Array ? 1 / 255 : 1;
      const W = (k) => { const x = P[3 * k] * q, y = P[3 * k + 1] * q, z = P[3 * k + 2] * q; return [M[0] * x + M[4] * y + M[8] * z + M[12], M[1] * x + M[5] * y + M[9] * z + M[13], M[2] * x + M[6] * y + M[10] * z + M[14]]; };
      for (let t = 0; t < I.length; t += 3) {
        const a = W(I[t]), b = W(I[t + 1]), c = W(I[t + 2]);
        const cx = (a[0] + b[0] + c[0]) / 3, cy = (a[1] + b[1] + c[1]) / 3, cz = (a[2] + b[2] + c[2]) / 3;
        if (cy > y0 && cy < y1 && polys.some((p) => inside(p, cx, cz))) { removed++; continue; }
        keep.push(I[t], I[t + 1], I[t + 2]);
      }
      if (keep.length !== I.length) ind.setArray(new (I.constructor)(keep));
    }
  }
  if (!removed) { fs.copyFileSync(bak, fn); console.log(name, 'unverändert'); continue; }
  const tmp = path.join(BAK, '_neu_' + name + '.glb'); await io.write(tmp, doc);   // Endung .glb (sonst schreibt gltf-transform .gltf + .bin + Texturen)
  for (let k = 0; ; k++) { try { fs.copyFileSync(tmp, fn); break; } catch (e) { if (k > 40) throw e; await new Promise((r) => setTimeout(r, 250)); } }
  fs.rmSync(tmp);
  console.log(name, 'Dreiecke entfernt:', removed, '->', fs.statSync(fn).size, 'Bytes');
}
