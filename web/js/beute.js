// Beute + Rucksack (2026-12-03): Gegenstände liegen in der Stadt, werden mit E aufgehoben und machen schwer.
//   E  = aufheben (wenn etwas in Reichweite liegt)      B = letzten Gegenstand ablegen (Ballast abwerfen)
// rucksack.last (0..1 = Gewicht / BEUTE.maxKg) geht an player.last: langsamer, kürzere Sprünge, wackliger, Ausdauer leert schneller
// (Stellen in player.js mit "this.last"). Bei einer Räumung bleibt alles dort liegen, wo man erwischt wurde (allesAblegen).
// Bisher nur für die laufende Sitzung – nichts wird gespeichert.
import * as THREE from 'three';

export const BEUTE = {
  maxKg: 20,            // mehr passt nicht in den Rucksack
  reichweite: 1.7,      // Aufheben aus dieser Entfernung (m)
  sicht: 60,            // darüber nicht zeichnen (m)
};
export const ARTEN = {
  saatgut:   { name: 'SAATGUT',   kg: 1.5, farbe: 0x9be36a, groesse: [0.22, 0.14, 0.16] },
  konserven: { name: 'KONSERVEN', kg: 3.0, farbe: 0xffc266, groesse: [0.26, 0.2, 0.26] },
  kabel:     { name: 'KABEL',     kg: 2.0, farbe: 0x7fd4ff, groesse: [0.28, 0.1, 0.28] },
  akku:      { name: 'AKKUZELLE', kg: 4.5, farbe: 0xff8a5c, groesse: [0.2, 0.3, 0.14] },
};
// Fundorte: [Art, x, z, y]  (y = null -> Straßenboden wird gesucht). Kiosk-Boden = gottfried_innen.json "boden".
export const FUNDORTE = [
  // am Kröpcke rund um den Startpunkt: die Ware für den ersten Auftrag (3 Saatgut + 3 Konserven) und etwas Beifang
  ['saatgut', 3.5, 9.5, null], ['saatgut', -2.5, 12.5, null], ['saatgut', 7.5, 6.0, null],
  ['konserven', -4.5, 10.5, null], ['konserven', 1.0, 13.0, null], ['konserven', 5.0, 12.0, null],
  ['kabel', 6.5, 3.0, null], ['akku', -6.0, 2.5, null],
];

// Ablagekreis auf dem Tresen in Gottfrieds Kiosk (Platz im Scan angesehen: vorn auf der Holzplatte).
// Alles hier schreibt Tiefe (deckende Materialien): die Kiosk-Splats werden danach gezeichnet und würden Durchsichtiges übermalen.
export const TRESEN = { x: -441.9, y: -0.82, z: 352.1, r: 0.34, reichweite: 2.1 };

const fmtKg = (kg) => kg.toFixed(1).replace('.', ',') + ' KG';

export class Beute {
  constructor({ scene, world, hud }) {
    Object.assign(this, { scene, world, hud });
    this.liegt = [];            // Gegenstände in der Welt: { art, pos, g, mat, glow, phase }
    this.rucksack = [];         // getragene Arten (Reihenfolge = Aufheb-Reihenfolge)
    this.kg = 0; this.nah = null; this.T = 0;
    this.events = [];
    this._geo = {}; this._glow = null;
    this.amTresen = false; this.aufTresen = []; this.fx = [];
  }

  // Kreis auf dem Tresen: zwei Ringe (innen pulsierend) + vier Eckmarken
  _tresenBauen() {
    const g = new THREE.Group(); g.name = 'Tresen_Ablage'; g.position.set(TRESEN.x, TRESEN.y, TRESEN.z);
    const mat = () => new THREE.MeshBasicMaterial({ color: 0xffe08a, side: THREE.DoubleSide, toneMapped: false });
    const aussen = new THREE.Mesh(new THREE.RingGeometry(TRESEN.r - 0.035, TRESEN.r, 64), mat());
    const innen = new THREE.Mesh(new THREE.RingGeometry(TRESEN.r * 0.5 - 0.012, TRESEN.r * 0.5, 48), mat());
    aussen.rotation.x = innen.rotation.x = -Math.PI / 2; innen.position.y = 0.004;
    g.add(aussen, innen);
    for (let i = 0; i < 4; i++) {
      const m = new THREE.Mesh(new THREE.BoxGeometry(0.1, 0.012, 0.03), mat());
      const a = i * Math.PI / 2 + Math.PI / 4; m.position.set(Math.cos(a) * (TRESEN.r + 0.09), 0, Math.sin(a) * (TRESEN.r + 0.09)); m.rotation.y = -a; g.add(m);
    }
    this.scene.add(g);
    this.tresen = { g, aussen, innen };
  }

  // B am Tresen: letzten Gegenstand in den Kreis legen -> Art oder null. Er bleibt dort sichtbar liegen (nicht mehr aufhebbar).
  aufDenTresen() {
    const art = this.rucksack.pop(); if (!art) return null;
    this.kg = Math.max(0, this.kg - ARTEN[art].kg); if (!this.rucksack.length) this.kg = 0;
    const A = ARTEN[art], n = this.aufTresen.length, a = n * 2.4, r = n === 0 ? 0 : 0.1 + 0.05 * (n % 3), lage = Math.floor(n / 6);
    const m = new THREE.Mesh(this._geo[art] || (this._geo[art] = new THREE.BoxGeometry(...A.groesse)), new THREE.MeshBasicMaterial({ color: new THREE.Color(A.farbe).multiplyScalar(1.5) }));
    const ziel = new THREE.Vector3(TRESEN.x + Math.cos(a) * r, TRESEN.y + A.groesse[1] / 2 + 0.01 + lage * 0.2, TRESEN.z + Math.sin(a) * r);
    m.position.copy(ziel).setY(ziel.y + 0.5); m.rotation.y = a * 0.7; this.scene.add(m);
    this.aufTresen.push(m);
    this.fx.push({ art: 'fall', m, y: ziel.y, t: 0 });
    this.ring(A.farbe, 0.9, 0.55);
    this.events.push({ type: 'tresen', art, n: n + 1 });
    return art;
  }
  // aufsteigender, sich weitender Ring über dem Kreis
  ring(farbe, groesse = 1, dauer = 0.6, verz = 0, hoch = 0.35) {
    const m = new THREE.Mesh(new THREE.TorusGeometry(TRESEN.r, 0.012, 6, 64), new THREE.MeshBasicMaterial({ color: farbe, toneMapped: false }));
    m.rotation.x = Math.PI / 2; m.position.set(TRESEN.x, TRESEN.y + 0.02, TRESEN.z); m.visible = false; this.scene.add(m);
    this.fx.push({ art: 'ring', m, t: -verz, dauer, groesse, hoch });
  }
  // Auftrag erfüllt: Ringe steigen auf, Funken (kleine Würfel) sprühen aus dem Kreis, die Kisten hüpfen
  feier() {
    for (let i = 0; i < 6; i++) this.ring(i % 2 ? 0x9be36a : 0xffe08a, 2.2 + i * 0.5, 1.5, i * 0.14, 1.1 + i * 0.12);
    const geo = this._funkeGeo || (this._funkeGeo = new THREE.BoxGeometry(0.035, 0.035, 0.035));
    const farben = [0x9be36a, 0xffe08a, 0xffffff, 0x7fd4ff, 0xffc266];
    for (let i = 0; i < 90; i++) {
      const m = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ color: farben[i % farben.length], toneMapped: false }));
      const a = Math.random() * 6.283, s = 0.5 + Math.random() * 1.5;
      m.position.set(TRESEN.x + Math.cos(a) * 0.1, TRESEN.y + 0.08, TRESEN.z + Math.sin(a) * 0.1); m.visible = false; this.scene.add(m);
      this.fx.push({ art: 'funke', m, t: -Math.random() * 0.7, dauer: 1.5 + Math.random() * 0.9, vx: Math.cos(a) * s, vz: Math.sin(a) * s, vy: 2.4 + Math.random() * 2.2, dreh: (Math.random() - 0.5) * 14 });
    }
    this.aufTresen.forEach((m, i) => this.fx.push({ art: 'huepf', m, y: m.position.y, t: -i * 0.07 }));
    this.feierT = 2.6;
  }
  _fxUpdate(dt) {
    for (let i = this.fx.length - 1; i >= 0; i--) {
      const f = this.fx[i]; f.t += dt; if (f.t < 0) continue;
      let fertig = false;
      if (f.art === 'fall') { const k = Math.min(1, f.t / 0.22); f.m.position.y = f.y + 0.5 * (1 - k) * (1 - k) + (k >= 1 ? 0 : 0); fertig = k >= 1; if (fertig) f.m.position.y = f.y; }
      else if (f.art === 'ring') { const k = f.t / f.dauer, e = 1 - (1 - k) * (1 - k); f.m.visible = true; f.m.scale.setScalar(1 + e * (f.groesse - 1)); f.m.position.y = TRESEN.y + 0.02 + e * f.hoch; f.m.scale.z = Math.max(0.05, 1 - k); fertig = k >= 1; }
      else if (f.art === 'funke') { f.m.visible = true; f.vy -= 5.5 * dt; f.m.position.x += f.vx * dt; f.m.position.y += f.vy * dt; f.m.position.z += f.vz * dt; f.m.rotation.x += f.dreh * dt; f.m.rotation.y += f.dreh * 0.7 * dt; const k = f.t / f.dauer; f.m.scale.setScalar(Math.max(0.01, 1 - k * k)); fertig = k >= 1 || f.m.position.y < TRESEN.y - 0.9; }
      else if (f.art === 'huepf') { const k = f.t / 0.5; f.m.position.y = f.y + Math.sin(Math.min(1, k) * Math.PI) * 0.22; f.m.rotation.y += dt * 9 * (1 - Math.min(1, k)); fertig = k >= 1; if (fertig) f.m.position.y = f.y; }
      if (fertig) { if (f.art === 'ring' || f.art === 'funke') { this.scene.remove(f.m); f.m.material.dispose(); if (f.art === 'ring') f.m.geometry.dispose(); } this.fx.splice(i, 1); }
    }
  }

  load() {
    for (const [art, x, z, y] of FUNDORTE) this.legen(art, x, y ?? this._boden(x, z), z);
    this._tresenBauen();
    return this;
  }

  get last() { return Math.min(1, this.kg / BEUTE.maxKg); }
  zaehlen() { const n = {}; for (const a of this.rucksack) n[a] = (n[a] || 0) + 1; return n; }

  _boden(x, z, yFrom = null) {
    const hf = this.world.heightAt ? this.world.heightAt(x, z) ?? 0 : 0;
    const h = this.world.groundAt(x, z, yFrom ?? hf + 2, 12, {});
    return h ? h.y : hf;
  }

  // Gegenstand in die Welt legen
  legen(art, x, y, z) {
    const A = ARTEN[art]; if (!A) return null;
    const geo = this._geo[art] || (this._geo[art] = new THREE.BoxGeometry(...A.groesse));
    const mat = new THREE.MeshBasicMaterial({ color: new THREE.Color(A.farbe).multiplyScalar(1.6), toneMapped: true });
    const kiste = new THREE.Mesh(geo, mat);
    const kante = new THREE.LineSegments(new THREE.EdgesGeometry(geo), new THREE.LineBasicMaterial({ color: 0x10141a }));
    const glow = new THREE.Sprite(new THREE.SpriteMaterial({ color: A.farbe, map: this._glowTex(), transparent: true, opacity: 0.55, depthWrite: false, blending: THREE.AdditiveBlending, fog: false }));
    glow.scale.setScalar(0.9);
    const g = new THREE.Group(); g.name = 'Beute_' + art; g.add(kiste, kante, glow);
    g.position.set(x, y + A.groesse[1] / 2 + 0.12, z);
    this.scene.add(g);
    const it = { art, pos: new THREE.Vector3(x, y, z), g, glow, phase: (x * 7.3 + z * 3.1) % 6.28, y0: g.position.y };
    this.liegt.push(it);
    return it;
  }

  _weg(it) {
    this.scene.remove(it.g);
    it.g.traverse((o) => { if (o.material) o.material.dispose(); if (o.isLineSegments) o.geometry.dispose(); });
    this.liegt.splice(this.liegt.indexOf(it), 1);
  }

  // E: nächsten Gegenstand in Reichweite aufheben
  nimm() {
    const it = this.nah; if (!it) return false;
    const A = ARTEN[it.art];
    if (this.kg + A.kg > BEUTE.maxKg + 1e-6) { this.events.push({ type: 'voll', art: it.art }); return false; }
    this._weg(it); this.rucksack.push(it.art); this.kg += A.kg; this.nah = null;
    this.events.push({ type: 'genommen', art: it.art });
    return true;
  }

  // B: letzten Gegenstand vor die Füße legen
  ablegen(player, streu = 0.55) {
    const art = this.rucksack.pop(); if (!art) return false;
    this.kg = Math.max(0, this.kg - ARTEN[art].kg); if (!this.rucksack.length) this.kg = 0;
    const w = player.yaw + (this.rucksack.length % 5 - 2) * 0.7;
    const x = player.pos.x - Math.sin(w) * streu, z = player.pos.z - Math.cos(w) * streu;      // hinter die Figur
    this.legen(art, x, this._boden(x, z, player.pos.y + 1), z);
    this.events.push({ type: 'abgelegt', art });
    return true;
  }
  // Räumung: alles bleibt an Ort und Stelle liegen -> Anzahl
  allesAblegen(player) { let n = 0; while (this.rucksack.length) { this.ablegen(player, 0.5 + 0.25 * (n % 3)); n++; } this.events.length = 0; return n; }

  update(dt, player, camera) {
    this.T += dt;
    let nah = null, nd = BEUTE.reichweite;
    for (const it of this.liegt) {
      const dx = it.pos.x - player.pos.x, dz = it.pos.z - player.pos.z, dy = it.pos.y - player.pos.y, d = Math.hypot(dx, dz);
      const sichtbar = d < BEUTE.sicht; it.g.visible = sichtbar; if (!sichtbar) continue;
      it.g.rotation.y = this.T * 0.8 + it.phase;
      it.g.position.y = it.y0 + Math.sin(this.T * 1.7 + it.phase) * 0.04;
      if (d < nd && Math.abs(dy) < 1.6) { nd = d; nah = it; }
      it.glow.material.opacity = 0.4 + 0.15 * Math.sin(this.T * 2.4 + it.phase);
    }
    if (this.nah && this.nah !== nah) this.nah.glow.scale.setScalar(0.9);
    if (nah) nah.glow.scale.setScalar(1.5);
    this.nah = nah;
    // Tresen: Kreis pulsiert (kräftiger, wenn man mit Beute davorsteht), Effekte
    const tx = TRESEN.x - player.pos.x, tz = TRESEN.z - player.pos.z;
    this.amTresen = Math.hypot(tx, tz) < TRESEN.reichweite && Math.abs(player.pos.y - (TRESEN.y - 1.06)) < 1.2;
    if (this.tresen) {
      const bereit = this.amTresen && this.rucksack.length > 0, p = 0.5 + 0.5 * Math.sin(this.T * (bereit ? 6 : 2.2));
      this.feierT = Math.max(0, (this.feierT || 0) - dt);
      const farbe = this.feierT > 0 ? 0x9be36a : 0xffe08a;
      this.tresen.aussen.material.color.set(farbe).multiplyScalar(0.75 + 0.5 * p);
      this.tresen.innen.material.color.set(farbe).multiplyScalar(0.6 + 0.7 * (1 - p));
      this.tresen.innen.scale.setScalar(0.85 + 0.3 * p);
      this.tresen.g.rotation.y = this.T * 0.25;
    }
    this._fxUpdate(dt);
    // Hinweis + Rucksack-Anzeige
    let hinweis = '';
    if (nah) { const A = ARTEN[nah.art]; hinweis = this.kg + A.kg > BEUTE.maxKg + 1e-6 ? A.name + ' · RUCKSACK VOLL' : 'E · ' + A.name + ' AUFHEBEN · ' + fmtKg(A.kg); }
    if (this.amTresen && this.rucksack.length) hinweis = 'B · ' + ARTEN[this.rucksack[this.rucksack.length - 1]].name + ' AUF DEN TRESEN LEGEN';
    this.hud.beute({ hinweis, kg: this.kg, max: BEUTE.maxKg, n: this.rucksack.length, last: this.last });
  }

  _glowTex() {
    if (this._glow) return this._glow;
    const c = document.createElement('canvas'); c.width = c.height = 64; const x = c.getContext('2d');
    const g = x.createRadialGradient(32, 32, 0, 32, 32, 32); g.addColorStop(0, 'rgba(255,255,255,1)'); g.addColorStop(0.3, 'rgba(255,255,255,0.35)'); g.addColorStop(1, 'rgba(255,255,255,0)');
    x.fillStyle = g; x.fillRect(0, 0, 64, 64);
    return (this._glow = new THREE.CanvasTexture(c));
  }
  info() { return { kg: this.kg, last: +this.last.toFixed(2), rucksack: [...this.rucksack], liegt: this.liegt.length, nah: this.nah ? this.nah.art : null }; }
}
export { fmtKg };
