// Fortbewegung im Stil von Death Stranding: träge Beschleunigung, weiches Drehen, Bodenhaftung per Raycast,
// Stufen bis ~27 cm, Rutschen an Steilhängen, Schwerkraft, Ausdauer und ein Gleichgewichtssystem.
import * as THREE from 'three';

export const P = {
  walk: 1.5, run: 4.5, careful: 1.05,                              // careful = Schleichen (C)
  accelWalk: 2.0, accelRun: 1.7, decel: 3.0, decelHard: 5.5,     // m/s²
  turnStand: 4.2, turnWalk: 3.0, turnRun: 1.7,                     // rad/s
  gravity: 13.5, stepUp: 0.27, snapDown: 0.42, radius: 0.3, height: 1.85,
  slideStart: Math.cos(THREE.MathUtils.degToRad(35)), slideAccel: 8.5,
  hopV: 3.1,
  staminaRun: 0.10, staminaRegenWalk: 0.10, staminaRegenStand: 0.2, runMin: 0.22,
  stumbleDur: 1.42, recoverDur: 0.6,
  // Sprung (wie in Shootern: kurzes Einfedern, kräftiger Absprung, beim Laufen weiter nach vorn), Landung federt nach Aufprall ab
  jumpV: 3.9, jumpPrep: 0.09, jumpRunBoost: 0.9, landDur: 0.32,
  // Schleichen (C) und Rutschen über den Boden (C beim Sprinten)
  sneak: 1.05, slideDur: 0.95, slideFric: 3.4, slideMin: 2.4,
  // Deckung (X): Wand suchen, entlang gleiten, an der Kante herausschauen
  coverReach: 1.15, coverGap: 0.34, coverSpeed: 1.2,
};
// Admin-Modus: keine Ausdauer, kein Stolpern, sehr schnell (Taste M schaltet um)
export const PA = {
  walk: 3.2, run: 14.0, careful: 1.6,
  accelWalk: 7.0, accelRun: 11.0, decel: 9.0, decelHard: 14.0,
  turnStand: 7.0, turnWalk: 6.0, turnRun: 4.2,
};

const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const wrap = (a) => Math.atan2(Math.sin(a), Math.cos(a));
const damp = (a, b, k, dt) => a + (b - a) * (1 - Math.exp(-k * dt));

function rng(seed) { return () => { seed |= 0; seed = (seed + 0x6D2B79F5) | 0; let t = Math.imul(seed ^ (seed >>> 15), 1 | seed); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }

export class Player {
  constructor(world) {
    this.world = world;
    this.pos = new THREE.Vector3();
    this.prev = new THREE.Vector3();
    this.yaw = 0;                 // Blickrichtung des Körpers: vorwärts = (sin yaw, 0, cos yaw)
    this.speed = 0;               // Vorwärtsgeschwindigkeit (gewollt)
    this.actualSpeed = 0;         // gemessene horizontale Geschwindigkeit (geglättet)
    this.vel = new THREE.Vector3();          // tatsächliche Geschwindigkeit (für Kamera)
    this.slide = new THREE.Vector3();        // Rutsch-/Flugimpuls
    this.vy = 0; this.grounded = true; this.airTime = 0;
    this.normal = new THREE.Vector3(0, 1, 0);
    this.visualY = 0;
    this.yawRate = 0; this.longAccel = 0;
    this.grade = 0; this.cross = 0; this.rough = 0;
    this.stamina = 1; this.exhausted = false;
    this.bal = { x: 0, y: 0, vx: 0, vy: 0, nx: 0, ny: 0 };     // x: + = kippt nach rechts, y: + = nach vorn
    this.stumbleT = -1; this.recoverT = 0; this.stumbles = 0;
    this.mode = 'walk'; this.running = false; this.careful = false; this.stabilize = false;
    this.idleTime = 0;
    this.admin = false;           // Admin-Modus (siehe PA)
    this.events = [];             // 'stumble', 'land', 'step' … (vom Hauptprogramm abgeholt)
    this.rand = rng(77);
    this._g = {}; this._s = [{}, {}, {}, {}, {}];
    // Bewegungs-Zustände für Animation/Kamera
    this.hocke = 0;               // 0..1 geduckt (Schleichen, niedrige Deckung)
    this.slideT = -1; this.slideV = 0; this.slideYaw = 0;    // Boden-Rutschen
    this.jumpPrep = -1;           // Einfedern vor dem Absprung (s)
    this.landT = 9; this.landAmt = 0;                         // Abfedern nach der Landung
    this.cover = null;            // { n: Wandnormale (von der Wand weg), low, peek, dir }
    this.vault = null;            // Übersteigen: { t, dur, from, to, apex, yaw, speed, p }
    this.vaultOk = false;         // nur Figuren mit Vault-Clip (setzt main.js)
    this.duesen = false;          // Sprungdüsen angelegt (Inventar) -> Doppelsprung
    this.airJump = 0;             // Düsenzündungen übrig, füllt sich am Boden
    this.flip = null;             // Rückwärtssalto: { t, dur, p } (S + Leertaste im Stand, mit Düsen)
    this.flipOk = false;          // nur Figuren mit Backflip-Clip (setzt main.js)
    this.flipPending = false;
    this.camOff = new THREE.Vector3();                        // Kamera-Versatz (Herausschauen)
    this.grapple = null;          // Grappler-Zustand für Figur/Kamera (js/grappler.js, Schnittstelle in pipeline/grappler/BEWEGUNG.md)
    this.grappler = null;         // Grappler-Mechanik (setzt main.js)
  }
  get sneaking() { return this.careful; }
  get sliding2() { return this.slideT >= 0; }
  get landDip() { return this.landT < P.landDur ? this.landAmt * Math.sin(Math.PI * Math.min(1, this.landT / P.landDur)) : 0; }

  // Wand für Deckung suchen: Strahlen in Hüft- und Brusthöhe in Blick-/Laufrichtung; Normale aus zwei Nachbarstrahlen
  findCover(dirYaw) {
    const w = this.world, o = new THREE.Vector3(), d = new THREE.Vector3();
    for (const off of [0, 0.5, -0.5, 1.0, -1.0, Math.PI]) {
      const a = dirYaw + off; d.set(Math.sin(a), 0, Math.cos(a));
      o.set(this.pos.x, this.pos.y + 0.75, this.pos.z);
      const h0 = w.raycast(o, d, P.coverReach);
      if (!(h0 < P.coverReach)) continue;
      const side = new THREE.Vector3(d.z, 0, -d.x);
      const pa = o.clone().addScaledVector(side, 0.18), pb = o.clone().addScaledVector(side, -0.18);
      const ha = w.raycast(pa, d, P.coverReach + 0.4), hb = w.raycast(pb, d, P.coverReach + 0.4);
      if (!(ha < 9) || !(hb < 9)) continue;
      const A = pa.addScaledVector(d, ha), B = pb.addScaledVector(d, hb);
      const t = B.clone().sub(A).setY(0).normalize();
      const n = new THREE.Vector3(-t.z, 0, t.x); if (n.dot(d) > 0) n.negate();          // zeigt von der Wand weg
      if (Math.abs(n.dot(d)) < 0.5) continue;                                              // zu schräg
      const hoch = w.raycast(o.clone().setY(this.pos.y + 1.5), d, h0 + 0.35);
      const hit = o.clone().addScaledVector(d, h0); hit.y = this.pos.y;
      return { n, p: hit, low: !(hoch < h0 + 0.3), peek: 0, dir: 1, edge: 0 };
    }
    return null;
  }

  // Deckung: an der Wand entlang (A/D relativ zur Kamera), an Kanten stoppen und herausschauen
  updateCover(dt, inp, camYaw) {
    const c = this.cover, w = this.world;
    const ix = (inp.right ? 1 : 0) - (inp.left ? 1 : 0), iz = (inp.forward ? 1 : 0) - (inp.back ? 1 : 0);
    const fx = -Math.sin(camYaw), fz = -Math.cos(camYaw), rx = Math.cos(camYaw), rz = -Math.sin(camYaw);
    const mx = fx * iz + rx * ix, mz = fz * iz + rz * ix;
    const t = new THREE.Vector3(c.n.z, 0, -c.n.x);                                      // entlang der Wand
    const along = mx * t.x + mz * t.z, away = mx * c.n.x + mz * c.n.z;
    c.weg = away > 0.75 ? (c.weg || 0) + dt : 0;                                       // erst nach 0,35 s Wegdrücken raus (nicht zappelig)
    if (inp.cover || inp.jump || c.weg > 0.35) { this.cover = null; this.events.push({ type: 'cover_aus' }); return; }
    let move = Math.abs(along) > 0.3 ? Math.sign(along) : 0;
    if (move) c.dir = move;
    // Kante voraus? Strahl zur Wand von einer Stelle 0,4 m weiter
    let edge = 0;
    if (move) {
      const probe = new THREE.Vector3(this.pos.x + t.x * move * 0.4, this.pos.y + 0.75, this.pos.z + t.z * move * 0.4);
      const hd = w.raycast(probe, c.n.clone().negate(), P.coverGap + 0.45);
      if (!(hd < P.coverGap + 0.4)) { edge = move; move = 0; }
    }
    c.peek += ((edge ? 1 : 0) - c.peek) * Math.min(1, dt * 7); c.edge = edge || (c.peek > 0.05 ? c.edge : 0);
    const v = move * P.coverSpeed * (c.low ? 0.85 : 1);
    this.pos.x += t.x * v * dt; this.pos.z += t.z * v * dt;
    // an die Wand ziehen (Abstand halten), Wandnormale nachführen
    const o = new THREE.Vector3(this.pos.x, this.pos.y + 0.75, this.pos.z);
    const hd = w.raycast(o, c.n.clone().negate(), 1.2);
    if (hd < 1.2) { const k = Math.min(1, dt * 10); this.pos.x += c.n.x * (P.coverGap - hd) * k; this.pos.z += c.n.z * (P.coverGap - hd) * k; }
    w.collideCapsule(this.pos, P.radius * 0.8, P.stepUp + P.radius, P.height - P.radius);
    const g = w.groundAt(this.pos.x, this.pos.z, this.pos.y + P.stepUp + 0.35, 4, this._g); if (g) this.pos.y = g.y;
    // Blick: seitlich an der Wand entlang, Rücken zur Wand
    this.yaw = Math.atan2(t.x * c.dir, t.z * c.dir) + c.dir * -0.35;
    this.speed = 0; this.actualSpeed = damp(this.actualSpeed, Math.abs(v), 10, dt);
    this.camOff.set(t.x * c.dir * c.peek * 0.55 + c.n.x * c.peek * 0.25, (c.low ? -0.35 : 0) + c.peek * (c.low ? 0.25 : 0), t.z * c.dir * c.peek * 0.55 + c.n.z * c.peek * 0.25);
  }

  // ---------- Übersteigen (Vault, Sprungtaste vor niedriger Mauer/Geländer): Hindernis vermessen ----------
  // Hüft-/Kniehöhe getroffen, darüber frei, Oberkante 0,45-1,25 m, dahinter Boden in erreichbarer Tiefe -> hinüber statt springen.
  findVault() {
    const w = this.world, sy = Math.sin(this.yaw), cy = Math.cos(this.yaw);
    const d = new THREE.Vector3(sy, 0, cy);
    const reach = clamp(0.55 + this.speed * 0.22, 0.75, 1.5);
    const o = new THREE.Vector3(this.pos.x, this.pos.y + 0.55, this.pos.z);
    let hd = w.raycast(o, d, reach);
    if (!(hd < reach)) { o.y = this.pos.y + 0.95; hd = w.raycast(o, d, reach); }
    if (!(hd < reach)) return null;
    if (w.raycast(o.setY(this.pos.y + 1.45), d, hd + 0.75) < hd + 0.7) return null;     // oben nicht frei -> Wand, kein Zaun
    const hx = this.pos.x + sy * (hd + 0.12), hz = this.pos.z + cy * (hd + 0.12);
    const top = w.groundAt(hx, hz, this.pos.y + 1.42, 1.6, this._g);                     // Oberkante von oben antasten
    if (!top) return null;
    const topY = top.y;                                   // merken: this._g wird von der nächsten Abfrage überschrieben
    const h = topY - this.pos.y;
    if (h < 0.45 || h > 1.25) return null;
    const lx = this.pos.x + sy * (hd + 1.05), lz = this.pos.z + cy * (hd + 1.05);        // Landepunkt dahinter
    const land = w.groundAt(lx, lz, topY + 0.45, 4, this._g);
    if (!land || land.y > this.pos.y + 0.6 || land.y < this.pos.y - 2.4) return null;
    if (w.raycast(new THREE.Vector3(this.pos.x, topY + 0.42, this.pos.z), d, hd + 1.0) < hd + 0.95) return null;   // Weg über die Kante frei?
    return { top: topY, dist: hd, land: new THREE.Vector3(lx, land.y, lz) };
  }

  // Übersteigen ausführen: Wurzel auf Bogenbahn (XZ gleichmäßig, Y bis Oberkante - 0,30, dann hinunter), Eingaben gesperrt
  updateVault(dt) {
    const v = this.vault, s = (u) => u * u * (3 - 2 * u);
    v.t += dt;
    const p = v.p = Math.min(1, v.t / v.dur), pa = 0.45;
    this.pos.x = v.from.x + (v.to.x - v.from.x) * p;
    this.pos.z = v.from.z + (v.to.z - v.from.z) * p;
    this.pos.y = p < pa ? v.from.y + (v.apex - v.from.y) * s(p / pa) : v.apex + (v.to.y - v.apex) * s((p - pa) / (1 - pa));
    this.yaw = v.yaw; this.visualY = this.pos.y;
    this.grounded = true; this.vy = 0; this.slide.set(0, 0, 0); this.slideT = -1; this.jumpPrep = -1;
    this.mode = 'vault'; this.running = false; this.careful = false;
    this.speed = v.speed; this.actualSpeed = damp(this.actualSpeed, v.speed, 10, dt);
    this.vel.set((this.pos.x - this.prev.x) / Math.max(dt, 1e-4), (this.pos.y - this.prev.y) / Math.max(dt, 1e-4), (this.pos.z - this.prev.z) / Math.max(dt, 1e-4));
    this.bal.x = damp(this.bal.x, 0, 5, dt); this.bal.y = damp(this.bal.y, 0, 5, dt); this.bal.vx = this.bal.vy = 0;
    this.hocke = damp(this.hocke, 0, 7, dt);
    if (p >= 1) {
      const g = this.world.groundAt(this.pos.x, this.pos.z, this.pos.y + P.stepUp + 0.3, 4, this._g);
      if (g) { this.pos.y = g.y; this.normal.set(g.nx, g.ny, g.nz); }
      this.vault = null; this.speed = v.speed * 0.9;
      this.landT = 0; this.landAmt = 0.22;
      this.events.push({ type: 'land', impact: 2.0 });
    }
  }

  spawn(x, y, z, yaw) {
    const g = this.world.groundAt(x, z, y + 0.6, 400, this._g)   // knapp über y suchen: sonst landet man in Räumen auf der Decke || this.world.groundAt(x, z, y + 300, 1000, this._g);
    this.pos.set(x, g ? g.y : y, z); this.prev.copy(this.pos);
    this.visualY = this.pos.y; this.yaw = yaw; this.speed = 0; this.vy = 0; this.slide.set(0, 0, 0);
    this.grounded = true; this.bal.x = this.bal.y = this.bal.vx = this.bal.vy = 0; this.stumbleT = -1; this.recoverT = 0;
    this.cover = null; this.vault = null; this.flip = null; this.flipPending = false;
    this.slideT = -1; this.jumpPrep = -1; this.landT = 9; this.camOff.set(0, 0, 0);
    if (this.grappler) this.grappler.reset();
  }

  get stumbling() { return this.stumbleT >= 0; }

  triggerStumble(reason = 'balance') {
    if (this.stumbleT >= 0 || this.admin) return;
    this.stumbleT = 0; this.stumbles++;
    this.speed *= 0.35;
    this.stamina = Math.max(0, this.stamina - 0.12);
    this.events.push({ type: 'stumble', reason });
  }

  // Bodenhöhe an einer Stelle relativ zur aktuellen Höhe (für Steigung/Unebenheit)
  sample(x, z, fallback) {
    const g = this.world.groundAt(x, z, this.pos.y + 1.2, 3, this._g);
    return g ? g.y : fallback;
  }

  update(dt, inp, camYaw) {
    const w = this.world;
    this.prev.copy(this.pos);
    // Grappler: in der Luft am Seil bzw. beim Hochziehen an der Dachkante bewegt js/grappler.js den Körper
    if (this.grappler && this.grappler.step(this, dt, inp, camYaw)) return;
    if (this.vault) { this.updateVault(dt); return; }
    const stumbling = this.stumbleT >= 0;
    if (stumbling) { this.stumbleT += dt; if (this.stumbleT >= P.stumbleDur) { this.stumbleT = -1; this.recoverT = P.recoverDur; } }
    if (this.recoverT > 0) this.recoverT -= dt;
    this.landT += dt;
    // C: beim Sprinten Rutschen, sonst Schleichen an/aus
    if (inp.crouchTap) {
      if (this.grounded && !stumbling && this.slideT < 0 && this.speed > P.slideMin && inp.run) { this.slideT = 0; this.slideV = this.speed * 1.12; this.slideYaw = this.yaw; this.events.push({ type: 'slide' }); }
      else this.sneakOn = !this.sneakOn;
    }
    // ---------- Deckung (X) ----------
    if (!this.cover && inp.cover && this.grounded && !stumbling && this.slideT < 0) {
      const camFwd = Math.atan2(-Math.sin(camYaw), -Math.cos(camYaw));
      const c = this.findCover(this.speed > 0.4 ? this.yaw : camFwd);
      if (c) { this.cover = c; this.events.push({ type: 'cover_an', low: c.low }); inp = { ...inp, cover: false }; }
      else this.events.push({ type: 'cover_nix' });
    }
    if (this.cover) {
      this.updateCover(dt, inp, camYaw);
      this.hocke = damp(this.hocke, this.cover && this.cover.low ? 1 : 0.15, 8, dt);
      const ddx = this.pos.x - this.prev.x, ddz = this.pos.z - this.prev.z;
      this.vel.set(ddx / Math.max(dt, 1e-4), 0, ddz / Math.max(dt, 1e-4)); this.visualY = damp(this.visualY, this.pos.y, 16, dt);
      this.mode = 'cover'; this.running = false; this.grounded = true; this.vy = 0; this.slide.set(0, 0, 0);
      this.stamina = Math.min(1, this.stamina + P.staminaRegenStand * dt); this.idleTime = 0;
      this.bal.x = damp(this.bal.x, 0, 4, dt); this.bal.y = damp(this.bal.y, 0, 4, dt); this.bal.vx = this.bal.vy = 0;
      return;
    }
    this.camOff.multiplyScalar(Math.exp(-8 * dt));

    // ---------- gewünschte Richtung relativ zur Kamera ----------
    const ix = (inp.right ? 1 : 0) - (inp.left ? 1 : 0), iz = (inp.forward ? 1 : 0) - (inp.back ? 1 : 0);
    let mag = Math.hypot(ix, iz);
    let targetYaw = this.yaw;
    if (mag > 0) {
      const fx = -Math.sin(camYaw), fz = -Math.cos(camYaw), rx = Math.cos(camYaw), rz = -Math.sin(camYaw);
      const dx = fx * iz + rx * ix, dz = fz * iz + rz * ix;
      targetYaw = Math.atan2(dx, dz); mag = Math.min(1, mag);
    }
    const control = !stumbling && this.grounded;
    if (!control) mag = 0;

    // ---------- Modus ----------
    this.stabilize = inp.balL && inp.balR;
    if (inp.run && mag > 0 && this.sneakOn) this.sneakOn = false;              // Sprinten beendet das Schleichen
    this.careful = (this.sneakOn || inp.careful) && !stumbling && this.slideT < 0;
    const A = this.admin ? PA : P;
    if (this.admin) { this.stamina = 1; this.exhausted = false; }
    if (this.stamina <= 0.001) this.exhausted = true;
    if (this.exhausted && this.stamina > P.runMin) this.exhausted = false;
    this.running = inp.run && !this.careful && !this.exhausted && mag > 0 && control;
    let maxSpeed = this.careful ? A.careful : this.running ? A.run : A.walk;
    if (this.stabilize) maxSpeed = Math.min(maxSpeed, P.walk * 0.7);
    if (this.recoverT > 0) maxSpeed = Math.min(maxSpeed, 0.6);
    this.mode = stumbling ? 'stumble' : this.slideT >= 0 ? 'slide' : !this.grounded ? 'air' : this.careful ? 'careful' : this.running ? 'run' : 'walk';

    // ---------- Drehen (begrenzt, langsamer bei Tempo) ----------
    const prevYaw = this.yaw;
    const delta = wrap(targetYaw - this.yaw);
    if (this.slideT >= 0) {                       // Rutschen: Richtung fast fest, nur leicht lenkbar
      this.slideT += dt; this.slideV = Math.max(0, this.slideV - P.slideFric * dt);
      if (mag > 0) this.slideYaw = wrap(this.slideYaw + clamp(wrap(targetYaw - this.slideYaw), -1, 1) * 0.6 * dt);
      this.yaw = this.slideYaw;
      if (this.slideT > P.slideDur || this.slideV < 1.0 || !this.grounded) this.slideT = -1;
    } else if (mag > 0) {
      const s = clamp(this.speed / A.run, 0, 1);
      let rate = this.speed < 0.4 ? A.turnStand : THREE.MathUtils.lerp(A.turnWalk, A.turnRun, s);
      if (this.careful) rate *= 0.75;
      const step = Math.sign(delta) * Math.min(Math.abs(delta), rate * dt, Math.abs(delta) * 10 * dt + 0.002);
      this.yaw = wrap(this.yaw + step);
    }
    // Grappler zielen (am Boden): Körper dreht zur Blickrichtung der Kamera, nur langsames Gehen
    if (this.grapple && this.grapple.aiming && this.grounded && this.slideT < 0) {
      const cf = Math.atan2(-Math.sin(camYaw), -Math.cos(camYaw)), dA = wrap(cf - this.yaw);
      this.yaw = wrap(this.yaw + Math.sign(dA) * Math.min(Math.abs(dA), 7 * dt, Math.abs(dA) * 12 * dt));
      maxSpeed = Math.min(maxSpeed, A.walk);
    }
    this.yawRate = damp(this.yawRate, wrap(this.yaw - prevYaw) / Math.max(dt, 1e-4), 12, dt);

    // ---------- Steigung voraus / Querneigung / Unebenheit (5 Bodenproben) ----------
    const sy = Math.sin(this.yaw), cy = Math.cos(this.yaw);
    const px = this.pos.x, pz = this.pos.z, h0 = this.grounded ? this.pos.y : this.sample(px, pz, this.pos.y);
    const hF = this.sample(px + sy * 0.35, pz + cy * 0.35, h0);
    const hB = this.sample(px - sy * 0.35, pz - cy * 0.35, h0);
    const hL = this.sample(px + cy * 0.17, pz - sy * 0.17, h0);        // linker Fuß (+X lokal)
    const hR = this.sample(px - cy * 0.17, pz + sy * 0.17, h0);
    const hC = this.sample(px, pz, h0);
    const grade = clamp((hF - hB) / 0.7, -1.2, 1.2);
    this.grade = damp(this.grade, grade, 8, dt);
    this.cross = damp(this.cross, clamp((hL - hR) / 0.34, -1, 1), 8, dt);
    const rough = Math.abs(hF + hB - 2 * hC) * 0.8 + Math.abs(hL + hR - 2 * hC) * 1.4;
    this.rough = damp(this.rough, Math.min(rough, 0.5), 6, dt);

    // ---------- Tempo (träge) ----------
    const align = mag > 0 ? Math.max(0, Math.cos(delta)) : 0;
    const uphill = Math.max(0, this.grade), downhill = Math.max(0, -this.grade);
    const slopeFactor = 1 / (1 + uphill * 0.8) * (1 + Math.min(0.12, downhill * 0.35));   // Treppe (Steigung ~0,53): ~1,05 m/s bergauf
    const target = maxSpeed * mag * Math.pow(align, 1.5) * slopeFactor;
    const prevSpeed = this.speed;
    if (this.slideT >= 0) this.speed = this.slideV;
    else if (target > this.speed) this.speed = Math.min(target, this.speed + (this.running ? A.accelRun : A.accelWalk) * (1 - uphill * 0.5) * dt);
    else this.speed = Math.max(target, this.speed - (stumbling || Math.abs(delta) > 2.2 ? A.decelHard : A.decel) * dt);
    this.longAccel = damp(this.longAccel, (this.speed - prevSpeed) / Math.max(dt, 1e-4), 10, dt);

    // ---------- Bewegung + Kollision ----------
    const g = this._g;
    const vx = sy * this.speed + this.slide.x, vz = cy * this.speed + this.slide.z;
    const n = Math.max(1, Math.ceil(Math.hypot(vx, vz) * dt / 0.12));
    const sdt = dt / n;
    let stepJolt = 0;
    for (let i = 0; i < n; i++) {
      const ox = this.pos.x, oz = this.pos.z, oy = this.pos.y;
      this.pos.x += vx * sdt; this.pos.z += vz * sdt;
      w.collideCapsule(this.pos, P.radius, P.stepUp + P.radius + 0.02, P.height - P.radius);
      const b = w.bounds; if (b) { this.pos.x = clamp(this.pos.x, b[0], b[2]); this.pos.z = clamp(this.pos.z, b[1], b[3]); }
      const hit = w.groundAt(this.pos.x, this.pos.z, oy + P.stepUp + 0.35, 400, g);
      if (this.grounded) {
        if (hit && hit.y <= oy + P.stepUp + 0.01 && hit.y >= oy - P.snapDown) {
          stepJolt += Math.abs(hit.y - oy) > 0.06 ? hit.y - oy : 0;
          this.pos.y = hit.y; this.normal.set(hit.nx, hit.ny, hit.nz);
        } else if (hit && hit.y > oy + P.stepUp) {
          this.pos.x = ox; this.pos.z = oz;                  // zu hoch (Kante/Wand ohne Kapselkontakt)
          this.speed *= 0.6;
        } else {
          this.grounded = false; this.vy = 0; this.airTime = 0;
          this.slide.x = vx; this.slide.z = vz; this.speed = 0;   // Schwung mitnehmen
        }
      }
    }

    // ---------- Luft ----------
    if (!this.grounded) {
      this.airTime += dt;
      // Rückwärtssalto: Clip-Zeit folgt dem Flug-Fortschritt
      if (this.flip) { this.flip.t += dt; this.flip.p = Math.min(1, this.flip.t / this.flip.dur); }
      // Sprungdüsen (Inventar): in der Luft noch einmal springen -> Zündung mit Schub nach vorn (nicht mitten im Salto)
      if (this.duesen && !this.flip && inp.jump && this.airJump > 0 && this.airTime > 0.12 && this.stamina > 0.05) {
        this.airJump--; this.stamina = Math.max(0, this.stamina - 0.05);
        this.vy = Math.max(this.vy * 0.25, 0) + P.jumpV * 1.0;
        const jy = Math.sin(this.yaw), jc = Math.cos(this.yaw);
        this.slide.x += jy * 0.9; this.slide.z += jc * 0.9;
        this.events.push({ type: 'duese' });
      }
      this.vy -= P.gravity * dt;
      this.pos.y += this.vy * dt;
      this.slide.multiplyScalar(Math.exp(-0.3 * dt));
      const hit = w.groundAt(this.pos.x, this.pos.z, this.pos.y + P.stepUp + 0.4, 400, g);
      if (hit && this.pos.y <= hit.y && this.vy <= 0) {
        const impact = -this.vy;
        this.pos.y = hit.y; this.grounded = true; this.vy = 0; this.normal.set(hit.nx, hit.ny, hit.nz);
        const hsL = Math.hypot(this.slide.x, this.slide.z);
        this.speed = hsL * 0.5;
        this.landT = 0; this.landAmt = clamp(impact / 7, 0.2, 1);
        // schnelle Landung (Flug nach dem Grappler): Schwung läuft über ~0,3 s aus (Abrollen/Auslaufen) statt hartem Stopp von 12 auf 4 m/s
        if (hsL > 6.5) { this.slide.multiplyScalar(0.5); this.carryT = 0.7; } else this.slide.set(0, 0, 0);
        this.flip = null;
        this.events.push({ type: 'land', impact });
        if (impact > 7.2) this.triggerStumble('fall');
        else if (impact > 3.2) { this.bal.vy += impact * 0.12; this.bal.vx += (this.rand() - 0.5) * impact * 0.16; }
      }
      if (this.pos.y < (w.minY ?? -100)) { this.events.push({ type: 'respawn' }); return; }
    } else {
      this.airJump = 1;                           // am Boden: Düsenzündung wieder bereit
      // Rutschen an Steilhängen
      const ny = this.normal.y;
      if (ny < P.slideStart) {
        const hx = this.normal.x, hz = this.normal.z, hl = Math.hypot(hx, hz) || 1;
        const k = (P.slideStart - ny) / P.slideStart;
        this.slide.x += (hx / hl) * P.slideAccel * (0.4 + k * 2) * dt; this.slide.z += (hz / hl) * P.slideAccel * (0.4 + k * 2) * dt;
        const along = (sy * hx + cy * hz) / hl;              // < 0: läuft bergauf
        if (along < 0) this.speed *= Math.exp(-4 * dt);
        this.sliding = true;
      } else {
        this.slide.multiplyScalar(Math.exp(-6 * dt));
        if (this.carryT > 0) this.carryT -= dt;
        this.sliding = !(this.carryT > 0) && this.slide.lengthSq() > 0.25;   // Auslauf-Schwung nach der Landung zählt nicht als Rutschen
      }
      // Sprung: kurz einfedern, dann kräftig ab (beim Laufen/Rutschen mit Schwung nach vorn).
      // Vor einem niedrigen Hindernis in Laufrichtung wird daraus das Übersteigen (Vault).
      const flipWunsch = this.flipOk && !this.careful && (inp.flip || (inp.jump && inp.back && !inp.forward && this.speed < 1.2));
      if ((inp.jump || flipWunsch) && !stumbling && this.stamina > 0.08 && this.recoverT <= 0 && this.jumpPrep < 0) {
        const vf = !flipWunsch && this.vaultOk && this.speed > 0.6 && !this.careful ? this.findVault() : null;
        if (vf) {
          const dur = clamp((vf.dist + 1.05) / Math.max(this.speed * 1.15, 2.2), 0.55, 0.85);
          this.vault = { t: 0, dur, from: this.pos.clone(), to: vf.land, apex: Math.max(vf.top - 0.30, this.pos.y + 0.25), yaw: this.yaw, speed: Math.max(this.speed, 2.0), p: 0 };
          this.slideT = -1; this.stamina = Math.max(0, this.stamina - 0.05);
          this.events.push({ type: 'vault', h: vf.top - this.pos.y });
        } else {
          this.jumpPrep = 0;
          // Taste T (oder S + Leertaste im Stand): aus dem Sprung wird ein Rückwärtssalto
          this.flipPending = flipWunsch;
        }
      }
      if (this.jumpPrep >= 0) {
        this.jumpPrep += dt;
        if (this.jumpPrep >= P.jumpPrep) {
          if (this.flipPending) {
            // Rückwärtssalto: Düsen geben extra Höhe, Drehung läuft im Clip (Dauer = Flugzeit)
            this.flipPending = false;
            this.grounded = false; this.vy = P.jumpV * 1.26; this.airTime = 0;
            this.slide.x -= sy * 0.7; this.slide.z -= cy * 0.7;      // leicht nach hinten
            this.speed = 0; this.slideT = -1; this.jumpPrep = -1;
            this.stamina = Math.max(0, this.stamina - 0.09);
            this.flip = { t: 0, dur: (2 * this.vy / P.gravity) * 0.97, p: 0 };
            this.events.push({ type: 'flip' });
          } else {
            const lauf = clamp(this.speed / 2.5, 0, 1), fw = this.speed + P.jumpRunBoost * lauf;
            this.grounded = false; this.vy = P.jumpV * (this.careful ? 0.8 : 1); this.airTime = 0;
            this.slide.x += sy * fw; this.slide.z += cy * fw; this.speed = 0; this.slideT = -1; this.jumpPrep = -1;
            this.stamina -= 0.06;
            this.events.push({ type: 'hop' });
          }
        }
      }
    }

    // gemessene Geschwindigkeit (gegen Wände laufen -> Tempo sinkt)
    const mdx = this.pos.x - this.prev.x, mdz = this.pos.z - this.prev.z;
    const moved = Math.hypot(mdx, mdz) / Math.max(dt, 1e-4);
    this.vel.set(mdx / Math.max(dt, 1e-4), (this.pos.y - this.prev.y) / Math.max(dt, 1e-4), mdz / Math.max(dt, 1e-4));
    if (this.grounded && moved < this.speed - 0.3) this.speed = Math.max(moved + 0.3, this.speed - 6 * dt);
    this.actualSpeed = damp(this.actualSpeed, this.grounded ? Math.min(moved, (this.admin ? PA : P).run * 1.3) : this.actualSpeed, 14, dt);
    // sichtbare Höhe: Stufen hoch weich, runter etwas schneller
    this.visualY = this.grounded ? damp(this.visualY, this.pos.y, this.pos.y > this.visualY ? 16 : 22, dt) : this.pos.y;
    if (Math.abs(this.visualY - this.pos.y) > 0.6) this.visualY = this.pos.y;

    // ---------- Ausdauer (im Admin-Modus abgeschaltet) ----------
    if (this.admin) this.stamina = 1;
    else if (this.running && this.actualSpeed > 2.2) this.stamina -= P.staminaRun * (1 + uphill * 2) * dt;
    else if (!stumbling) this.stamina += (this.actualSpeed < 0.2 ? P.staminaRegenStand : this.careful ? 0.14 : P.staminaRegenWalk) * dt * (this.stabilize ? 0.5 : 1);
    this.stamina = clamp(this.stamina, 0, 1);
    this.idleTime = this.actualSpeed < 0.08 && this.grounded && !stumbling ? this.idleTime + dt : 0;

    if (!this.grounded) this.jumpPrep = -1;
    if (this.grappler) this.grappler.afterMove(this, dt, inp);      // am Seil mit Füßen am Boden: Seil hält / Winde hebt ab
    this.hocke = damp(this.hocke, this.careful ? 1 : 0, 7, dt);
    this.updateBalance(dt, inp, stepJolt, stumbling);
  }

  // ---------- Gleichgewicht: zwei gedämpfte Federn (seitlich, vorn/hinten) mit Störungen ----------
  updateBalance(dt, inp, stepJolt, stumbling) {
    const b = this.bal, v = this.actualSpeed;
    if (this.admin) {                               // Admin-Modus: immer im Gleichgewicht
      b.x = damp(b.x, 0, 6, dt); b.y = damp(b.y, 0, 6, dt); b.vx = b.vy = 0; return;
    }
    if (stumbling || this.recoverT > 0) {          // während des Stolperns zurück zur Mitte
      b.x = damp(b.x, 0, 3, dt); b.y = damp(b.y, 0, 3, dt); b.vx = b.vy = 0; return;
    }
    if (!this.grounded) { b.vx *= Math.exp(-1 * dt); b.vy *= Math.exp(-1 * dt); b.x += b.vx * dt; b.y += b.vy * dt; return; }
    const load = 0.35 + v / P.walk * 0.65;          // schneller = empfindlicher
    // Rauschen (geglättet): Unebenheit + Tempo
    const a = Math.exp(-6 * dt);
    b.nx = b.nx * a + (this.rand() * 2 - 1) * (1 - a) * 3.2;
    b.ny = b.ny * a + (this.rand() * 2 - 1) * (1 - a) * 3.2;
    const roughAmp = this.rough * 34 * load * (this.careful ? 0.45 : 1) + (v > 3.2 ? 0.5 : 0);
    let fx = 0.4 * v * this.yawRate                // Fliehkraft in Kurven (kippt nach außen)
      + this.cross * 1.6 * load                     // Querneigung: Richtung Tal
      + b.nx * roughAmp;
    let fy = -this.longAccel * 0.16                 // bremsen -> nach vorn, anfahren -> nach hinten
      + Math.max(0, -this.grade) * v * 1.25         // bergab
      + b.ny * roughAmp * 0.7;
    if (this.sliding) { fx += b.nx * 6; fy += 2.2; }
    // Stufen geben einen kleinen Stoß
    if (stepJolt) { b.vy += -stepJolt * v * 1.6; b.vx += (this.rand() - 0.5) * Math.abs(stepJolt) * v * 2.4; }

    let K = this.careful ? 10 : clamp(10 - 1.55 * v, 3.2, 10);
    let C = 2 * 0.78 * Math.sqrt(K);
    // Korrektur: Q hält nach links (wirkt gegen Kippen nach links), E nach rechts; beide = stabilisieren
    const corr = 7.5;
    if (this.stabilize) { K *= 2.6; C *= 2.0; fx *= 0.45; fy *= 0.45; }
    else {
      if (inp.balL) fx += b.x < 0 ? corr * Math.min(1, -b.x * 3 + 0.35) : corr * 0.12;
      if (inp.balR) fx -= b.x > 0 ? corr * Math.min(1, b.x * 3 + 0.35) : corr * 0.12;
      if (inp.balL || inp.balR) fy -= b.y * 2.5;
    }
    // jenseits ~0.6 kippt es von selbst weiter (instabil)
    const U = 9;
    const ux = Math.abs(b.x) > 0.6 ? U * (Math.abs(b.x) - 0.6) * Math.sign(b.x) : 0;
    const uy = Math.abs(b.y) > 0.6 ? U * (Math.abs(b.y) - 0.6) * Math.sign(b.y) : 0;
    b.vx += (fx - K * b.x - C * b.vx + ux) * dt;
    b.vy += (fy - K * b.y - C * b.vy + uy) * dt;
    b.x += b.vx * dt; b.y += b.vy * dt;
    if (Math.abs(b.x) > 1 || Math.abs(b.y) > 1) this.triggerStumble('balance');
  }

  // für Animation/HUD
  get balanceMag() { return Math.max(Math.abs(this.bal.x), Math.abs(this.bal.y)); }
}
