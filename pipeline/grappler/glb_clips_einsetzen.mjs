// Animationen aus einer frisch exportierten GLB (Quelle) in eine fertige Figuren-GLB (Ziel) einsetzen, ohne Mesh/Skin anzufassen.
// Kanäle werden per Knotenname zugeordnet; gleichnamige Clips im Ziel werden ersetzt. Prüft, dass die Ruhelage (TRS) der
// beteiligten Knoten in Quelle und Ziel übereinstimmt (sonst wären die Clips gegen ein anderes Skelett gebaut).
//   node pipeline/grappler/glb_clips_einsetzen.mjs <ziel.glb> <quelle.glb> <aus.glb> [Präfix-Filter, z. B. bv9_Grapple]
import fs from 'node:fs';

function lesen(p) {
  const b = fs.readFileSync(p);
  if (b.readUInt32LE(0) !== 0x46546c67) throw new Error(p + ': keine GLB');
  let o = 12, json = null, bin = null;
  while (o < b.length) {
    const len = b.readUInt32LE(o), typ = b.readUInt32LE(o + 4), d = b.subarray(o + 8, o + 8 + len);
    if (typ === 0x4e4f534a) json = JSON.parse(d.toString('utf8')); else if (typ === 0x004e4942) bin = Buffer.from(d);
    o += 8 + len;
  }
  return { json, bin };
}
function schreiben(p, json, bin) {
  let js = Buffer.from(JSON.stringify(json), 'utf8'); const pad = (4 - (js.length % 4)) % 4; js = Buffer.concat([js, Buffer.alloc(pad, 0x20)]);
  const bpad = (4 - (bin.length % 4)) % 4; bin = Buffer.concat([bin, Buffer.alloc(bpad)]);
  const h = Buffer.alloc(12); h.writeUInt32LE(0x46546c67, 0); h.writeUInt32LE(2, 4); h.writeUInt32LE(12 + 8 + js.length + 8 + bin.length, 8);
  const c1 = Buffer.alloc(8); c1.writeUInt32LE(js.length, 0); c1.writeUInt32LE(0x4e4f534a, 4);
  const c2 = Buffer.alloc(8); c2.writeUInt32LE(bin.length, 0); c2.writeUInt32LE(0x004e4942, 4);
  fs.writeFileSync(p, Buffer.concat([h, c1, js, c2, bin]));
}
const KOMP = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4, MAT4: 16 };
function accDaten(g, i) {
  const a = g.json.accessors[i], bv = g.json.bufferViews[a.bufferView];
  if (a.componentType !== 5126) throw new Error('nur float-Accessoren');
  const n = a.count * KOMP[a.type], st = bv.byteStride || 0;
  if (st && st !== KOMP[a.type] * 4) throw new Error('verschachtelte bufferViews nicht unterstützt');
  const off = (bv.byteOffset || 0) + (a.byteOffset || 0);
  return Buffer.from(g.bin.subarray(off, off + n * 4));
}

const [zielP, quelleP, ausP, filt] = process.argv.slice(2);
const Z = lesen(zielP), Q = lesen(quelleP);
const zName = new Map(Z.json.nodes.map((n, i) => [n.name, i]));
const neu = Q.json.animations.filter((a) => !filt || a.name.startsWith(filt));
if (!neu.length) throw new Error('keine passenden Clips in der Quelle');
// Ruhelage vergleichen
let maxD = 0, schlecht = [];
const benutzt = new Set(neu.flatMap((a) => a.channels.map((c) => c.target.node)));
for (const qi of benutzt) {
  const qn = Q.json.nodes[qi], zi = zName.get(qn.name);
  if (zi === undefined) { schlecht.push(qn.name + ' fehlt im Ziel'); continue; }
  const zn = Z.json.nodes[zi];
  for (const [f, std] of [['translation', [0, 0, 0]], ['rotation', [0, 0, 0, 1]]]) {
    const a = qn[f] || std, b = zn[f] || std;
    let d = 0; for (let j = 0; j < a.length; j++) d = Math.max(d, Math.abs(a[j] - b[j]));
    if (f === 'rotation') { let d2 = 0; for (let j = 0; j < 4; j++) d2 = Math.max(d2, Math.abs(a[j] + b[j])); d = Math.min(d, d2); }
    maxD = Math.max(maxD, d); if (d > 2e-3) schlecht.push(`${qn.name}.${f} Δ${d.toFixed(4)}`);
  }
}
const namen = new Set(neu.map((a) => a.name));
Z.json.animations = (Z.json.animations || []).filter((a) => !namen.has(a.name));
const teile = [Z.bin]; let len = Z.bin.length;
const bvIdx = (buf) => {
  const pad = (4 - (len % 4)) % 4; if (pad) { teile.push(Buffer.alloc(pad)); len += pad; }
  Z.json.bufferViews.push({ buffer: 0, byteOffset: len, byteLength: buf.length }); teile.push(buf); len += buf.length;
  return Z.json.bufferViews.length - 1;
};
for (const a of neu) {
  const samplers = [], channels = [], accMap = new Map();
  const acc = (qi) => {
    if (accMap.has(qi)) return accMap.get(qi);
    const qa = Q.json.accessors[qi], na = { bufferView: bvIdx(accDaten(Q, qi)), componentType: 5126, count: qa.count, type: qa.type };
    if (qa.min) na.min = qa.min; if (qa.max) na.max = qa.max;
    Z.json.accessors.push(na); accMap.set(qi, Z.json.accessors.length - 1); return Z.json.accessors.length - 1;
  };
  a.channels.forEach((c) => {
    const zi = zName.get(Q.json.nodes[c.target.node].name); if (zi === undefined) return;
    const s = a.samplers[c.sampler];
    samplers.push({ input: acc(s.input), output: acc(s.output), interpolation: s.interpolation || 'LINEAR' });
    channels.push({ sampler: samplers.length - 1, target: { node: zi, path: c.target.path } });
  });
  Z.json.animations.push({ name: a.name, samplers, channels });
}
Z.bin = Buffer.concat(teile); Z.json.buffers[0].byteLength = Z.bin.length;
schreiben(ausP, Z.json, Z.bin);
console.log(JSON.stringify({ eingesetzt: neu.map((a) => a.name), ruhelage_max_abweichung: +maxD.toFixed(5), probleme: schlecht.slice(0, 8), clips_gesamt: Z.json.animations.length, mb: +(fs.statSync(ausP).size / 1e6).toFixed(2) }));
