// Grappler: Zielen (Schulterkamera + Fadenkreuz), Haken mit Seil abschießen, am Seil pendeln, einholen, lösen,
// an Dachkanten hochziehen. Schnittstelle zur Figur: player.grapple (siehe pipeline/grappler/BEWEGUNG.md).
//
// Physik: Massepunkt im Körperschwerpunkt C (≈ 1,0 m über den Füßen). Das Seil hängt an der Seilhand G = C + u·1,05
// (u = Körperachse, am straffen Seil Richtung Anker). Seil = einseitige Abstandsbedingung |Anker − C| ≤ Lc (nur Zug,
// nie Druck, kein Federn -> kein Gummiband). Schwerkraft wie beim Laufen (P.gravity), quadratischer Luftwiderstand,
// Pumpen/Lenken senkrecht zum Seil, Seilwinde mit Beschleunigungs- und Kraftgrenze (Motor wird bei hoher Seilkraft
// langsamer), Kollision: Kugel-Sweep + Kapsel der Spieler-Kollision + Boden-/Deckenstrahlen.
import * as THREE from 'three';
import { P } from './player.js';

export const GR = {
  range: 70,            // m, maximale Seillänge / Zielweite (ab der Seilhand)
  hookSpeed: 70,        // m/s Hakenflug
  backSpeed: 45,        // m/s Haken zurückholen (nach Lösen / Fehlschuss)
  gripH: 2.05,          // m Füße -> Seilhand am gestreckten Arm (aus der Figur, BEWEGUNG.md)
  comH: 1.0,            // m Füße -> Schwerpunkt
  minLen: 0.45,         // m kürzeste Seillänge Hand -> Anker beim Einholen
  reelMax: 9.0,         // m/s Einholgeschwindigkeit der Winde
  reelAcc: 16,          // m/s² Anlauf der Winde (Trommel-Trägheit)
  reelMaxA: 2.3,        // Motor-Grenze: Seilkraft je Masse in g (darüber wird die Winde langsamer)
  lowerV: 2.5,          // m/s Seil nachlassen (C halten)
  drag: 0.0032,         // 1/m quadratischer Luftwiderstand (ρ·cw·A / 2m), Endgeschwindigkeit ~65 m/s
  dragLin: 0.03,        // 1/s
  pump: 3.6,            // m/s² Pumpen/Lenken am straffen Seil (Körperschwung)
  airCtl: 0.9,          // m/s² Lenken am schlaffen Seil
  bodyR: 0.34,          // m Körperradius für die Kollision
  ledgeDur: 1.05,       // s Hochziehen über die Kante
  ropeR: 0.005,         // m Seilradius (Ø 1 cm)
};

const UP = new THREE.Vector3(0, 1, 0), DOWN = new THREE.Vector3(0, -1, 0);
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const damp = (a, b, k, dt) => a + (b - a) * (1 - Math.exp(-k * dt));
const smooth = (x) => { x = clamp(x, 0, 1); return x * x * (3 - 2 * x); };
const wrap = (a) => Math.atan2(Math.sin(a), Math.cos(a));

// Strahl gegen alle Kollisions-BVHs: { dist, point, normal (zum Strahl-Ursprung gedreht), name } oder null
const _ray = new THREE.Ray();
function rayHit(world, o, d, far, out) {
  _ray.origin.copy(o); _ray.direction.copy(d);
  let bd = far, found = false;
  for (const c of world.colliders) {
    if (!_ray.intersectsBox(c.box)) continue;
    const h = c.bvh.raycastFirst(_ray, THREE.DoubleSide, 0, bd);
    if (h && h.distance < bd) { bd = h.distance; found = true; out.point.copy(h.point); out.normal.copy(h.face.normal); out.name = c.name; }
  }
  if (!found) return null;
  out.dist = bd;
  if (out.normal.dot(d) > 0) out.normal.negate();
  return out;
}
const mkHit = () => ({ dist: 0, point: new THREE.Vector3(), normal: new THREE.Vector3(), name: '' });

// ---------------------------------------------------------------- Seil-Darstellung
// Verlet-Kette (Durchhang/Schlackern bei wenig Spannung, gerade bei Zug) + dünne Röhre. Die Röhre wird im Vertex-Shader auf
// mindestens ~1,4 px verbreitert, damit das 1-cm-Seil auch in 40 m Entfernung nicht flimmert/verschwindet.
class RopeVisual {
  constructor(scene) {
    this.N = 44; this.R = 6;
    const N = this.N, R = this.R;
    this.p = new Float32Array(N * 3); this.q = new Float32Array(N * 3);
    this.init = false;
    const geo = new THREE.BufferGeometry();
    this.pos = new THREE.BufferAttribute(new Float32Array(N * R * 3), 3); this.pos.setUsage(THREE.DynamicDrawUsage);
    this.nor = new THREE.BufferAttribute(new Float32Array(N * R * 3), 3); this.nor.setUsage(THREE.DynamicDrawUsage);
    this.uv = new THREE.BufferAttribute(new Float32Array(N * R * 2), 2); this.uv.setUsage(THREE.DynamicDrawUsage);
    const idx = [];
    for (let i = 0; i < N - 1; i++) for (let j = 0; j < R; j++) {
      const a = i * R + j, b = i * R + (j + 1) % R, c = (i + 1) * R + j, d = (i + 1) * R + (j + 1) % R;
      idx.push(a, c, b, b, c, d);
    }
    geo.setIndex(idx); geo.setAttribute('position', this.pos); geo.setAttribute('normal', this.nor); geo.setAttribute('uv', this.uv);
    this.geo = geo;
    // technisches Kunstfaserseil (Dyneema-artig): hellgrau, leicht glänzend, feines Flechtmuster + orange Kennfaden
    const mat = new THREE.MeshStandardMaterial({ color: 0xa9adb2, roughness: 0.34, metalness: 0.0, envMapIntensity: 0.7 });
    this.uPix = { value: 0.001 }; this.uR = { value: GR.ropeR };
    mat.onBeforeCompile = (sh) => {
      sh.uniforms.uPix = this.uPix; sh.uniforms.uRopeR = this.uR;
      sh.vertexShader = 'uniform float uPix; uniform float uRopeR;\n' + sh.vertexShader.replace('#include <begin_vertex>',
        `#include <begin_vertex>
        { float dC = length((modelMatrix * vec4(position, 1.0)).xyz - cameraPosition);
          transformed += objectNormal * (max(uRopeR, dC * uPix) - uRopeR); }`);
      sh.fragmentShader = sh.fragmentShader.replace('#include <color_fragment>',
        `#include <color_fragment>
        { float s = vUv.x * 520.0 + vUv.y * 12.566;           // Flechtung (~1,2 cm Steigung)
          float fw = fwidth(vUv.x * 520.0);
          float k = clamp(1.0 - fw * 0.35, 0.0, 1.0);
          diffuseColor.rgb *= 1.0 - k * 0.22 * (0.5 + 0.5 * sin(s));
          float tr = fract(vUv.y - vUv.x * 28.0);              // Kennfaden als Spirale
          float tk = clamp(1.0 - fw * 0.08, 0.0, 1.0);
          diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.62, 0.20, 0.04), tk * 0.85 * (1.0 - smoothstep(0.06, 0.1, tr))); }`);
      sh.vertexShader = sh.vertexShader.replace('#include <uv_pars_vertex>', '#include <uv_pars_vertex>\nvarying vec2 vUv;')
        .replace('#include <uv_vertex>', '#include <uv_vertex>\nvUv = uv;');
      sh.fragmentShader = sh.fragmentShader.replace('#include <uv_pars_fragment>', '#include <uv_pars_fragment>\nvarying vec2 vUv;');
    };
    mat.customProgramCacheKey = () => 'grappler-rope-1';
    this.mesh = new THREE.Mesh(geo, mat);
    this.mesh.frustumCulled = false; this.mesh.visible = false; this.mesh.name = 'grappler_seil';
    this.mesh.renderOrder = 2;
    scene.add(this.mesh);
    this._t = new THREE.Vector3(); this._n = new THREE.Vector3(); this._b = new THREE.Vector3(); this._a = new THREE.Vector3(); this._v = new THREE.Vector3();
    this.phase = 0; this.para = false; this.wob = 0;
  }
  // a = Seilhand, b = Haken, len = ausgegebene Seillänge, groundY = Boden unter dem Spieler (Seil liegt nicht darunter)
  update(dt, a, b, len, groundY) {
    const N = this.N, p = this.p, q = this.q;
    const dist = a.distanceTo(b);
    len = Math.max(len, 0.02);
    if (!this.init) {
      for (let i = 0; i < N; i++) { const f = i / (N - 1); p[i * 3] = q[i * 3] = a.x + (b.x - a.x) * f; p[i * 3 + 1] = q[i * 3 + 1] = a.y + (b.y - a.y) * f; p[i * 3 + 2] = q[i * 3 + 2] = a.z + (b.z - a.z) * f; }
      this.init = true;
    }
    const taut = dist >= len * 0.997;
    if (this.para) {
      // fliegender / zurückschnellender Haken: Kette käme bei 45–70 m/s nicht hinterher -> Durchhang als Parabel
      // (Überlänge -> Stichmaß) + abklingendes Schlackern quer zur Sehne
      const L = Math.max(dist, 1e-3), sag = Math.sqrt(Math.max(0, 3 * L * (len - L) / 8));
      const t = this._t.subVectors(b, a).divideScalar(L), dn = this._n.set(0, -1, 0).addScaledVector(t, t.y);
      if (dn.lengthSq() > 1e-6) dn.normalize();
      const sd = this._b.crossVectors(t, dn);
      this.phase += dt * 22; this.wob *= Math.exp(-2.5 * dt);
      for (let i = 0; i < N; i++) {
        const f = i / (N - 1), k = i * 3, s = 4 * sag * f * (1 - f), w = this.wob * Math.sin(Math.PI * f) * Math.sin(f * 9.4 - this.phase);
        q[k] = p[k]; q[k + 1] = p[k + 1]; q[k + 2] = p[k + 2];
        p[k] = a.x + (b.x - a.x) * f + dn.x * s + sd.x * w; p[k + 1] = a.y + (b.y - a.y) * f + dn.y * s + sd.y * w; p[k + 2] = a.z + (b.z - a.z) * f + dn.z * s + sd.z * w;
      }
    } else if (taut) {
      // straff: gerade Linie; alte Lage als Vorgänger -> Geschwindigkeit bleibt fürs spätere Schlackern erhalten
      for (let i = 0; i < N; i++) {
        const f = i / (N - 1);
        q[i * 3] = p[i * 3]; q[i * 3 + 1] = p[i * 3 + 1]; q[i * 3 + 2] = p[i * 3 + 2];
        p[i * 3] = a.x + (b.x - a.x) * f; p[i * 3 + 1] = a.y + (b.y - a.y) * f; p[i * 3 + 2] = a.z + (b.z - a.z) * f;
      }
    } else {
      const h = Math.min(dt, 1 / 30), gdt = -9.81 * h * h, keep = Math.pow(0.12, h);   // Luftdämpfung des Seils
      for (let i = 1; i < N - 1; i++) {
        const k = i * 3;
        for (let c = 0; c < 3; c++) { const cur = p[k + c], vel = (cur - q[k + c]) * keep; q[k + c] = cur; p[k + c] = cur + vel + (c === 1 ? gdt : 0); }
      }
      const seg = len / (N - 1);
      p[0] = a.x; p[1] = a.y; p[2] = a.z; const e = (N - 1) * 3; p[e] = b.x; p[e + 1] = b.y; p[e + 2] = b.z;
      for (let it = 0; it < 18; it++) {
        for (let i = 0; i < N - 1; i++) {
          const i0 = i * 3, i1 = i0 + 3;
          const dx = p[i1] - p[i0], dy = p[i1 + 1] - p[i0 + 1], dz = p[i1 + 2] - p[i0 + 2];
          const d = Math.hypot(dx, dy, dz) || 1e-6, diff = (d - seg) / d;
          const w0 = i === 0 ? 0 : (i + 1 === N - 1 ? 1 : 0.5), w1 = i + 1 === N - 1 ? 0 : (i === 0 ? 1 : 0.5);
          p[i0] += dx * diff * w0; p[i0 + 1] += dy * diff * w0; p[i0 + 2] += dz * diff * w0;
          p[i1] -= dx * diff * w1; p[i1 + 1] -= dy * diff * w1; p[i1 + 2] -= dz * diff * w1;
        }
        if (groundY !== null) for (let i = 1; i < N - 1; i++) if (p[i * 3 + 1] < groundY + 0.006) p[i * 3 + 1] = groundY + 0.006;
      }
    }
    this.build(len);
  }
  build(len) {
    const N = this.N, R = this.R, p = this.p, P_ = this.pos.array, Nn = this.nor.array, U = this.uv.array;
    const t = this._t, n = this._n, b = this._b, a = this._a;
    let along = 0;
    for (let i = 0; i < N; i++) {
      const i0 = Math.max(0, i - 1) * 3, i1 = Math.min(N - 1, i + 1) * 3;
      t.set(p[i1] - p[i0], p[i1 + 1] - p[i0 + 1], p[i1 + 2] - p[i0 + 2]);
      if (t.lengthSq() < 1e-12) t.set(0, 1, 0); t.normalize();
      if (i === 0) { n.set(0, 1, 0); if (Math.abs(t.y) > 0.9) n.set(1, 0, 0); }
      n.addScaledVector(t, -n.dot(t)).normalize();             // Paralleltransport
      b.crossVectors(t, n);
      if (i > 0) along += Math.hypot(p[i * 3] - p[i * 3 - 3], p[i * 3 + 1] - p[i * 3 - 2], p[i * 3 + 2] - p[i * 3 - 1]);
      for (let j = 0; j < R; j++) {
        const ang = (j / R) * Math.PI * 2, c = Math.cos(ang), s = Math.sin(ang);
        a.set(n.x * c + b.x * s, n.y * c + b.y * s, n.z * c + b.z * s);
        const k = (i * R + j) * 3;
        P_[k] = p[i * 3] + a.x * GR.ropeR; P_[k + 1] = p[i * 3 + 1] + a.y * GR.ropeR; P_[k + 2] = p[i * 3 + 2] + a.z * GR.ropeR;
        Nn[k] = a.x; Nn[k + 1] = a.y; Nn[k + 2] = a.z;
        U[(i * R + j) * 2] = along; U[(i * R + j) * 2 + 1] = j / R;
      }
    }
    this.pos.needsUpdate = true; this.nor.needsUpdate = true; this.uv.needsUpdate = true;
    void len;
  }
}

// Haken: kleiner Metallkörper mit drei Krallen, lokale +Y = Flugrichtung (Spitze vorn)
function makeHook() {
  const g = new THREE.Group(); g.name = 'grappler_haken';
  const metal = new THREE.MeshStandardMaterial({ color: 0x9aa0a8, metalness: 0.55, roughness: 0.32 });
  const dark = new THREE.MeshStandardMaterial({ color: 0x2a2d31, metalness: 0.3, roughness: 0.5 });
  const body = new THREE.Mesh(new THREE.CylinderGeometry(0.016, 0.02, 0.1, 12), dark); body.position.y = -0.03; g.add(body);
  const tip = new THREE.Mesh(new THREE.ConeGeometry(0.017, 0.05, 12), metal); tip.position.y = 0.045; g.add(tip);
  for (let k = 0; k < 3; k++) {
    const arm = new THREE.Mesh(new THREE.BoxGeometry(0.007, 0.055, 0.007), metal);
    const a = (k / 3) * Math.PI * 2;
    const piv = new THREE.Group(); piv.rotation.y = a; piv.position.y = 0.0;
    arm.position.set(0.024, -0.005, 0); arm.rotation.z = -0.55; piv.add(arm); g.add(piv);
  }
  g.traverse((o) => { if (o.isMesh) o.frustumCulled = false; });
  g.visible = false;
  return g;
}

// ---------------------------------------------------------------- Grappler
export class Grappler {
  constructor({ world, scene, camera, hud, sfx }) {
    this.world = world; this.scene = scene; this.camera = camera; this.hud = hud; this.sfx = sfx;
    this.rope = new RopeVisual(scene);
    this.hookObj = makeHook(); scene.add(this.hookObj);
    const ring = new THREE.Mesh(new THREE.RingGeometry(0.72, 1, 28), new THREE.MeshBasicMaterial({ color: 0xdff2ff, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide }));
    ring.visible = false; ring.frustumCulled = false; ring.name = 'grappler_treffer'; scene.add(ring); this.ring = ring; this.ringT = 9;
    this.g = null;                      // = player.grapple
    this.player = null;
    // Seil-/Körperzustand
    this.attached = false; this.owned = false;            // owned: Grappler bewegt den Körper (in der Luft am Seil / Kante)
    this.anchor = new THREE.Vector3(); this.anchorN = new THREE.Vector3();
    this.Lc = 0;                        // Seillänge Anker -> Schwerpunkt (= Seil + Hand-Schwerpunkt-Abstand)
    this.C = new THREE.Vector3(); this.v = new THREE.Vector3(); this.u = new THREE.Vector3(0, 1, 0);
    this.reelV = 0; this.T = 0; this.motorK = 1; this.taut = 0; this.wall = false; this.blockN = 0; this.blockT = 0;
    this.ledge = null;                  // { point, normal, roofY, k, p0 }
    // Haken / Zielen
    this.hook = new THREE.Vector3(); this.hookDir = new THREE.Vector3(); this.hookMode = 'none';   // none | out | stuck | back
    this.hookTarget = null; this.hookTargetN = new THREE.Vector3(); this.hookEdge = null; this.payout = 0; this.flown = 0;
    this.aim = { on: false, valid: false, dir: new THREE.Vector3(0, 0, -1), point: new THREE.Vector3(), normal: new THREE.Vector3(), edge: null, dist: 0, has: false, why: '' };
    this.state = null; this.stateT = 0; this.relT = 0;
    this._h = mkHit(); this._h2 = mkHit(); this._h3 = mkHit();
    this._v1 = new THREE.Vector3(); this._v2 = new THREE.Vector3(); this._v3 = new THREE.Vector3(); this._v4 = new THREE.Vector3();
    this._gp = new THREE.Vector3(); this._gd = {}; this._q = new THREE.Quaternion();
    this.groundY = null;
    this.events = [];
  }

  reset() {
    if (this.drohne) { if (this.drohnen) this.drohnen.haken(this.drohne, false); this.drohne = null; }
    this.hookDrohne = null; this.zugT = 0;
    this.attached = false; this.owned = false; this.hookMode = 'none'; this.ledge = null; this.reelV = 0; this.taut = 0; this.frei = false; this.autoZug = false; this.abseil = null; this.vomDach = false;
    this.state = null; this.g = null; if (this.player) this.player.grapple = null;
    this.rope.mesh.visible = false; this.rope.init = false; this.hookObj.visible = false;
  }

  // ---------- Hilfen ----------
  shoulder(pl, out) {   // rechte Schulter (Seilhand-Ansatz) im Stand
    const sy = Math.sin(pl.yaw), cy = Math.cos(pl.yaw);
    return out.set(pl.pos.x - cy * 0.19, pl.pos.y + 1.42, pl.pos.z + sy * 0.19);
  }
  gripPoint(pl, out) {
    if (this.owned || this.state === 'ledge') return out.copy(pl.pos).addScaledVector(this.u, GR.gripH);
    const s = this.shoulder(pl, out);
    if (this.attached) { const d = this._v4.subVectors(this.anchor, s); const l = d.length(); return l > 1e-3 ? s.addScaledVector(d, 0.6 / l) : s; }
    if (this.aim.on || this.hookMode === 'out') return s.addScaledVector(this.aim.dir, 0.6);
    const sy = Math.sin(pl.yaw), cy = Math.cos(pl.yaw);
    return s.set(s.x + sy * 0.3, s.y - 0.35, s.z + cy * 0.3);
  }
  setState(s) { if (s !== this.state) { this.state = s; this.stateT = 0; } }

  // Dachkante zum Treffpunkt p (Normale n zeigt zum Schützen); { point, normal (waagrecht, nach außen), roofY } oder null
  findEdge(p, n, from, maxUp = 2.5) {
    const w = this.world, h = this._h2, o = this._v1, nh = this._v2;
    if (Math.abs(n.y) < 0.55) {                      // Fassade: Kante oberhalb suchen
      nh.set(n.x, 0, n.z).normalize();
      for (let dh = 0.25; dh <= maxUp + 0.01; dh += 0.25) {
        o.copy(p).addScaledVector(nh, 0.45); o.y += dh;
        if (rayHit(w, o, this._v3.copy(nh).negate(), 0.95, h)) continue;
        // über der Wandkrone: Dachfläche dahinter
        o.copy(p).addScaledVector(nh, -0.3); o.y += dh + 0.9;
        const r = rayHit(w, o, DOWN, dh + 1.4, h);
        if (!r || r.normal.y < 0.6 || r.point.y < p.y - 0.1) return null;
        const roofY = r.point.y;
        // Dach muss nach innen weitergehen (sonst nur ein Gesims)
        o.copy(p).addScaledVector(nh, -0.9); o.y = roofY + 0.8;
        const r2 = rayHit(w, o, DOWN, 1.4, h);
        if (!r2 || Math.abs(r2.point.y - roofY) > 0.6) return null;
        return { point: new THREE.Vector3(p.x - nh.x * 0.03, roofY, p.z - nh.z * 0.03), normal: nh.clone(), roofY, lip: Math.max(roofY, p.y + dh) };   // lip: Oberkante Attika
      }
      return null;
    }
    if (n.y > 0.65 && from) {                         // Dachfläche: Kante zum Schützen hin
      const t = this._v3.set(from.x - p.x, 0, from.z - p.z); if (t.lengthSq() < 1e-6) return null; t.normalize();
      for (let s = 0.2; s <= 3.01; s += 0.2) {
        o.set(p.x + t.x * s, p.y + 0.6, p.z + t.z * s);
        const r = rayHit(w, o, DOWN, 1.8, h);
        if (r && Math.abs(r.point.y - p.y) < 0.8) continue;
        // Kante zwischen s−0,2 und s: Fassade von außen suchen
        o.set(p.x + t.x * (s + 0.35), p.y - 0.4, p.z + t.z * (s + 0.35));
        const tw = t.clone().negate();
        const f = rayHit(w, o, tw, 1.2, h);
        const pt = f ? new THREE.Vector3(f.point.x, p.y, f.point.z) : new THREE.Vector3(p.x + t.x * (s - 0.1), p.y, p.z + t.z * (s - 0.1));
        const nn = f ? new THREE.Vector3(f.normal.x, 0, f.normal.z) : t.clone();
        if (nn.lengthSq() < 1e-4) nn.copy(t); nn.normalize();
        pt.addScaledVector(nn, -0.03);
        return { point: pt, normal: nn, roofY: p.y };
      }
    }
    return null;
  }
  // Dachrand vor den Füßen (Blickrichtung): Boden hört innerhalb von 1,5 m auf und dahinter geht es mindestens 3 m hinunter.
  // -> { point (auf der Kante), normal (waagrecht nach außen), roofY } oder null
  findDrop(pl) {
    const w = this.world, sy = Math.sin(pl.yaw), cy = Math.cos(pl.yaw), gd = this._gd, y0 = pl.pos.y;
    let sE = -1, yK = y0;                                             // yK: Höhe der Dachfläche direkt an der Kante (Dach darf geneigt sein)
    for (let sd = 0.25; sd <= 1.51; sd += 0.125) {
      const g = w.groundAt(pl.pos.x + sy * sd, pl.pos.z + cy * sd, yK + 0.5, 1.4, gd);
      if (g && Math.abs(g.y - yK) < 0.2) { yK = g.y; continue; }      // Fläche geht (auch geneigt) weiter
      if (g) return null;                                             // Stufe/Absatz, kein freier Rand
      sE = sd; break;
    }
    if (sE < 0) return null;
    const tief = w.groundAt(pl.pos.x + sy * (sE + 0.5), pl.pos.z + cy * (sE + 0.5), yK + 0.3, 80, gd);
    if (tief && yK - tief.y < 3) return null;                         // zu niedrig zum Abseilen (da springt man)
    // Fassade von außen antasten -> genaue Kante und Wandnormale
    const o = this._v1.set(pl.pos.x + sy * (sE + 0.6), yK - 0.45, pl.pos.z + cy * (sE + 0.6)), d = this._v2.set(-sy, 0, -cy);
    const f = rayHit(w, o, d, 1.4, this._h);
    const point = new THREE.Vector3(pl.pos.x + sy * (sE - 0.06), yK, pl.pos.z + cy * (sE - 0.06)), normal = new THREE.Vector3(sy, 0, cy);
    if (f && Math.abs(f.normal.y) < 0.5) { point.set(f.point.x, yK, f.point.z); normal.set(f.normal.x, 0, f.normal.z).normalize(); }
    // Platz zum Hängen: 0,4 m vor der Wand 3 m nach unten frei
    o.set(point.x + normal.x * 0.42, yK - 0.1, point.z + normal.z * 0.42);
    if (rayHit(w, o, DOWN, 3.0, this._h)) return null;
    return { point, normal, roofY: yK };
  }
  // Abseilen beginnen: Haken an die Kante, umdrehen, rückwärts über die Kante steigen (Kanten-Clip rückwärts), dann hängt die
  // Figur 0,55 m unter der Kante am Seil mit den Füßen an der Wand. C lässt nach, Umschalt zieht wieder hoch (bis aufs Dach).
  startAbseil(pl) {
    const e = this.findDrop(pl); if (!e) return false;
    const n = e.normal, L = this.ledge = { point: e.point.clone(), normal: n.clone(), roofY: e.roofY, lip: undefined, k: 0, p0: new THREE.Vector3() };
    L.standY = pl.pos.y; L.top = Math.max(e.roofY, pl.pos.y); L.tA = 0.4; L.tB = 1.05; L.tC = 0; L.dur = L.tA + L.tB; L.t = 0;
    L.hang = new THREE.Vector3(e.point.x + n.x * 0.36, e.point.y - GR.gripH + 0.05, e.point.z + n.z * 0.36);
    L.v1 = new THREE.Vector3(0, 3.2, 0); L.p0.copy(L.hang);
    this.abseil = { t: 0, stand: pl.pos.clone() };
    this.frei = true; this.attached = true; this.owned = true; this.vomDach = true;
    this.anchor.copy(e.point).addScaledVector(n, -0.04); this.anchorN.copy(n).add(UP).normalize(); this.hook.copy(this.anchor); this.hookMode = 'stuck';
    this.u.set(0, 1, 0); this.C.copy(pl.pos).addScaledVector(UP, GR.comH); this.Lc = this.anchor.distanceTo(this.C); this.v.set(0, 0, 0);
    this.reelV = 0; this.autoZug = false; this.blockN = 0; this.kette = 0; this.edgeTried = true; this.rope.init = false;
    this.ring.position.copy(this.anchor); this.ringT = 0; this.ring.lookAt(this._v1.copy(this.anchor).add(UP)); this.ring.visible = true;
    pl.grounded = false; pl.airTime = 0; pl.speed = 0; pl.slide.set(0, 0, 0);
    this.setState('ledge');
    return true;
  }
  stepAbseil(pl, dt) {
    const L = this.ledge, a = this.abseil, n = L.normal, prev = this._v3.copy(pl.pos);
    a.t += dt;
    if (a.t < L.tB) {
      // Phase 1: der Kanten-Weg ohne Seil rückwärts (Stehplatz -> über die Kante -> Hände an der Kante)
      const s0 = 1 - a.t / L.tB, k1 = 0.6, yTop = L.top + 0.16;
      let y;
      if (s0 < k1) { const q = s0 / k1, q2 = q * q, q3 = q2 * q, T = k1 * L.tB; y = (2 * q3 - 3 * q2 + 1) * L.hang.y + (q3 - 2 * q2 + q) * T * L.v1.y + (-2 * q3 + 3 * q2) * yTop; }
      else y = yTop + (L.standY - yTop) * smooth((s0 - k1) / (1 - k1));
      const e = smooth((s0 - 0.52) / 0.48);
      pl.pos.set(L.hang.x + (a.stand.x - L.hang.x) * e, y, L.hang.z + (a.stand.z - L.hang.z) * e);
      L.pubPhase = 'B'; L.pubS = s0; L.k = a.t / L.dur;
    } else {
      // Phase 2: Hände lösen sich von der Kante, 0,55 m ins Seil hinunter
      const u2 = Math.min(1, (a.t - L.tB) / L.tA);
      pl.pos.set(L.hang.x, L.hang.y - 0.55 * smooth(u2), L.hang.z);
      L.pubPhase = 'A'; L.pubS = 1 - 0.5 * u2; L.k = a.t / L.dur;
    }
    this.u.set(0, 1, 0);
    this.C.copy(pl.pos).addScaledVector(UP, GR.comH); this.Lc = this.anchor.distanceTo(this.C);
    pl.vel.subVectors(pl.pos, prev).divideScalar(Math.max(dt, 1e-4)); this.v.copy(pl.vel);
    pl.yaw = wrap(pl.yaw + wrap(Math.atan2(-n.x, -n.z) - pl.yaw) * (1 - Math.exp(-7 * dt))); pl.visualY = pl.pos.y;
    pl.grounded = false; pl.mode = 'grapple'; pl.vy = pl.vel.y; pl.slide.set(0, 0, 0); pl.speed = 0;
    if (a.t >= L.dur) {
      // Übergabe an die Seil-Physik: hängt straff am Haken, Füße stützen sich an der Wand ab
      this.abseil = null; this.frei = false; L.pubPhase = L.pubS = undefined; this.edgeTried = false;
      this.v.set(0, 0, 0); this.Lc = Math.max(GR.minLen + GR.gripH - GR.comH, this.anchor.distanceTo(this.C));
      this.setState('swing');
    }
  }
  // Hochziehen ohne Seil: Wand direkt vor der Figur, Oberkante in Griffhöhe (Boden: 0,85–2,65 m über den Füßen, Luft: 0,5–2,3 m)
  // und dahinter Platz zum Stehen -> nutzt den Kanten-Ablauf des Grapplers (startLedge/stepLedge) ohne Haken und Seil.
  tryMantle(pl, luft) {
    if (this.attached || this.state === 'ledge' || this.hookMode === 'out') return false;
    const sy = Math.sin(pl.yaw), cy = Math.cos(pl.yaw), d = this._v4.set(sy, 0, cy), o = this._v3;
    let hit = null;
    for (const hh of luft ? [1.9, 1.3, 0.6] : [1.2, 0.5, 1.9]) {
      o.set(pl.pos.x, pl.pos.y + hh, pl.pos.z);
      const h = rayHit(this.world, o, d, luft ? 0.85 : 0.95, this._h);
      if (h && Math.abs(h.normal.y) < 0.4) { hit = h; break; }
    }
    if (!hit || -(hit.normal.x * sy + hit.normal.z * cy) < 0.55) return false;       // keine Wand oder zu schräg davor
    const p = hit.point.clone(), n = hit.normal.clone();
    const e = this.findEdge(p, n, null, Math.max(0.3, pl.pos.y + (luft ? 2.3 : 2.65) - p.y));
    if (!e) return false;
    const h = Math.max(e.roofY, e.lip || -1e9) - pl.pos.y;
    if (luft ? (h < 0.5 || h > 2.3) : (h < 0.85 || h > 2.65)) return false;
    this.ledge = { point: e.point.clone(), normal: e.normal.clone(), roofY: e.roofY, lip: e.lip, k: 0, p0: new THREE.Vector3() };
    this.frei = true; this.attached = true; this.owned = true; this.hookMode = 'none';
    this.anchor.copy(e.point); this.anchorN.copy(e.normal); this.hook.copy(e.point);
    this.u.set(0, 1, 0); this.C.copy(pl.pos).addScaledVector(UP, GR.comH); this.Lc = this.anchor.distanceTo(this.C);
    if (luft) this.v.copy(pl.vel); else this.v.set(sy * 1.2, 3.6, cy * 1.2);         // vom Boden: Absprung nach oben zur Kante
    this.reelV = 0; this.autoZug = false; this.blockN = 0;
    this.startLedge(pl);
    if (this.state !== 'ledge') { this.attached = false; this.owned = false; this.ledge = null; this.frei = false; return false; }   // oben kein Platz
    pl.grounded = false; pl.airTime = 0;
    return true;
  }
  // freie Sichtlinie für das Seil von a nach b (letzte 0,35 m am Ziel ausgenommen)
  ropeClear(a, b, nb) {
    const d = (this._rc || (this._rc = new THREE.Vector3())).subVectors(b, a); if (nb) d.addScaledVector(nb, 0.12);
    const l = d.length(); if (l < 0.5) return true; d.divideScalar(l);
    return !rayHit(this.world, a, d, l - 0.35, this._h3);
  }

  // ---------- Zielen: Strahl aus der Bildmitte ----------
  // In der Luft (Ketten-Schwung): trifft die Bildmitte nichts Gültiges, wird im Umkreis bis 8° ein gültiger Punkt gesucht
  // (zuerst oberhalb des Fadenkreuzes) -> das Ziel rastet ein, auch wenn man knapp am Dachrand vorbei in den Himmel zielt.
  updateAim(pl) {
    const A = this.aim, f0 = this.camera.getWorldDirection(this._af || (this._af = new THREE.Vector3())).clone();
    A.assist = false;
    if (this._aimEval(pl, f0) || pl.grounded) return;
    const right = new THREE.Vector3().crossVectors(f0, UP);
    if (right.lengthSq() > 1e-4) {
      right.normalize(); const up2 = new THREE.Vector3().crossVectors(right, f0).normalize();
      for (const deg of [2.5, 5, 8]) for (let k = 0; k < 8; k++) {
        const a = Math.PI / 2 + (k % 2 ? -1 : 1) * Math.ceil(k / 2) * Math.PI / 4, r = Math.tan(THREE.MathUtils.degToRad(deg));
        const d = f0.clone().addScaledVector(right, Math.cos(a) * r).addScaledVector(up2, Math.sin(a) * r).normalize();
        if (this._aimEval(pl, d)) { A.assist = true; A.dir.copy(f0); return; }
      }
    }
    this._aimEval(pl, f0);
  }
  // Strahl aus der Kamera in Richtung f auswerten -> this.aim; true = gültiges Ziel
  _aimEval(pl, f) {
    const A = this.aim, cam = this.camera, w = this.world;
    A.dir.copy(f);
    const G = this.shoulder(pl, this._gp).clone();
    const far = GR.range + cam.position.distanceTo(G) + 2;
    A.has = false; A.valid = false; A.edge = null; A.why = ''; A.drohne = null;
    let best = null;
    const hit = rayHit(w, cam.position, f, far, this._h);
    if (hit) best = { point: hit.point.clone(), normal: hit.normal.clone(), dist: hit.dist, name: hit.name };
    // Drohne im Fadenkreuz (vor jeder Wand dahinter): der Haken greift sie
    A.drohne = null;
    const dh = this.drohnen && this.drohnen.strahl ? this.drohnen.strahl(cam.position, f, far) : null;
    if (dh && (!best || dh.dist < best.dist)) {
      A.has = true; A.drohne = dh.d; A.point.copy(dh.point); A.normal.copy(f).negate();
      A.dist = G.distanceTo(A.point);
      if (A.dist > GR.range) { A.why = 'ZU WEIT'; return false; }
      if (!this.ropeClear(G, A.point, A.normal)) { A.why = 'VERDECKT'; return false; }
      A.valid = true;
      return true;
    }
    // Einrasten auf Dachkanten: Fassade direkt -> Kante darüber; Dachfläche -> Kante zum Spieler; knapp über die Kante
    // gezielt -> Strahlen leicht unter dem Fadenkreuz
    let edge = best ? this.findEdge(best.point, best.normal, G) : null;
    if (!edge) {
      const right = this._v4.crossVectors(f, UP).normalize();
      for (const deg of [0.5, 1.0, 1.7, 2.6]) {
        const d2 = f.clone().applyAxisAngle(right, -THREE.MathUtils.degToRad(deg));
        const h2 = rayHit(w, cam.position, d2, best ? best.dist * 0.92 : far, this._h);
        if (!h2) continue;
        const e2 = this.findEdge(h2.point, h2.normal, G);
        if (e2 && h2.point.y > pl.pos.y + 1.5) { edge = e2; best = { point: h2.point.clone(), normal: h2.normal.clone(), dist: h2.dist, name: h2.name }; break; }
      }
    }
    if (!best) { A.why = 'KEIN ZIEL'; return false; }
    A.has = true;
    A.point.copy(best.point); A.normal.copy(best.normal);
    if (edge && edge.point.distanceTo(best.point) <= 2.6 && this.ropeClear(G, edge.point, this._v2.copy(edge.normal).add(UP).normalize())) {
      A.edge = edge; A.point.copy(edge.point); A.normal.copy(edge.normal);
    }
    A.dist = G.distanceTo(A.point);
    if (A.dist > GR.range) { A.why = 'ZU WEIT'; return false; }
    if (!A.edge && A.normal.y > 0.75 && A.point.y < pl.pos.y + 1.2) { A.why = 'BODEN'; return false; }
    if (/baum|tree|veg|green|nocol/i.test(best.name || '')) { A.why = 'KEIN HALT'; return false; }
    if (!A.edge && !this.ropeClear(G, A.point, A.normal)) { A.why = 'VERDECKT'; return false; }
    A.valid = true;
    return true;
  }

  // ---------- Schuss ----------
  fire(pl) {
    const A = this.aim;
    if (this.attached) this.detach(pl, false);
    const G = this.gripPoint(pl, this._v1);
    this.hook.copy(G);
    if (A.has && A.valid) { this.hookTarget = A.point.clone(); this.hookTargetN.copy(A.normal); this.hookEdge = A.edge; this.hookDir.subVectors(A.point, G).normalize(); }
    else { this.hookTarget = null; this.hookEdge = null; this.hookDir.copy(A.dir); }
    this.hookDrohne = A.has && A.valid ? A.drohne : null;
    this.hookMode = 'out'; this.flown = 0; this.payout = 0.3; this.rope.wob = 0.06;
    this.rope.init = false;
    this.setState('fire');
    this.events.push({ type: 'fire' });
  }
  attach(pl, point, normal, edge) {
    this.attached = true; this.hookMode = 'stuck';
    if (this.drohne) { if (this.drohnen) this.drohnen.haken(this.drohne, false); this.drohne = null; }
    this.anchor.copy(point); this.anchorN.copy(normal);
    this.hook.copy(point);
    this.ledge = edge ? { point: edge.point.clone(), normal: edge.normal.clone(), roofY: edge.roofY, lip: edge.lip, k: 0, p0: new THREE.Vector3() } : null;
    // Seil arretiert sofort auf dem aktuellen Abstand (am Boden leicht locker)
    if (pl.grounded) this.u.set(0, 1, 0);
    this.C.copy(pl.pos).addScaledVector(this.u, GR.comH);
    this.Lc =Math.max(this.anchor.distanceTo(this.C), GR.minLen + GR.gripH - GR.comH);
    if (!pl.grounded) { this.owned = true; this.v.copy(pl.vel); }
    this.reelV = 0;
    // Kette: jeder weitere Haken, ohne dazwischen am Boden zu stehen. Ab dem zweiten gibt es etwas Schwung dazu (max. +2 m/s
    // in Flugrichtung, leicht nach oben), sonst verliert jedes Umhängen Höhe und die Kette reißt nach zwei Schwüngen ab.
    this.kette = (this.kette || 0) + 1;
    if (this.kette >= 2 && !pl.grounded) {
      const sp = this.v.length(); if (sp > 1) this.v.multiplyScalar(1 + Math.min(0.2, 2.0 / sp));
      this.v.y += 1.2;
      this.events.push({ type: 'kette', n: this.kette });
    }
    // Auto-Zug: in der Luft eingehakt und das Seil ist so lang, dass der Schwung in den Boden ginge -> die Winde holt von selbst
    // ein, bis der tiefste Punkt des Pendels über dem Boden liegt (Füße ~0,8 m frei). Umschalt/C übersteuern wie gewohnt.
    this.autoZug = false;
    if (!pl.grounded) {
      const g1 = this.world.groundAt(pl.pos.x, pl.pos.z, pl.pos.y + 0.5, 80, this._gd), y1 = g1 ? g1.y : -1e9;
      const g2 = this.world.groundAt(point.x + normal.x * 0.8, point.z + normal.z * 0.8, point.y - 0.3, 80, this._gd), y2 = g2 ? g2.y : -1e9;
      const gy = Math.max(y1, y2);
      if (gy > -1e8) { this.autoL = Math.max(GR.minLen + GR.gripH - GR.comH + 1.2, point.y - gy - 1.8); this.autoZug = this.Lc > this.autoL + 0.5; }
      // Winde läuft sofort mit dem Tempo an, mit dem man schon auf den Anker zufliegt (kein Anlauf von 0)
      if (this.autoZug) { const dn = this._v1.subVectors(point, this.C); const l = dn.length() || 1; this.reelV = clamp(this.v.dot(dn) / l, 0.6, GR.reelMax); }
    }
    this.motorK = 1; this.blockN = 0; this.edgeTried = false;
    this.ring.position.copy(point).addScaledVector(normal, 0.01);
    this.ring.lookAt(this._v1.copy(point).add(normal)); this.ringT = 0; this.ring.visible = true;
    this.setState('swing');
    this.events.push({ type: 'hook', dist: this.anchor.distanceTo(pl.pos) });
  }
  // Seil lösen: Haken löst sich und wird zurückgeholt; Körper fliegt mit seiner Geschwindigkeit weiter
  detach(pl, toRelease = true) {
    this.rope.wob = Math.min(0.6, 0.15 + this.taut * 0.35);     // Seil schnalzt beim Lösen
    const wasOwned = this.owned;
    if (this.drohne) { if (this.drohnen) this.drohnen.haken(this.drohne, false); this.drohne = null; }
    this.zugT = 0;
    if (this.attached) this.payout = Math.max(0.3, this.Lc - (GR.gripH - GR.comH));
    this.attached = false; this.owned = false; this.ledge = null; this.reelV = 0; this.autoZug = false; this.vomDach = false; this.abseil = null;
    if (this.hookMode === 'stuck' || this.hookMode === 'out') this.hookMode = 'back';
    if (wasOwned && !pl.grounded) {
      pl.slide.set(this.v.x, 0, this.v.z); pl.vy = this.v.y; pl.speed = 0; pl.grounded = false; pl.airTime = 0;
      pl.vel.copy(this.v);
    }
    if (toRelease) { this.setState(pl.grounded ? null : 'release'); this.relT = 0; }
  }

  // ---------- pro Bild vor player.update: Eingaben, Zielen, Hakenflug ----------
  pre(dt, inp, pl) {
    this.player = pl; this.stateT += dt;
    const A = this.aim;
    // Haken sitzt an einer Drohne: der Anker wandert mit ihr; hängt man dran, drückt das Gewicht sie tiefer
    if (this.drohne) {
      const d = this.drohne;
      if (!this.attached || d.state === 'absturz' || d.state === 'aus') { this.drohne = null; if (this.attached) { this.detach(pl); this.events.push({ type: 'lose' }); } }
      else {
        this.anchor.copy(d.g.position); this.anchor.y -= 0.22; this.hook.copy(this.anchor); this.anchorN.set(0, -1, 0);
        if (this.owned && this.taut > 0.5 && this.drohnen) this.drohnen.last(d, 0.6);
      }
    }
    A.on = !!inp.aim && this.state !== 'ledge';
    if (A.on) this.updateAim(pl);
    if (pl.grounded && !this.attached && this.hookMode === 'none') this.kette = 0;
    // am Seil in der Luft nur auf ein gültiges Ziel umhängen: ein Fehlschuss würde das haltende Seil lösen -> Absturz
    if (A.on && inp.fire) { if (this.attached && this.owned && !(A.has && A.valid)) this.events.push({ type: 'keinziel' }); else this.fire(pl); }
    else if (!A.on && inp.fire && this.attached) { this.detach(pl); this.events.push({ type: 'lose' }); }   // R ohne Zielen: Seil lösen
    else if (!A.on && inp.fire && !this.attached && this.hookMode === 'none' && pl.grounded && this.state === null) {
      // R ohne Zielen am Dachrand: Haken an die Kante setzen und abseilen
      if (this.startAbseil(pl)) this.events.push({ type: 'abseil' }); else this.events.push({ type: 'keinekante' });
    }
    // Hinweis „R · ABSEILEN“: alle 0,2 s prüfen, ob vor den Füßen eine Kante mit Tiefe liegt
    if ((this._abT = (this._abT || 0) - dt) <= 0) {
      this._abT = 0.2;
      this.abseilHinweis = !this.attached && this.hookMode === 'none' && pl.grounded && this.state === null && !A.on && pl.speed < 2.2 && !!this.findDrop(pl);
    }
    // Sprung in der Luft am Seil = lösen mit Schwung; mit den Füßen an der Wand = kräftiger Absprung von der Fassade
    if (this.attached && this.owned && inp.jump && this.state !== 'ledge') {
      const W = this.g && this.g.wand, dr = this.drohne;
      if (dr && this.Lc < GR.minLen + GR.gripH - GR.comH + 1.4) {
        // direkt unter der Drohne: von ihr abstoßen (hoch und in Blickrichtung), die Drohne stürzt ab
        const sy = Math.sin(pl.yaw), cy = Math.cos(pl.yaw);
        this.v.multiplyScalar(0.4); this.v.x += sy * 3.4; this.v.z += cy * 3.4; this.v.y = Math.max(this.v.y, 0) + 6.4;
        this.drohne = null; this.detach(pl);
        if (this.drohnen) this.drohnen.absturz(dr, -sy * 2.2, -2.5, -cy * 2.2);
        this.events.push({ type: 'drohne_tritt' });
      } else if (W && W.dist < 0.95) {
        const n = this._v1.set(W.n.x, 0, W.n.z).normalize(), vn = this.v.dot(n);
        if (vn < 0) this.v.addScaledVector(n, -vn);                 // Tempo in die Wand zählt nicht
        this.v.multiplyScalar(0.5).addScaledVector(n, 6.2); this.v.y = Math.max(this.v.y, 0) + 5.8;
        this.detach(pl); this.events.push({ type: 'wandsprung' });
      } else { this.detach(pl); this.events.push({ type: 'release', speed: this.v.length() }); }
    }
    // im freien Flug (nach Lösen/Absprung) dreht sich die Figur in Flugrichtung (nach dem Wand-Absprung: weg von der Wand)
    if (this.state === 'release' && !pl.grounded) {
      const hs = Math.hypot(pl.vel.x, pl.vel.z);
      if (hs > 2.5) { const dy = wrap(Math.atan2(pl.vel.x, pl.vel.z) - pl.yaw); pl.yaw = wrap(pl.yaw + clamp(dy, -7 * dt, 7 * dt)); }
    }
    // Kante greifen ohne Seil: in der Luft mit „vorwärts“ gegen eine Wand, deren Oberkante die Hände erreichen
    if (!this.attached && this.state !== 'ledge' && this.hookMode !== 'out' && !pl.grounded && inp.forward && pl.airTime > 0.16 && pl.vy < 3.2 && !pl.flip && !pl.stampf) {
      if ((this._mT = (this._mT || 0) - dt) <= 0) { this._mT = 0.05; if (this.tryMantle(pl, true)) this.events.push({ type: 'mantle' }); }
    }
    // Hakenflug
    if (this.hookMode === 'out') {
      // Haken fliegt in Echtzeit, auch wenn die Welt in der Zeitlupe läuft (sonst hängt man sekundenlang ohne Seil in der Luft)
      const step = GR.hookSpeed * dt / (this.fokus ? Math.max(0.2, this.fokus.k) : 1), G = this.gripPoint(pl, this._gp2 || (this._gp2 = new THREE.Vector3()));
      if (this.hookDrohne) {                              // Ziel bewegt sich: Haken fliegt der Drohne nach
        const hd = this.hookDrohne;
        if (hd.state === 'absturz' || hd.state === 'aus') { this.hookDrohne = null; this.hookTarget = null; }
        else { this.hookTarget.copy(hd.g.position); this.hookTarget.y -= 0.22; this.hookDir.subVectors(this.hookTarget, this.hook).normalize(); this.hookTargetN.set(0, -1, 0); this.hookEdge = null; }
      }
      const rem = this.hookTarget ? this.hook.distanceTo(this.hookTarget) : Infinity;
      const h = rayHit(this.world, this.hook, this.hookDir, Math.min(step + 0.02, rem - 0.6), this._h);
      if (!h && rem <= step) this.attach(pl, this.hookTarget, this.hookTargetN, this.hookEdge);   // Ziel erreicht (Kante eingerastet)
      else if (h) {
        // Treffer nahe am angezeigten (geprüften) Ziel -> genau dort festmachen (Kante bleibt eingerastet)
        const near = this.hookTarget && h.point.distanceTo(this.hookTarget) < 3.0;
        const ok = near || !(h.normal.y > 0.75 && h.point.y < pl.pos.y + 1.2) && !/baum|tree|veg|green|nocol/i.test(h.name || '');
        if (ok) this.attach(pl, near ? this.hookTarget : h.point, near ? this.hookTargetN : h.normal, near ? this.hookEdge : this.findEdge(h.point, h.normal, G));
        else { this.hook.copy(h.point); this.hookMode = 'back'; this.setState(pl.grounded ? null : 'release'); this.events.push({ type: 'miss' }); }
      } else {
        this.hook.addScaledVector(this.hookDir, step); this.flown += step;
        if (this.hook.distanceTo(G) > GR.range) { this.hookMode = 'back'; this.setState(pl.grounded ? null : 'release'); this.events.push({ type: 'miss' }); }
      }
      // an der Drohne festgemacht?
      if (this.hookDrohne && this.attached) {
        const hd = this.hookDrohne;
        if (this.anchor.distanceTo(hd.g.position) < 1.6 && this.drohnen) {
          this.drohne = hd; this.drohnen.haken(hd, true); this.ledge = null;
          const minLc = GR.minLen + GR.gripH - GR.comH;
          if (!pl.grounded) { this.autoL = minLc + 0.2; this.autoZug = true; }      // in der Luft: bis unter die Drohne ziehen
          this.events.push({ type: 'drohne_haken' });
        }
        this.hookDrohne = null;
      } else if (this.hookMode !== 'out') this.hookDrohne = null;
      this.payout = this.hook.distanceTo(G) * 1.035 + 0.25;     // Seil rollt mit leichtem Überschuss ab -> Durchhang
    } else if (this.hookMode === 'back') {
      const G = this.gripPoint(pl, this._v2), d = this._v3.subVectors(G, this.hook), l = d.length(), step = GR.backSpeed * dt;
      if (l <= step + 0.05) { this.hookMode = 'none'; }
      else { this.hook.addScaledVector(d, step / l); this.payout = Math.max(l, Math.min(this.payout - step * 0.8, l * 1.5 + 0.5)); }
    }
    // Körperachse ohne Seilzug: in der Luft langsam aufrichten (Drehimpuls), am Boden sofort
    if (!this.owned && this.state !== 'ledge') { if (pl.grounded) this.u.set(0, 1, 0); else this.u.lerp(UP, 1 - Math.exp(-2.5 * dt)).normalize(); }
    if (this.state === 'release') { this.relT += dt; if (pl.grounded || this.relT > 4) this.setState(null); }
    if (this.state === 'fire' && this.hookMode !== 'out') this.setState(this.attached ? 'swing' : null);
    if (!this.attached && this.state === null && A.on) this.setState('aim');
    if (this.state === 'aim' && !A.on) this.setState(null);
  }

  // ---------- aus player.update: true = Grappler bewegt den Körper in diesem Bild ----------
  step(pl, dt, inp, camYaw) {
    if (!this.attached) return false;
    if (this.state === 'ledge') { this.stepLedge(pl, dt); return true; }
    if (!this.owned && !pl.grounded) {
      // pl.vel ist im Absprung-Bild senkrecht noch 0 (Position ändert sich erst im nächsten) -> echtes Steigtempo aus pl.vy,
      // sonst setzte der Körper sofort wieder auf und der Sprung am Seil ging verloren
      this.owned = true; this.C.copy(pl.pos).addScaledVector(UP, GR.comH); this.v.copy(pl.vel); this.v.y = pl.vy; this.u.set(0, 1, 0);
      if (this.drohne) { this.Lc = Math.max(this.Lc, this.anchor.distanceTo(this.C)); this.autoL = GR.minLen + GR.gripH - GR.comH + 0.2; this.autoZug = true; this.reelV = 2.5; }   // abgesprungen an der Drohne: hochziehen
    }
    if (!this.owned) return false;
    this.simBody(pl, dt, inp, camYaw);
    return true;
  }
  // nach der normalen Bodenbewegung (am Seil, Füße am Boden): Seil hält fest bzw. Winde hebt ab
  afterMove(pl, dt, inp) {
    if (!this.attached || this.owned || this.state === 'ledge') return;
    if (this.drohne) {
      // Füße am Boden, Haken in der Drohne: das Seil läuft frei mit; Umschalt = mit der Winde herunterreißen (~0,85 s Zug)
      const d = this.drohne, C = this._v1.copy(pl.pos).addScaledVector(UP, GR.comH), dist = this.anchor.distanceTo(C);
      this.Lc = Math.max(dist, GR.minLen + GR.gripH - GR.comH);
      if (inp.reel || inp.run) {
        this.zugT = (this.zugT || 0) + dt; this.taut = 1; this.reelV = 0;      // reelV bleibt 0: am Boden weiter die Steh-Pose mit Arm am Seil
        if (this.drohnen) this.drohnen.last(d, 1);
        const k = Math.min(1, dt * 0.9); d.pos.x += (pl.pos.x - d.pos.x) * k; d.pos.z += (pl.pos.z - d.pos.z) * k;      // sie wird herangezogen
        if (this.zugT > 0.85) {
          const dx = pl.pos.x - d.pos.x, dz = pl.pos.z - d.pos.z, l = Math.hypot(dx, dz) || 1;
          this.drohne = null; this.detach(pl, false); this.setState(null);
          if (this.drohnen) this.drohnen.absturz(d, dx / l * 2.5, -3, dz / l * 2.5);
          this.events.push({ type: 'drohne_runter' });
        }
      } else {
        this.zugT = Math.max(0, (this.zugT || 0) - dt * 2); this.taut = 0.4; this.reelV = 0;
        if (dist > GR.range) { this.detach(pl); this.events.push({ type: 'lose' }); }
      }
      return;
    }
    const reel = !!(inp.reel || inp.run);
    if (reel) this.reelV = Math.min(GR.reelMax, this.reelV + GR.reelAcc * dt); else this.reelV = Math.max(0, this.reelV - 30 * dt);
    if (inp.lower) this.Lc += GR.lowerV * dt;
    this.Lc = Math.min(GR.range + 1, Math.max(GR.minLen + GR.gripH - GR.comH, this.Lc - this.reelV * dt));
    const C = this._v1.copy(pl.pos).addScaledVector(UP, GR.comH);
    const d = this._v2.subVectors(this.anchor, C), l = d.length();
    this.taut = smooth((l / this.Lc - 0.985) / 0.015);
    if (l > this.Lc + 1e-3) {
      d.divideScalar(l);
      if (reel || d.y > 0.94) {
        // Winde zieht den Körper vom Boden
        this.owned = true; this.C.copy(C); this.v.copy(pl.vel).addScaledVector(d, Math.min(this.reelV, l - this.Lc) + 0.5); this.u.set(0, 1, 0);
        this.v.y = Math.max(this.v.y, 4.6);   // Absprung: Bogen statt über den Boden schleifen
        pl.grounded = false; pl.airTime = 0;
      } else {
        // Seil hält: Fuß wird zurückgehalten (nur waagrecht), Tempo vom Seil weg wird abgebaut
        const ex = l - this.Lc, hl = Math.hypot(d.x, d.z) || 1;
        pl.pos.x += d.x / hl * ex; pl.pos.z += d.z / hl * ex;
        pl.speed *= Math.exp(-6 * dt);
      }
    }
  }

  simBody(pl, dt, inp, camYaw) {
    const w = this.world, C = this.C, v = this.v, a = this.anchor, grav = P.gravity;
    const n = Math.min(12, Math.max(1, Math.ceil(dt / 0.004))), h = dt / n;
    const ix = (inp.right ? 1 : 0) - (inp.left ? 1 : 0), iz = (inp.forward ? 1 : 0) - (inp.back ? 1 : 0);
    const wish = this._v3.set(-Math.sin(camYaw) * iz + Math.cos(camYaw) * ix, 0, -Math.cos(camYaw) * iz - Math.sin(camYaw) * ix);
    if (wish.lengthSq() > 1) wish.normalize();
    if (this.autoZug && (this.Lc <= this.autoL || inp.lower)) this.autoZug = false;
    // Wand voraus (einmal je Bild): schwingt/zieht man schnell auf eine Fassade zu, fangen Beine und Winde den Schwung ab
    // (Ankunft mit ~3 m/s, dann stützen sich die Füße ab) statt mit vollem Tempo dagegenzuprallen.
    let wandD = -1; const wandN = this._wn || (this._wn = new THREE.Vector3());
    { const hs = Math.hypot(v.x, v.z);
      if (hs > 3.2) {
        const dir = this._v1.set(v.x / hs, 0, v.z / hs), o = this._v2.copy(C); o.y -= 0.25;
        const wh = rayHit(w, o, dir, 3.6, this._h);
        if (wh && Math.abs(wh.normal.y) < 0.5) { wandD = wh.dist - GR.bodyR; wandN.set(wh.normal.x, 0, wh.normal.z).normalize(); }
      } }
    const reel = !!(inp.reel || inp.run) || this.autoZug;
    const nR = this._v4, tmp = this._v1, mv = this._v2, H = this._h;
    let tens = 0, touching = false, impact = 0, taut = false, wall = false;
    const minLc = GR.minLen + GR.gripH - GR.comH;
    for (let i = 0; i < n; i++) {
      // Seilwinde: Anlauf + Motor-Grenze (bei hoher Seilkraft langsamer)
      // Winde bremst vor dem Anschlag (Hand am Anker) weich ab: v <= sqrt(2·a·Restweg)
      const vEnd = Math.sqrt(2 * 14 * Math.max(0, this.Lc - minLc)) + 0.25;
      if (reel) this.reelV = Math.min(GR.reelMax * this.motorK, vEnd, this.reelV + GR.reelAcc * h); else this.reelV = Math.max(0, this.reelV - 30 * h);
      if (inp.lower && !reel) this.Lc += GR.lowerV * h;
      this.Lc = Math.min(GR.range + 1, Math.max(minLc, this.Lc - this.reelV * h));
      // Kräfte
      v.y -= grav * h;
      if (wandD >= 0) {
        const vn = -(v.x * wandN.x + v.z * wandN.z);                    // Tempo auf die Wand zu
        if (vn > 3) { const dec = Math.min(45, (vn * vn - 9) / (2 * Math.max(0.2, wandD))); v.addScaledVector(wandN, Math.min(vn - 3, dec * h)); wandD = Math.max(0, wandD - vn * h); }
      }
      const sp = v.length(); v.multiplyScalar(Math.max(0, 1 - (GR.drag * sp + GR.dragLin) * h));
      if (wish.lengthSq() > 0) {
        mv.copy(wish);
        if (this.taut > 0.5) { nR.subVectors(C, a).normalize(); mv.addScaledVector(nR, -mv.dot(nR)); }
        v.addScaledVector(mv, (this.taut > 0.5 ? GR.pump : GR.airCtl) * h);
      }
      // Bewegung mit Kugel-Sweep (gegen Durchtunneln bei hohem Tempo)
      mv.copy(v).multiplyScalar(h); const ml = mv.length();
      if (ml > 1e-7) {
        mv.divideScalar(ml);
        const hit = rayHit(w, C, mv, ml + GR.bodyR, H);
        if (hit) {
          C.addScaledVector(mv, Math.max(0, hit.dist - GR.bodyR));
          const vn = v.dot(hit.normal);
          if (vn < 0) { v.addScaledVector(hit.normal, -vn * 1.08); v.multiplyScalar(Math.exp(-2.5 * h)); }
          wall = true;
        } else C.addScaledVector(mv, ml);
      }
      // Seil: nur Zug
      nR.subVectors(C, a); const dl = nR.length();
      // laufende Winde nimmt loses Seil sofort mit: fliegt man schneller auf den Anker zu als sie einholt, bliebe das Seil sonst
      // schlaff und trüge nicht (Absacken bis auf den Boden)
      if (reel && dl < this.Lc) this.Lc = Math.max(minLc, dl);
      if (dl > this.Lc || (reel && dl > this.Lc - 0.02 && dl > 1e-3)) {
        nR.divideScalar(dl); C.copy(a).addScaledVector(nR, this.Lc);
        // nur Zug; beim Einholen gibt die Winde die Radialgeschwindigkeit vor (-reelV)
        const vr = v.dot(nR), tgt = -this.reelV; if (vr > tgt) { v.addScaledVector(nR, tgt - vr); tens += vr - tgt; }
        // beim Einholen bremst der Körper das seitliche Pendeln (Arm/Rumpf fangen ab, Reibung an der Wand) -> Zug zum Anker
        if (this.reelV > 0.5) {
          // Auto-Zug (Kette): Fall-/Seitentempo schneller abbauen und die Schwerkraft ganz tragen -> gerader Zug zum Anker statt Absacken
          const vr2 = v.dot(nR), kq = 1 - Math.exp(-(this.autoZug ? 4.5 : 1.3) * h), trag = this.autoZug ? 1.0 : 0.8; mv.copy(v).addScaledVector(nR, -vr2); v.addScaledVector(mv, -kq);
          // Zug-Assistenz (Fortnite-artig): Winde trägt 80 % der Schwerkraft quer zum Seil -> Bogen zum Anker statt Absacken/Schleifen
          const gn = -grav * nR.y; v.y += (grav + gn * nR.y) * trag * h; v.x += gn * nR.x * trag * h; v.z += gn * nR.z * trag * h;
        }
        taut = true;
      } else taut = dl > this.Lc - 0.02;
      // am Anschlag hält der gestreckte Arm den Körper auf Abstand (kein Überschießen über den Anker), Schwung wird abgefangen
      if (this.Lc <= minLc + 0.25 && reel) {
        nR.subVectors(C, a); const d2 = nR.length();
        if (d2 < this.Lc - 0.08 && d2 > 1e-4) { nR.divideScalar(d2); C.copy(a).addScaledVector(nR, this.Lc - 0.08); const vr3 = v.dot(nR); if (vr3 < 0) v.addScaledVector(nR, -vr3); }
        v.multiplyScalar(Math.exp(-6 * h));
      }
      // Kapsel aus Wänden schieben (horizontal), Geschwindigkeit in die Wand entfernen
      tmp.copy(C);
      if (w.collideCapsule(tmp, GR.bodyR, -0.55, 0.6)) {
        const dx = tmp.x - C.x, dz = tmp.z - C.z, l = Math.hypot(dx, dz);
        if (l > 1e-6) { const vn = (v.x * dx + v.z * dz) / l; if (vn < 0) { v.x -= dx / l * vn; v.z -= dz / l * vn; } }
        C.x = tmp.x; C.z = tmp.z; wall = true;
      }
      // Körperachse: am straffen Seil zum Anker, sonst langsam aufrichten
      if (taut) {
        tmp.subVectors(a, C).normalize();
        // Neigung begrenzen: beim Einholen höchstens ~55° (schräg-aufrecht, Beine voraus wie Arc Raiders, statt waagrecht
        // „Superman“ knapp über dem Boden), beim Pendeln ~80°. Beim Einholen weicher eindrehen (Abheben ohne Ruck).
        const ein = this.reelV > 0.5 || reel, maxT = ein ? 0.96 : 1.4, cT = Math.cos(maxT);
        if (tmp.y < cT) { const hl = Math.hypot(tmp.x, tmp.z) || 1, sT = Math.sin(maxT); tmp.set(tmp.x / hl * sT, cT, tmp.z / hl * sT); }
        this.u.lerp(tmp, 1 - Math.exp(-(ein ? 9 : 16) * h)).normalize();
      }
      else this.u.lerp(UP, 1 - Math.exp(-2.2 * h)).normalize();
      // Füße am Boden / Kopf an der Decke
      const fx = C.x - this.u.x * GR.comH, fy = C.y - this.u.y * GR.comH, fz = C.z - this.u.z * GR.comH;
      const gr = w.groundAt(fx, fz, Math.max(fy, C.y) + 0.6, 3, this._gd);
      if (gr && fy < gr.y) {
        C.y += gr.y - fy;
        if (v.y < 0) { impact = Math.max(impact, -v.y); v.y = 0; }
        v.x *= Math.exp(-3.5 * h); v.z *= Math.exp(-3.5 * h);
        if (this.reelV > 0.5 && v.y < 2.2) v.y = 2.2;   // eingeholt: Füße stoßen sich vom Boden ab, nie schleifen
        touching = true; this.groundY = gr.y;
      }
      if (v.y > 0) { const c = rayHit(w, C, UP, 0.9, H); if (c) { C.y -= 0.9 - c.dist; v.y = 0; } }
    }
    // Seilkraft je Masse (in g) -> Motor-Grenze der Winde
    const Tg = tens / dt / grav;
    this.T = damp(this.T, Tg, 10, dt);
    this.motorK = damp(this.motorK, clamp(GR.reelMaxA / Math.max(0.01, this.T), 0.2, 1), 8, dt);
    this.taut = damp(this.taut, taut ? 1 : 0, taut ? 30 : 8, dt);
    this.wall = wall;
    if (tens > 6) this.events.push({ type: 'jerk', k: Math.min(1, tens / 25) });
    // Füße -> player
    const pos = pl.pos;
    pos.set(C.x - this.u.x * GR.comH, C.y - this.u.y * GR.comH, C.z - this.u.z * GR.comH);
    const b = w.bounds; if (b) { pos.x = clamp(pos.x, b[0], b[2]); pos.z = clamp(pos.z, b[1], b[3]); }
    const hs = Math.hypot(v.x, v.z);
    // Landen: Füße am Boden, Seil locker (oder langsam), Winde aus
    if (touching && this.reelV < 0.5 && v.y <= 0.3 && (!taut || hs < 5.5)) {
      const gy = this.groundY ?? pos.y;
      pos.y = gy; this.owned = false; this.u.set(0, 1, 0);
      pl.grounded = true; pl.vy = 0; pl.slide.set(0, 0, 0); pl.speed = Math.min(hs * 0.5, P.run); if (hs > 0.5) pl.yaw = Math.atan2(v.x, v.z);
      pl.landT = 0; pl.landAmt = clamp(impact / 7, 0.2, 1); pl.airTime = 0; pl.visualY = pos.y;
      pl.events.push({ type: 'land', impact });
      if (impact > 9) pl.triggerStumble('fall');
      pl.vel.copy(v); pl.mode = 'walk';
      if (this.vomDach) { this.detach(pl, false); this.setState(null); this.events.push({ type: 'unten' }); }   // abgeseilt und unten angekommen: Seil löst sich
      return;
    }
    pl.grounded = false; pl.vy = v.y; pl.vel.copy(v); pl.airTime += dt; pl.visualY = pos.y;
    pl.slide.set(0, 0, 0); pl.speed = 0; pl.slideT = -1; pl.jumpPrep = -1; pl.cover = null; pl.landT += dt;
    pl.mode = 'grapple'; pl.actualSpeed = damp(pl.actualSpeed, 0, 4, dt); pl.hocke = damp(pl.hocke, 0, 6, dt);
    pl.bal.x = damp(pl.bal.x, 0, 4, dt); pl.bal.y = damp(pl.bal.y, 0, 4, dt); pl.bal.vx = pl.bal.vy = 0;
    // Blickrichtung: in Flugrichtung, langsam auch zum Anker
    const ty = hs > 1.5 ? Math.atan2(v.x, v.z) : Math.atan2(a.x - C.x, a.z - C.z);
    const dy = wrap(ty - pl.yaw); pl.yaw = wrap(pl.yaw + Math.sign(dy) * Math.min(Math.abs(dy), 3.2 * dt));
    pl.yawRate = damp(pl.yawRate, 0, 6, dt);
    if (C.y < (w.minY ?? -100)) { pl.events.push({ type: 'respawn' }); this.reset(); return; }
    // Seil durch ein Gebäude? -> lösen (zwei Prüfungen in Folge, je 0,1 s)
    if ((this.blockT -= dt) <= 0) {
      this.blockT = 0.1;
      const G = this._v1.copy(pos).addScaledVector(this.u, GR.gripH);
      const nb = this.ledge ? this._v2.copy(this.ledge.normal).add(UP).normalize() : this.anchorN;
      if (!this.vomDach && !this.ropeClear(G, a, nb)) { if (++this.blockN >= 2) { this.detach(pl); this.events.push({ type: 'blocked' }); return; } }
      else this.blockN = 0;
    }
    // an der Fassade angekommen: Dachkante bis 3,5 m über dem Anker suchen (einmal je Anker) -> automatisch hochziehen
    if (!this.ledge && reel && !this.edgeTried && Math.abs(this.anchorN.y) < 0.55) {
      const G = this._v1.copy(pos).addScaledVector(this.u, GR.gripH);
      if (G.distanceTo(a) < 1.6) {
        this.edgeTried = true;
        const e = this.findEdge(a, this.anchorN, null, 4.5);   // Dach ~3,5 m + Attika
        if (e) this.ledge = { point: e.point.clone(), normal: e.normal.clone(), roofY: e.roofY, lip: e.lip, k: 0, p0: new THREE.Vector3() };
      }
    }
    // Dachkante erreicht?
    if (this.ledge && reel) {
      const G = this._v1.copy(pos).addScaledVector(this.u, GR.gripH);
      const hd = Math.hypot(pos.x - this.ledge.point.x, pos.z - this.ledge.point.z);
      // früh genug übernehmen (bis 2,4 m vor dem Anker): die Kurve in startLedge trägt das Tempo weiter, statt erst an Vorsprüngen
      // der Fassade abzuprallen
      if ((G.distanceTo(a) < 2.4 || (pos.y > this.ledge.roofY - 1.3 && hd < 2.6)) && pos.y < this.ledge.roofY + 0.6) this.startLedge(pl);
    }
  }

  startLedge(pl) {
    const L = this.ledge, w = this.world;
    // Dach frei? Stehplatz 0,7 m hinter der Kante + Kopffreiheit
    const st = this._v1.copy(L.point).addScaledVector(L.normal, -0.7);
    const g = w.groundAt(st.x, st.z, L.roofY + 1.0, 2.5, this._gd);
    if (!g || Math.abs(g.y - L.roofY) > 0.8) return;
    st.y = g.y + 0.25;
    if (rayHit(w, st, UP, 1.7, this._h)) return;
    L.k = 0; L.p0.copy(pl.pos); L.standY = g.y;
    // Ablauf: A) Seilzug an der Wand bis Hände an der Kante (<= ~5,5 m/s), B) Klimmzug ~0,9 s (letzte ~2 m), C) nach innen aufs Dach
    L.hang = new THREE.Vector3(L.point.x + L.normal.x * 0.36, L.point.y - GR.gripH + 0.05, L.point.z + L.normal.z * 0.36);
    L.tC = 0; L.t = 0;                                    // B = Vault-Bogen, Landung macht die Figur
    L.top = Math.max(L.roofY, L.standY, L.lip || -1e9);
    // Phase A als Hermite-Kurve: startet mit dem Ankunftstempo (kein harter Stopp an der Wand), endet mit Steigtempo vUp nach oben,
    // das Phase B nahtlos übernimmt. Tempo in die Wand begrenzt die Dauer so, dass die Kurve nicht in die Wand überschwingt.
    const n = L.normal, vUp = 3.2;
    L.v0 = this.v.clone(); if (L.v0.length() > 7) L.v0.setLength(7);
    // kommt der Körper schon auf Hanghöhe oder höher an: Hände greifen entsprechend höher (sonst sackt er erst ab und steigt wieder)
    L.hang.y = Math.max(L.hang.y, Math.min(L.point.y - GR.gripH + 0.5, L.p0.y + 0.25 + Math.max(0, L.v0.y) * 0.12));
    if (this.frei) L.hang.y = Math.max(L.hang.y, L.p0.y);                     // ohne Seil nie tiefer als die Füße gerade sind (niedrige Mauer: aufstützen)
    L.v1 = new THREE.Vector3(0, vUp, 0);
    const D = (L.p0.x - L.hang.x) * n.x + (L.p0.z - L.hang.z) * n.z;        // Abstand vor der Hängeposition (nach außen +)
    const vin = -(L.v0.x * n.x + L.v0.z * n.z);                               // Tempo Richtung Wand
    if (D < 0.08 && vin > 0) L.v0.addScaledVector(n, vin);                    // schon an der Wand: Anteil in die Wand weg
    let tA = clamp(L.p0.distanceTo(L.hang) / 4.5, 0.15, 1.2);
    if (D >= 0.08 && vin > 0.1) tA = Math.min(tA, Math.max(0.12, 3 * D / vin));
    if (this.frei) tA = Math.max(tA, 0.36);                                   // ohne Seil: Zeit zum Hochgreifen
    L.tA = tA;
    // Phase B: waagrecht erst über die Kante, wenn die Füße hoch genug sind (x = Glättung ab 35 %), senkrecht Bézier mit
    // Starttempo vUp; Kontrollhöhe Y2 so, dass die Füße über der Kante/Attika mindestens 15 cm Luft haben.
    // Zeit wird umgebogen (Steigung 1,5 am Anfang, 0,5 am Ende): Füße setzen mit wenig Tempo auf, das die Landehocke übernimmt
    // Dauer nach Steighöhe (bisher fest 0,55 s -> bis 11 m/s Spitze, wirkte wie ein Katapult)
    L.tB = clamp(0.42 + 0.13 * (L.top + 0.15 - L.hang.y), 0.55, 0.85);
    if (this.frei) L.tB = clamp(0.55 + 0.26 * (L.top + 0.15 - L.hang.y), 0.75, 1.2);   // ohne Seil aus eigener Kraft: ruhiger (max. ~4,5 m/s)
    const y0 = L.hang.y, y3 = L.standY, Y1 = y0 + vUp * L.tB / (3 * 1.5);
    const xf = (s) => -0.36 + 1.06 * smooth((s - 0.35) / 0.65);              // Füße relativ zur Kante (−n = nach innen +)
    const yb = (s, Y2) => { const r = 1 - s; return r * r * r * y0 + 3 * r * r * s * Y1 + 3 * r * s * s * Y2 + s * s * s * y3; };
    let Y2 = L.top;
    for (let it = 0; it < 60; it++) {
      let ok = true;
      for (let i = 0; i <= 24 && ok; i++) { const s = i / 24; const x = xf(s); if (x > -0.12 && x < 0.32 && yb(s, Y2) < L.top + 0.15) ok = false; }
      if (ok) break; Y2 += 0.1;
    }
    L.Y1 = Y1; L.Y2 = Y2;
    L.dur = L.tA + L.tB + L.tC;
    this.v.set(0, 0, 0); this.reelV = 0;
    // Hände greifen die Kante: Haken löst sich und wird eingezogen
    this.payout = Math.max(0.3, this.Lc - (GR.gripH - GR.comH));
    // Agent B: Haken bleibt stecken, solange das Seil die Figur noch die Wand hochzieht; sobald die Hände die Kante erreichen, schnellt
    // das Seil ins Gerät zurück (stepLedge). Vorher lief es schlaff als waagerechte Linie über die Wand.
    this.hookMode = this.frei ? 'none' : 'stuck';
    this.setState('ledge');
    this.events.push({ type: 'ledge' });
  }
  stepLedge(pl, dt) {
    if (this.abseil) return this.stepAbseil(pl, dt);
    const L = this.ledge;
    L.t = (L.t || 0) + dt;
    L.k = Math.min(1, L.t / (L.dur || GR.ledgeDur));
    if (this.hookMode === 'stuck') {                                    // Agent B: Seil straff bis die Hände an der Kante sind
      if (pl.pos.y + GR.gripH >= L.point.y - 0.1) { this.hookMode = 'none'; this.rope.init = false; }
      else {
        this.payout = this.gripPoint(pl, this._v2).distanceTo(this.hook);
      }
    }
    const k = L.k, n = L.normal;
    const wallX = L.hang.x, wallZ = L.hang.z;
    const top = Math.max(L.roofY, L.standY, L.lip || -1e9) + 0.08;   // über die Attika hinweg
    const prev = this._v3.copy(pl.pos);
    if (L.t < L.tA) {                       // A: Seilzug an der Wand hoch (Hermite: Ankunftstempo -> Steigtempo), bis die Hände an der Kante sind
      const s = L.t / L.tA, s2 = s * s, s3 = s2 * s, T = L.tA;
      const h00 = 2 * s3 - 3 * s2 + 1, h10 = s3 - 2 * s2 + s, h01 = -2 * s3 + 3 * s2, h11 = s3 - s2;
      pl.pos.set(0, 0, 0).addScaledVector(L.p0, h00).addScaledVector(L.v0, h10 * T).addScaledVector(L.hang, h01).addScaledVector(L.v1, h11 * T);
    } else {                                // B: Zip-up + Vault – von der Wand über Kante/Attika auf den Stehplatz, Tempo stetig aus A
      const s0 = Math.min(1, (L.t - L.tA) / L.tB), s = 0.5 * s0 + 0.5 * (1 - (1 - s0) * (1 - s0)), r = 1 - s;   // Anfang ×1,5, Ende ×0,5
      let e = (0.36 + (-0.36 + 1.06 * smooth((s - 0.35) / 0.65))) / 1.06;        // waagrechter Anteil 0..1 (wie xf in startLedge)
      const ix = L.point.x - n.x * 0.7, iz = L.point.z - n.z * 0.7;
      let y = r * r * r * L.hang.y + 3 * r * r * s * L.Y1 + 3 * r * s * s * L.Y2 + s * s * s * L.standY;
      if (this.frei) {
        // ohne Seil (aus eigener Kraft): gerade hoch, bis die Füße 16 cm über der Kante sind (60 % der Zeit, Start mit dem
        // Steigtempo aus Phase A), erst dann nach vorn und weich auf den Stehplatz – kein hoher Bogen über dem Dach
        const k1 = 0.6, yTop = L.top + 0.16;
        if (s0 < k1) { const q = s0 / k1, q2 = q * q, q3 = q2 * q, T = k1 * L.tB; y = (2 * q3 - 3 * q2 + 1) * L.hang.y + (q3 - 2 * q2 + q) * T * L.v1.y + (-2 * q3 + 3 * q2) * yTop; }
        else y = yTop + (L.standY - yTop) * smooth((s0 - k1) / (1 - k1));
        e = smooth((s0 - 0.52) / 0.48);
      }
      pl.pos.set(wallX + (ix - wallX) * e, y, wallZ + (iz - wallZ) * e);
      L.k = Math.min(1, L.t / L.dur);
    }
    this.u.lerp(UP, 1 - Math.exp(-6 * dt)).normalize();
    this.C.copy(pl.pos).addScaledVector(this.u, GR.comH);
    if (this.hookMode === 'stuck') this.Lc = this.anchor.distanceTo(this.C);   // Seil zieht noch -> straff zeichnen
    pl.vel.subVectors(pl.pos, prev).divideScalar(Math.max(dt, 1e-4)); this.v.copy(pl.vel);
    pl.yaw = wrap(pl.yaw + wrap(Math.atan2(-n.x, -n.z) - pl.yaw) * (1 - Math.exp(-10 * dt))); pl.visualY = pl.pos.y;   // weich zur Wand drehen (vorher Sprung)
    pl.grounded = false; pl.mode = 'grapple'; pl.vy = pl.vel.y;
    if (k >= 1) {
      pl.pos.y = L.standY; pl.grounded = true; pl.vy = 0; pl.speed = 0; pl.slide.set(0, 0, 0); pl.vel.set(0, 0, 0); pl.visualY = pl.pos.y;
      pl.landT = 0; pl.landAmt = 0.25; pl.mode = 'walk';
      this.attached = false; this.owned = false; this.ledge = null; this.frei = false; if (this.hookMode !== 'none') this.hookMode = 'back'; this.u.set(0, 1, 0);
      this.setState(null);
      this.events.push({ type: 'dach' });
    }
  }

  // ---------- nach player.update: Schnittstelle player.grapple füllen ----------
  publish(pl, inp) {
    const st = this.attached && this.state !== 'ledge' ? ((this.reelV > 0.3 || (inp && (inp.reel || inp.run) && this.owned)) ? 'reel' : 'swing') : this.state;
    if (this.attached && this.state !== 'ledge' && this.state !== st && (this.state === 'swing' || this.state === 'reel' || this.state === 'fire')) this.setState(st);
    const active = this.state !== null || this.aim.on;
    if (!active) { this.g = null; pl.grapple = null; return null; }
    let g = this._g;
    if (!g) g = this._g = { state: null, t: 0, aimDir: new THREE.Vector3(), aimValid: false, target: null, hook: new THREE.Vector3(), anchor: null, grip: new THREE.Vector3(), bodyUp: new THREE.Vector3(0, 1, 0), vel: new THREE.Vector3(), speed: 0, taut: 0, reel: 0, swing: 0, hand: 'R', ledge: null, aiming: false, wall: false, ropeLen: 0, _t: new THREE.Vector3(), _a: new THREE.Vector3() };
    g.state = this.state || 'aim'; g.t = this.stateT;
    g.aiming = this.aim.on; g.aimDir.copy(this.aim.dir); g.aimValid = this.aim.on && this.aim.valid;
    g.target = this.aim.on && this.aim.has ? g._t.copy(this.aim.point) : null;
    g.hook.copy(this.hook); g.anchor = this.attached ? g._a.copy(this.anchor) : null;
    this.gripPoint(pl, g.grip);
    g.bodyUp.copy(this.u);
    g.vel.copy(this.owned ? this.v : pl.vel); g.speed = g.vel.length();
    g.taut = this.attached ? this.taut : 0; g.reel = this.attached ? clamp(this.reelV / GR.reelMax, 0, 1) : 0;
    g.wall = this.wall && this.owned;
    g.ropeLen = this.attached ? Math.max(0, this.Lc - (GR.gripH - GR.comH)) : this.payout;
    // Wand vor den Füßen (für das Abstützen, carlos.wandStuetze): zwei Strahlen auf Hüftbreite, ~0,5 m unter der Hüfte, Richtung
    // Fassade (Anker-Normale; bei Ankern an Decken/Dachflächen waagrecht zum Anker). Nur am Seil in der Luft.
    g.wand = null;
    if (this.attached && this.owned && this.state !== 'ledge') {
      const d = this._v1.set(-this.anchorN.x, 0, -this.anchorN.z);
      if (Math.abs(this.anchorN.y) > 0.55 || d.lengthSq() < 1e-4) d.set(this.anchor.x - this.C.x, 0, this.anchor.z - this.C.z);
      if (d.lengthSq() > 1e-4) {
        d.normalize();
        const W = this._wand || (this._wand = { L: new THREE.Vector3(), R: new THREE.Vector3(), n: new THREE.Vector3(), dist: 0 });
        let ok = 0, dist = 0;
        for (const [k, sg] of [['L', 1], ['R', -1]]) {
          const o = this._v2.copy(pl.pos).addScaledVector(this.u, 0.92); o.x += d.z * 0.15 * sg; o.z -= d.x * 0.15 * sg; o.y -= 0.5;
          const h = rayHit(this.world, o, d, 1.3, this._h);
          if (h && Math.abs(h.normal.y) < 0.5) { W[k].copy(h.point); if (ok) W.n.add(h.normal); else W.n.copy(h.normal); dist += h.dist; ok++; }
        }
        if (ok === 2) { W.n.normalize(); W.dist = dist / 2; g.wand = W; }
      }
    }
    // Pendelphase: Winkel des Seils zur Senkrechten, Vorzeichen: Körper vor (+) / hinter (−) dem Anker in Flugrichtung
    if (this.attached && this.owned) {
      const C = this.C, ox = C.x - this.anchor.x, oz = C.z - this.anchor.z, oy = this.anchor.y - C.y;
      const ang = Math.atan2(Math.hypot(ox, oz), Math.max(1e-3, oy));
      const hv = Math.hypot(this.v.x, this.v.z), dir = hv > 0.3 ? (ox * this.v.x + oz * this.v.z) / (hv * (Math.hypot(ox, oz) || 1)) : 0;
      g.swing = clamp(ang / (Math.PI / 2), 0, 1) * clamp(dir * 1.5, -1, 1);
    } else g.swing = 0;
    if (this.ledge && this.state === 'ledge') { g.ledge = g.ledge || { point: new THREE.Vector3(), normal: new THREE.Vector3(), k: 0 }; g.ledge.point.copy(this.ledge.point); g.ledge.normal.copy(this.ledge.normal); g.ledge.k = this.ledge.k; const L_ = this.ledge; g.ledge.top = L_.top; g.ledge.phase = L_.pubPhase || (L_.t < L_.tA ? 'A' : 'B'); g.ledge.s = L_.pubS !== undefined ? L_.pubS : (L_.t < L_.tA ? L_.t / L_.tA : Math.min(1, (L_.t - L_.tA) / L_.tB)); g.ledge.p0y = L_.p0.y; g.ledge.frei = !!this.frei; g.ledge.abseil = !!this.abseil && L_.pubPhase === 'B'; }
    else g.ledge = null;
    this.g = g; pl.grapple = g;
    return g;
  }

  // ---------- nach carlos.update + Kamera: Seil, Haken, Treffer-Effekt, Fadenkreuz ----------
  draw(dt, pl, gripWorld) {
    const cam = this.camera;
    // Mindestbreite des Seils: ~0,7 px Radius
    const hpx = Math.max(1, (this.hudH || innerHeight));
    this.rope.uPix.value = 0.7 * 2 * Math.tan(THREE.MathUtils.degToRad(cam.fov) / 2) / hpx;
    const showRope = this.hookMode !== 'none';
    const a = gripWorld && Number.isFinite(gripWorld.x) && this.g ? gripWorld : (this.g ? this.g.grip : this.gripPoint(pl, this._v1));
    if (showRope) {
      const g = this.world.groundAt(pl.pos.x, pl.pos.z, pl.pos.y + 0.5, 3, this._gd);
      const len = this.attached ? Math.max(0.05, this.Lc - (GR.gripH - GR.comH)) : this.payout;
      // am Seil: Seil zwischen Hand und Anker genau so lang wie die Physik sagt (straff = gerade)
      let rl = len;
      if (this.attached) { const Cn = this.owned ? this.C : this._v4.copy(pl.pos).addScaledVector(UP, GR.comH); rl = a.distanceTo(this.hook) + Math.max(0, this.Lc - this.anchor.distanceTo(Cn)); }
      this.rope.para = this.hookMode === 'out' || this.hookMode === 'back';
      this.rope.update(dt, a, this.hook, rl, g ? g.y : null);
      this.rope.mesh.visible = true;
      // Haken: fliegt mit der Spitze voran, steckt mit der Spitze in der Fläche
      const H = this.hookObj; H.visible = true;
      if (this.hookMode === 'stuck') { H.position.copy(this.hook).addScaledVector(this.anchorN, 0.035); this._q.setFromUnitVectors(UP, this._v2.copy(this.anchorN).negate()); }
      else { H.position.copy(this.hook); const d = this.hookMode === 'back' ? this._v2.subVectors(this.hook, a).normalize() : this.hookDir; this._q.setFromUnitVectors(UP, d); }
      H.quaternion.copy(this._q);
    } else { this.rope.mesh.visible = false; this.hookObj.visible = false; this.rope.init = false; }
    // Treffer-Ring (dezent, 0,35 s)
    if (this.ringT < 0.35) {
      this.ringT += dt; const k = this.ringT / 0.35;
      this.ring.scale.setScalar(0.05 + 0.4 * Math.sqrt(k)); this.ring.material.opacity = 0.55 * (1 - k) * (1 - k);
      this.ring.visible = k < 1;
    } else this.ring.visible = false;
    // HUD
    if (this.hud && this.hud.grapple) {
      const A = this.aim;
      let sx = null, sy = null;
      if (A.on && A.has) {
        const p = this._v3.copy(A.point).project(cam);
        if (p.z < 1) { sx = (p.x * 0.5 + 0.5) * 100; sy = (-p.y * 0.5 + 0.5) * 100; }
      }
      const F = this.fokus;
      this.hud.grapple({ on: A.on, valid: A.valid, has: A.has, x: sx, y: sy, edge: !!A.edge, dist: A.dist, why: A.why, attached: this.attached,
        fokus: F ? F.akku : null, slow: !!(F && F.an), kette: this.kette || 0, luft: !pl.grounded, drohne: !!A.drohne });
    }
  }
}
