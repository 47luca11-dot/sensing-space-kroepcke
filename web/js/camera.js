// Über-die-Schulter-Kamera: träge Verfolgung, Maus-Orbit, Zoom, Kollision mit der Stadt (mehrere Strahlen).
import * as THREE from 'three';

const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const damp = (a, b, k, dt) => a + (b - a) * (1 - Math.exp(-k * dt));

export class CameraRig {
  constructor(camera, world) {
    this.camera = camera; this.world = world;
    this.yaw = 0; this.pitch = 0.2;          // pitch > 0: Kamera oberhalb, blickt leicht nach unten
    this.dist = 3.1; this.cur = 3.1; this.side = 1; this.sideS = 1;
    this.sens = 0.0021;
    this.follow = new THREE.Vector3(); this.pivot = new THREE.Vector3();
    this.shake = 0; this.t = 0; this.fov = 58;
    this._dir = new THREE.Vector3(); this._o = new THREE.Vector3(); this._r = new THREE.Vector3(); this._u = new THREE.Vector3();
    this._head = new THREE.Vector3(); this._g = {};
    // Ego-Perspektive (z. B. im Kiosk): firstPerson = Ziel, fpS = weicher Übergang 0..1 (Figur ab fpS > 0.5 ausblenden)
    this.firstPerson = false; this.fpS = 0; this.eyeH = 1.65; this._eye = new THREE.Vector3();
  }
  snap(p, playerYaw) {
    this.follow.set(p.x, p.y + 1.62, p.z);
    this.yaw = playerYaw + Math.PI; this.cur = this.dist;
  }
  update(dt, look, player) {
    const cam = this.camera, w = this.world;
    this.t += dt;
    this.yaw -= look.dx * this.sens;
    this.fpS = damp(this.fpS, this.firstPerson ? 1 : 0, 4.5, dt);
    if (Math.abs(this.fpS - (this.firstPerson ? 1 : 0)) < 1e-3) this.fpS = this.firstPerson ? 1 : 0;
    const fp = this.fpS * this.fpS * (3 - 2 * this.fpS);
    // Grappler: Zielen = Schulterzoom, am Seil = weiter weg, straffer folgen, Tempo-FOV, leichtes Mitneigen
    const gr = player.grapple, gAiming = !!(gr && gr.aiming), gFly = !!(gr && player.mode === 'grapple');
    this.gAim = damp(this.gAim || 0, gAiming ? 1 : 0, 9, dt); this.gAir = damp(this.gAir || 0, gFly ? 1 : 0, gFly ? 4 : 1.6, dt);
    const gSpd = gr ? gr.speed : 0;
    // Ego: freier nach oben/unten schauen (pitch < 0 = Blick nach oben)
    this.pitch = clamp(this.pitch + look.dy * this.sens, -0.55 - 0.75 * fp - 0.5 * Math.max(this.gAim, this.gAir), 1.15 + 0.15 * fp);
    if (look.wheel) this.dist = clamp(this.dist * (1 + look.wheel * 0.0012), 1.3, 7.5);
    this.sideS = damp(this.sideS, this.side, 6, dt);

    // Ziel: Kopfhöhe über dem (geglätteten) Spieler, etwas Vorausschau in Laufrichtung
    const p = player.pos, vy = player.visualY;
    const ahead = 0.12 - 0.08 * this.gAir;
    // geduckt/rutschend tiefer, in Deckung um die Kante versetzt (player.camOff)
    const cOff = player.camOff || { x: 0, y: 0, z: 0 }, tief = (player.hocke || 0) * 0.42 + (player.slideT >= 0 ? 0.55 : 0);
    const tx = p.x + player.vel.x * ahead + cOff.x, tz = p.z + player.vel.z * ahead + cOff.z, ty = vy + 1.62 - tief + cOff.y;
    // beim Hochziehen an der Kante weich folgen (kein Mitspringen), sonst am Seil straff
    this.gLedge = damp(this.gLedge || 0, gr && gr.state === 'ledge' ? 1 : 0, 3, dt);
    const kH = (7.5 + 9 * this.gAir) * (1 - 0.55 * this.gLedge), kV = (5 + 10 * this.gAir) * (1 - 0.7 * this.gLedge);
    this.follow.x = damp(this.follow.x, tx, kH, dt);
    this.follow.z = damp(this.follow.z, tz, kH, dt);
    this.follow.y = damp(this.follow.y, ty, kV, dt);

    // Schulterversatz (rechts, leicht über der Schulter), gegen Wände gekürzt
    const sy = Math.sin(this.yaw), cy = Math.cos(this.yaw);
    const right = this._r.set(cy, 0, -sy);
    const head = this._head.copy(this.follow);
    const off = (0.52 + 0.14 * this.gAim) * this.sideS;
    const dirS = this._o.copy(right).multiplyScalar(Math.sign(off) || 1);
    const sideFree = w.raycast(head, dirS, Math.abs(off) + 0.25);
    const offLen = Math.min(Math.abs(off), Math.max(0, sideFree - 0.25));
    this.pivot.copy(head).addScaledVector(dirS, offLen); this.pivot.y += 0.12;

    // Kamerarichtung und Kollision (5 Strahlen ~ Kugel mit 0.2 m Radius)
    const cp = Math.cos(this.pitch), dir = this._dir.set(sy * cp, Math.sin(this.pitch), cy * cp);
    const up = this._u.crossVectors(dir, right).normalize();
    const dEff = this.dist * (1 - 0.4 * this.gAim) + this.gAir * (0.9 + clamp(gSpd / 25, 0, 1) * 1.6);
    let allowed = dEff;
    const offs = [[0, 0], [0.2, 0], [-0.2, 0], [0, 0.16], [0, -0.16]];
    for (const [a, b] of offs) {
      this._o.copy(this.pivot).addScaledVector(right, a).addScaledVector(up, b);
      const d = w.raycast(this._o, dir, dEff + 0.3);
      if (d < Infinity) allowed = Math.min(allowed, d - 0.28);
    }
    allowed = Math.max(0.35, allowed);
    this.cur = allowed < this.cur ? allowed : damp(this.cur, allowed, 2.5, dt);
    cam.position.copy(this.pivot).addScaledVector(dir, this.cur);
    // nicht unter das Gelände
    const g = w.groundAt(cam.position.x, cam.position.z, cam.position.y + 0.05, 6, this._g);   // nur Flächen unter der Kamera
    if (g && cam.position.y < g.y + 0.3) cam.position.y = g.y + 0.3;

    // leichte Kamera-Erschütterung (Stolpern/Landung) und Gehbewegung
    this.shake *= Math.exp(-4 * dt);
    const s = this.shake * 0.05, bob = Math.min(1, player.actualSpeed / 4.5) * 0.012;
    if (fp > 0) {
      // Augenpunkt: direkt über dem Spieler (ohne Vorausschau/Schulter), Höhe weich wie follow.y
      const eye = this._eye.set(p.x + cOff.x, this.follow.y - 1.62 + this.eyeH, p.z + cOff.z);
      cam.position.lerp(eye, fp);
    }
    cam.position.x += Math.sin(this.t * 37) * s; cam.position.y += Math.sin(this.t * 43) * s + Math.sin(this.t * 9.5) * bob;
    this._o.copy(cam.position).sub(dir);
    cam.lookAt(this._o);
    // Mitneigen am Seil aus der Querbeschleunigung
    if (gr && this.gAir > 0.01) {
      const pv = this._pv || (this._pv = gr.vel.clone()); const ax = (gr.vel.x - pv.x) / Math.max(dt, 1e-3), az = (gr.vel.z - pv.z) / Math.max(dt, 1e-3); pv.copy(gr.vel);
      this.roll = damp(this.roll || 0, clamp(-(ax * right.x + az * right.z) * 0.006, -0.09, 0.09) * this.gAir, 3, dt);
    } else { this.roll = damp(this.roll || 0, 0, 3, dt); if (this._pv) this._pv = null; }
    if (Math.abs(this.roll) > 1e-4) cam.rotateZ(this.roll);

    // Sichtfeld weitet sich beim Laufen leicht
    const fov = this.fov + clamp((player.actualSpeed - 1.5) / 3, 0, 1) * 6 * (1 - this.gAir) + clamp((gSpd - 5) / 22, 0, 1) * 13 * this.gAir - 9 * this.gAim;
    if (Math.abs(cam.fov - fov) > 0.01) { cam.fov = damp(cam.fov, fov, 3, dt); cam.updateProjectionMatrix(); }
    cam.updateMatrixWorld();
  }
}
