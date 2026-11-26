// Worker für den Modus „Cycles-Punkte“ (js/nahpunkte.js): tastet die Dreiecke der gebackenen Nahbereich-Kacheln flächengleich ab.
// Kein three.js hier (Module-Worker erben keine Importmap).
//
// Abtastung je Dreieck t (Fläche A): n = A / S_MIN² Punkte bei feinster Dichte; Punkt k liegt an der Stelle k der R2-Folge
// (Cranley-Patterson-verschoben, ins Dreieck gefaltet) und hat den Rang ρ = (k + φ_t) / n. Jedes Präfix ρ < (S_MIN/s)² ist
// damit eine gleichmäßige Abtastung mit Abstand s – die Laufzeit blendet Punkte je Abstand über ρ ein (keine Doppelungen).
// LOD-Baum (wie Potree, additiv): Ebene l hat Knoten der Kantenlänge ROOT/2^l und enthält die Punkte mit ρ im Band
// [ρ_{l-1}, ρ_l), ρ_l = 4^-(L-1-l). Ein Knoten wird erst erzeugt, wenn die Laufzeit ihn braucht (Abstand zur Kamera).
// Ein Punkt gehört genau dem Knoten (und Behälter), in dessen halboffener Box er liegt.
//
// Nachrichten:
//  {type:'cfg', smin, levels, root}
//  {type:'mesh', id, data, stride, offset, norm, idx, m(16)}  -> {type:'meshDone', id, roots:[[ix,iy,iz],…], box}
//  {type:'drop', id}
//  {type:'node', key, l, o:[x,y,z], size}                     -> {type:'node', key, n, pts(Uint16 ×4), nrm(Int8 ×4), mask}
//  {type:'tree', key, sets:[{pos, idx, aov, leaf}], smin, cap} -> {type:'tree', key, n, pts, nrm, bmin, bsize, smin}

let S_MIN = 0.015, LEVELS = 6, ROOT = 64;
const BIN = 8;                 // Behälter (m) für die Dreiecke
const A_SPLIT = 1.0;           // größere Dreiecke werden geteilt (begrenzt verworfene Kandidaten in kleinen Knoten)
const bins = new Map();        // "bx,by,bz" -> [{id, t: Float32Array(9·m), m}]
const meshBins = new Map();    // Mesh-ID -> Liste der Behälter-Schlüssel
const G = 1.32471795724474602596, A1 = 1 / G, A2 = 1 / (G * G);

function deq(data, norm) {
  if (!norm) return (v) => v;
  if (data instanceof Int16Array) return (v) => Math.max(v / 32767, -1);
  if (data instanceof Uint16Array) return (v) => v / 65535;
  if (data instanceof Int8Array) return (v) => Math.max(v / 127, -1);
  if (data instanceof Uint8Array) return (v) => v / 255;
  return (v) => v;
}

// Hash eines Dreiecks (aus den Ecken, mm-gerundet): drei Zufallszahlen in [0,1)
function triHash(t, o) {
  let h = 2166136261 >>> 0;
  for (let i = 0; i < 9; i++) { h ^= Math.round(t[o + i] * 1000) | 0; h = Math.imul(h, 16777619) >>> 0; }
  const r = () => { h ^= h >>> 15; h = Math.imul(h, 2246822519) >>> 0; h ^= h >>> 13; h = Math.imul(h, 3266489917) >>> 0; h ^= h >>> 16; return (h >>> 0) / 4294967296; };
  return [r(), r(), r()];
}

function addMesh(msg) {
  const { id, data, stride, offset, norm, idx, m, c, r } = msg;   // c/r: nur Behälter im Umkreis r (xz) um c behalten
  const t0 = performance.now();
  const dq = deq(data, norm);
  const nv = Math.floor((data.length - offset) / stride);
  const W = new Float32Array(nv * 3);
  for (let i = 0; i < nv; i++) {
    const b = offset + i * stride, x = dq(data[b]), y = dq(data[b + 1]), z = dq(data[b + 2]);
    W[i * 3] = m[0] * x + m[4] * y + m[8] * z + m[12];
    W[i * 3 + 1] = m[1] * x + m[5] * y + m[9] * z + m[13];
    W[i * 3 + 2] = m[2] * x + m[6] * y + m[10] * z + m[14];
  }
  const nt = idx ? Math.floor(idx.length / 3) : Math.floor(nv / 3);
  const per = new Map();   // Behälter -> wachsender Float32-Puffer {a, n} mit Dreiecken (9 Werte)
  const box = [1e9, 1e9, 1e9, -1e9, -1e9, -1e9];
  const tri = new Float64Array(9);
  const push = (a) => {    // a: 9 Werte; Dreieck in alle überlappten Behälter
    const x0 = Math.min(a[0], a[3], a[6]), y0 = Math.min(a[1], a[4], a[7]), z0 = Math.min(a[2], a[5], a[8]);
    const x1 = Math.max(a[0], a[3], a[6]), y1 = Math.max(a[1], a[4], a[7]), z1 = Math.max(a[2], a[5], a[8]);
    if (x0 < box[0]) box[0] = x0; if (y0 < box[1]) box[1] = y0; if (z0 < box[2]) box[2] = z0;
    if (x1 > box[3]) box[3] = x1; if (y1 > box[4]) box[4] = y1; if (z1 > box[5]) box[5] = z1;
    for (let bx = Math.floor(x0 / BIN); bx <= Math.floor(x1 / BIN); bx++)
      for (let by = Math.floor(y0 / BIN); by <= Math.floor(y1 / BIN); by++)
        for (let bz = Math.floor(z0 / BIN); bz <= Math.floor(z1 / BIN); bz++) {
          const k = bx + ',' + by + ',' + bz; let L = per.get(k);
          if (!L) per.set(k, L = { a: new Float32Array(9 * 64), n: 0 });
          if (L.n + 9 > L.a.length) { const g = new Float32Array(L.a.length * 2); g.set(L.a); L.a = g; }
          for (let i = 0; i < 9; i++) L.a[L.n + i] = a[i];
          L.n += 9;
        }
  };
  const area = (a) => {
    const ux = a[3] - a[0], uy = a[4] - a[1], uz = a[5] - a[2], vx = a[6] - a[0], vy = a[7] - a[1], vz = a[8] - a[2];
    const cx = uy * vz - uz * vy, cy = uz * vx - ux * vz, cz = ux * vy - uy * vx;
    return 0.5 * Math.sqrt(cx * cx + cy * cy + cz * cz);
  };
  const split = (a, depth) => {   // große Dreiecke an der längsten Kante halbieren
    const A = area(a);
    if (!(A > 1e-9)) return;
    if (A <= A_SPLIT || depth > 14) { push(a); return; }
    const e = [[0, 1, 2], [1, 2, 0], [2, 0, 1]].map(([i, j, k]) => [i, j, k,
      (a[j * 3] - a[i * 3]) ** 2 + (a[j * 3 + 1] - a[i * 3 + 1]) ** 2 + (a[j * 3 + 2] - a[i * 3 + 2]) ** 2]);
    e.sort((p, q) => q[3] - p[3]);
    const [i, j, k] = e[0];
    const mx = (a[i * 3] + a[j * 3]) / 2, my = (a[i * 3 + 1] + a[j * 3 + 1]) / 2, mz = (a[i * 3 + 2] + a[j * 3 + 2]) / 2;
    const P = (q) => [a[q * 3], a[q * 3 + 1], a[q * 3 + 2]];
    split([...P(i), mx, my, mz, ...P(k)], depth + 1);
    split([mx, my, mz, ...P(j), ...P(k)], depth + 1);
  };
  for (let t = 0; t < nt; t++) {
    for (let c = 0; c < 3; c++) {
      const v = idx ? idx[t * 3 + c] : t * 3 + c;
      tri[c * 3] = W[v * 3]; tri[c * 3 + 1] = W[v * 3 + 1]; tri[c * 3 + 2] = W[v * 3 + 2];
    }
    const A = area(tri);
    if (!(A > 1e-9)) continue;
    if (A <= A_SPLIT) push(tri); else split(Array.from(tri), 0);
  }
  const keys = [], roots = new Map();
  for (const [k, L] of per) {
    if (c) { const [bx, , bz] = k.split(',').map(Number); if (Math.hypot((bx + 0.5) * BIN - c[0], (bz + 0.5) * BIN - c[2]) > r + BIN) continue; }
    let B = bins.get(k); if (!B) bins.set(k, B = []);
    B.push({ id, t: L.a.slice(0, L.n) });
    keys.push(k);
    const [bx, by, bz] = k.split(',').map(Number), rr = ROOT / BIN;
    const rk = [Math.floor(bx / rr), Math.floor(by / rr), Math.floor(bz / rr)]; roots.set(rk.join(','), rk);
  }
  meshBins.set(id, keys);
  postMessage({ type: 'meshDone', id, roots: [...roots.values()], box, bins: keys, ms: performance.now() - t0 });
}

function dropMesh(id) {
  for (const k of meshBins.get(id) || []) {
    const B = bins.get(k); if (!B) continue;
    const f = B.filter((c) => c.id !== id); if (f.length) bins.set(k, f); else bins.delete(k);
  }
  meshBins.delete(id);
}

// Punkte eines Knotens erzeugen
function genNode({ key, l, o, size }) {
  const L = LEVELS;
  const rhoHi = Math.pow(4, -(L - 1 - l)), rhoLo = l === 0 ? 0 : Math.pow(4, -(L - l));
  const inv2 = 1 / (S_MIN * S_MIN);
  const X0 = o[0], Y0 = o[1], Z0 = o[2], X1 = X0 + size, Y1 = Y0 + size, Z1 = Z0 + size, hs = size / 2;
  let cap = 16384, n = 0, pts = new Uint16Array(cap * 4), nrm = new Int8Array(cap * 4), mask = 0;
  const grow = () => { cap *= 2; const p2 = new Uint16Array(cap * 4); p2.set(pts); pts = p2; const n2 = new Int8Array(cap * 4); n2.set(nrm); nrm = n2; };
  const qs = 65535 / size;
  for (let bx = Math.floor(X0 / BIN); bx < Math.ceil(X1 / BIN); bx++)
    for (let by = Math.floor(Y0 / BIN); by < Math.ceil(Y1 / BIN); by++)
      for (let bz = Math.floor(Z0 / BIN); bz < Math.ceil(Z1 / BIN); bz++) {
        const B = bins.get(bx + ',' + by + ',' + bz); if (!B) continue;
        // Schnitt Knoten ∩ Behälter (halboffen)
        const cx0 = Math.max(X0, bx * BIN), cy0 = Math.max(Y0, by * BIN), cz0 = Math.max(Z0, bz * BIN);
        const cx1 = Math.min(X1, (bx + 1) * BIN), cy1 = Math.min(Y1, (by + 1) * BIN), cz1 = Math.min(Z1, (bz + 1) * BIN);
        for (const c of B) {
          const T = c.t;
          for (let q = 0; q < T.length; q += 9) {
            const ax = T[q], ay = T[q + 1], az = T[q + 2], bx_ = T[q + 3], by_ = T[q + 4], bz_ = T[q + 5], cx = T[q + 6], cy = T[q + 7], cz = T[q + 8];
            const tx0 = Math.min(ax, bx_, cx), tx1 = Math.max(ax, bx_, cx);
            if (tx1 < cx0 || tx0 >= cx1) continue;
            const ty0 = Math.min(ay, by_, cy), ty1 = Math.max(ay, by_, cy);
            if (ty1 < cy0 || ty0 >= cy1) continue;
            const tz0 = Math.min(az, bz_, cz), tz1 = Math.max(az, bz_, cz);
            if (tz1 < cz0 || tz0 >= cz1) continue;
            // Kind-Belegung (für die Verfeinerung): Oktanten, die die Dreiecksbox schneidet
            if (l < L - 1) {
              for (let oc = 0; oc < 8; oc++) {
                if (mask & (1 << oc)) continue;
                const ox = X0 + (oc & 1) * hs, oy = Y0 + ((oc >> 1) & 1) * hs, oz = Z0 + ((oc >> 2) & 1) * hs;
                if (tx1 >= ox && tx0 < ox + hs && ty1 >= oy && ty0 < oy + hs && tz1 >= oz && tz0 < oz + hs) mask |= 1 << oc;
              }
            }
            const ux = bx_ - ax, uy = by_ - ay, uz = bz_ - az, vx = cx - ax, vy = cy - ay, vz = cz - az;
            let nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx;
            const nl = Math.sqrt(nx * nx + ny * ny + nz * nz); if (!(nl > 1e-12)) continue;
            const A = 0.5 * nl, nt = A * inv2;
            const h = triHash(T, q), phi = h[0];
            const k0 = Math.max(0, Math.ceil(nt * rhoLo - phi)), k1 = Math.ceil(nt * rhoHi - phi);
            if (k1 <= k0) continue;
            nx /= nl; ny /= nl; nz /= nl;
            const n8x = Math.round(nx * 127), n8y = Math.round(ny * 127), n8z = Math.round(nz * 127);
            for (let k = k0; k < k1; k++) {
              let u = (0.5 + A1 * k + h[1]) % 1, v = (0.5 + A2 * k + h[2]) % 1;
              if (u + v > 1) { u = 1 - u; v = 1 - v; }
              const px = ax + u * ux + v * vx, py = ay + u * uy + v * vy, pz = az + u * uz + v * vz;
              if (px < cx0 || px >= cx1 || py < cy0 || py >= cy1 || pz < cz0 || pz >= cz1) continue;
              if (n >= cap) grow();
              const j = n * 4;
              pts[j] = Math.min(65535, Math.max(0, Math.round((px - X0) * qs)));
              pts[j + 1] = Math.min(65535, Math.max(0, Math.round((py - Y0) * qs)));
              pts[j + 2] = Math.min(65535, Math.max(0, Math.round((pz - Z0) * qs)));
              pts[j + 3] = Math.min(65535, Math.floor((k + phi) / nt * 65535));
              nrm[j] = n8x; nrm[j + 1] = n8y; nrm[j + 2] = n8z; nrm[j + 3] = 0;
              n++;
            }
          }
        }
      }
  // nach ρ sortieren: die Laufzeit zeichnet nur das Präfix, das beim nächsten Abstand des Knotens gebraucht wird
  const ord = new Uint32Array(n); for (let i = 0; i < n; i++) ord[i] = i;
  ord.sort((p, q) => pts[p * 4 + 3] - pts[q * 4 + 3]);
  const P = new Uint16Array(n * 4), N = new Int8Array(n * 4);
  for (let j = 0; j < n; j++) { const i = ord[j] * 4, o = j * 4; P[o] = pts[i]; P[o + 1] = pts[i + 1]; P[o + 2] = pts[i + 2]; P[o + 3] = pts[i + 3];
    N[o] = nrm[i]; N[o + 1] = nrm[i + 1]; N[o + 2] = nrm[i + 2]; N[o + 3] = nrm[i + 3]; }
  postMessage({ type: 'node', key, n, pts: P, nrm: N, mask }, [P.buffer, N.buffer]);
}

// Baum-Variante (Einheitsraum): alle Punkte bis zur feinsten Dichte, nach ρ sortiert (Präfix = gleichmäßig ausgedünnt)
function genTree({ key, sets, smin, cap }) {
  const tris = [];   // [ax..cz, leaf, aovA, aovB, aovC]
  let area = 0;
  for (const s of sets) {
    const p = s.pos, I = s.idx, nt = I ? I.length / 3 : p.length / 9;
    for (let t = 0; t < nt; t++) {
      const v = [0, 1, 2].map((c) => (I ? I[t * 3 + c] : t * 3 + c));
      const a = v.flatMap((i) => [p[i * 3], p[i * 3 + 1], p[i * 3 + 2]]);
      const ux = a[3] - a[0], uy = a[4] - a[1], uz = a[5] - a[2], vx = a[6] - a[0], vy = a[7] - a[1], vz = a[8] - a[2];
      const cx = uy * vz - uz * vy, cy = uz * vx - ux * vz, cz = ux * vy - uy * vx;
      const A = 0.5 * Math.hypot(cx, cy, cz); if (!(A > 1e-12)) continue;
      area += A;
      tris.push({ a, A, n: [cx / (2 * A), cy / (2 * A), cz / (2 * A)], leaf: !!s.leaf, aov: s.aov ? v.map((i) => s.aov[i * 2 + 1]) : [0, 0, 0] });
    }
  }
  smin = Math.max(smin, Math.sqrt(area / cap));
  const inv2 = 1 / (smin * smin);
  let n = 0; const tmp = [];
  for (const T of tris) {
    const nt = T.A * inv2, h = triHash(T.a, 0), phi = h[0], k1 = Math.ceil(nt - phi);
    const a = T.a;
    for (let k = 0; k < k1; k++) {
      let u = (0.5 + A1 * k + h[1]) % 1, v = (0.5 + A2 * k + h[2]) % 1;
      if (u + v > 1) { u = 1 - u; v = 1 - v; }
      const w = 1 - u - v;
      tmp.push(a[0] + u * (a[3] - a[0]) + v * (a[6] - a[0]), a[1] + u * (a[4] - a[1]) + v * (a[7] - a[1]), a[2] + u * (a[5] - a[2]) + v * (a[8] - a[2]),
        (k + phi) / nt, T.n[0], T.n[1], T.n[2], T.leaf ? (w * T.aov[0] + u * T.aov[1] + v * T.aov[2]) : -1);
      n++;
    }
  }
  const ord = new Uint32Array(n); for (let i = 0; i < n; i++) ord[i] = i;
  ord.sort((p, q) => tmp[p * 8 + 3] - tmp[q * 8 + 3]);
  const bmin = [1e9, 1e9, 1e9], bmax = [-1e9, -1e9, -1e9];
  for (let i = 0; i < n; i++) for (let c = 0; c < 3; c++) { bmin[c] = Math.min(bmin[c], tmp[i * 8 + c]); bmax[c] = Math.max(bmax[c], tmp[i * 8 + c]); }
  const bsize = bmax.map((v, c) => Math.max(v - bmin[c], 1e-6));
  const P = new Uint16Array(n * 4), N = new Int8Array(n * 4);
  for (let j = 0; j < n; j++) {
    const i = ord[j], b = i * 8;
    for (let c = 0; c < 3; c++) P[j * 4 + c] = Math.round((tmp[b + c] - bmin[c]) / bsize[c] * 65535);
    P[j * 4 + 3] = Math.min(65535, Math.floor(tmp[b + 3] * 65535));
    N[j * 4] = Math.round(tmp[b + 4] * 127); N[j * 4 + 1] = Math.round(tmp[b + 5] * 127); N[j * 4 + 2] = Math.round(tmp[b + 6] * 127);
    N[j * 4 + 3] = tmp[b + 7] < 0 ? -127 : Math.round(Math.min(Math.max(tmp[b + 7], 0), 1) * 127);
  }
  postMessage({ type: 'tree', key, n, pts: P, nrm: N, bmin, bsize, smin }, [P.buffer, N.buffer]);
}

onmessage = (e) => {
  const m = e.data;
  try {
    if (m.type === 'cfg') { S_MIN = m.smin; LEVELS = m.levels; ROOT = m.root; }
    else if (m.type === 'mesh') addMesh(m);
    else if (m.type === 'drop') dropMesh(m.id);
    else if (m.type === 'node') genNode(m);
    else if (m.type === 'tree') genTree(m);
  } catch (err) { postMessage({ type: 'error', key: m.key, id: m.id, msg: String(err && err.stack || err) }); }
};
