// Auftrag + Abgabe (2026-12-03): schließt den Kreislauf  Auftrag -> hin -> einsammeln -> zurück -> abgeben.
// Abgegeben wird an jedem U-Bahn-Abgang (unten an der Treppe, dort wo auch "Wohin willst du?" erscheint): von dort geht
// die Beute "ins Rauschen" (das Dorf selbst gibt es noch nicht). main.js ruft abgeben(), sobald karte.update eine Zone meldet.
// Bei Alarmstufe 3 ist der Abgang gesperrt – erst die Drohnen abschütteln.
// Bisher nur für die laufende Sitzung – nichts wird gespeichert (wie die Beute).
import { ARTEN, TRESEN } from './beute.js';

export const AUFTRAEGE = [
  {
    id: 'gottfried', titel: 'GOTTFRIEDS KELLER',
    text: 'Saatgut und Konserven am Kröpcke einsammeln und zu Gottfried auf den Tresen bringen.',
    braucht: { saatgut: 3, konserven: 3 },
    ort: { name: 'GOTTFRIEDS FEINKIOSK', x: -439.4, z: 352.7 },
  },
];

export class Auftrag {
  constructor({ hud }) {
    this.hud = hud;
    this.nr = 0; this.stand = {}; this.vorrat = 0; this.fertig = false;
    this.ziel = null;           // { name, x, z } – wohin die Zielmarke zeigt
    this.events = [];
  }
  get a() { return AUFTRAEGE[this.nr] || null; }

  // offene Menge je Art, wenn man den Rucksack mitzählt
  _offen(trag) { const o = {}; if (this.a) for (const k in this.a.braucht) o[k] = Math.max(0, this.a.braucht[k] - (this.stand[k] || 0) - (trag[k] || 0)); return o; }

  // an einem U-Bahn-Abgang: alles aus dem Rucksack abgeben -> { n, gezaehlt } oder null (nichts dabei / gesperrt)
  abgeben(beute, gesperrt = false) {
    if (!beute || !beute.rucksack.length) return null;
    if (gesperrt) { this.events.push({ type: 'gesperrt' }); return null; }
    let gez = 0, n = 0;
    for (const art of beute.rucksack) {
      n++;
      const soll = this.a && !this.fertig ? this.a.braucht[art] : 0;
      if (soll && (this.stand[art] || 0) < soll) { this.stand[art] = (this.stand[art] || 0) + 1; gez++; } else this.vorrat++;
    }
    beute.rucksack.length = 0; beute.kg = 0;
    this.events.push({ type: 'abgegeben', n, gezaehlt: gez });
    if (this.a && !this.fertig && Object.keys(this.a.braucht).every((k) => (this.stand[k] || 0) >= this.a.braucht[k])) {
      this.fertig = true; this.events.push({ type: 'erfuellt', titel: this.a.titel });
    }
    return { n, gezaehlt: gez };
  }

  // ein einzelner Gegenstand wurde auf den Tresen im Kiosk gelegt
  zaehle(art) {
    const soll = this.a && !this.fertig ? this.a.braucht[art] : 0;
    if (soll && (this.stand[art] || 0) < soll) this.stand[art] = (this.stand[art] || 0) + 1; else this.vorrat++;
    if (this.a && !this.fertig && Object.keys(this.a.braucht).every((k) => (this.stand[k] || 0) >= this.a.braucht[k])) {
      this.fertig = true; this.events.push({ type: 'erfuellt', titel: this.a.titel, tresen: true });
    }
  }

  update(dt, player, beute, karte, camYaw) {
    const a = this.a; if (!a) return;
    const trag = beute ? beute.zaehlen() : {};
    const offen = this._offen(trag), holen = !this.fertig && Object.values(offen).some((v) => v > 0);
    const hatWas = beute && beute.rucksack.length > 0;
    // Ziel: erst der Fundort, mit vollem Soll (oder nach dem Auftrag mit Beute) der nächste U-Bahn-Abgang
    let ziel = null;
    if (holen) {
      // nächste noch fehlende Ware, die irgendwo liegt (sonst der im Auftrag genannte Ort)
      let bd = Infinity;
      if (beute) for (const it of beute.liegt) {
        if (!(offen[it.art] > 0)) continue;
        const d = Math.hypot(it.pos.x - player.pos.x, it.pos.z - player.pos.z);
        if (d < bd) { bd = d; ziel = { name: ARTEN[it.art].name + ' · MIT E AUFHEBEN', x: it.pos.x, z: it.pos.z }; }
      }
      if (!ziel) ziel = a.ort;
    }
    else if (hatWas && !this.fertig) ziel = { name: 'TRESEN IM KIOSK · MIT B ABLEGEN', x: TRESEN.x, z: TRESEN.z };
    else if (hatWas && karte && karte.ready) {
      let bd = Infinity;
      for (const e of karte.stat.eingaenge) {
        if (e.menue === false) continue;
        const d = Math.hypot(e.top[0] - player.pos.x, e.top[1] - player.pos.z);
        if (d < bd) { bd = d; ziel = { name: 'U-BAHN ' + e.station.toUpperCase() + ' · ABGEBEN', x: e.top[0], z: e.top[1] }; }
      }
    }
    this.ziel = ziel;
    const zeilen = Object.keys(a.braucht).map((k) => ({ name: ARTEN[k].name, hat: this.stand[k] || 0, soll: a.braucht[k], trag: Math.min(trag[k] || 0, a.braucht[k] - (this.stand[k] || 0)) }));
    let dist = null, winkel = null;
    if (ziel) {
      const dx = ziel.x - player.pos.x, dz = ziel.z - player.pos.z;
      dist = Math.hypot(dx, dz);
      winkel = Math.atan2(dx, -dz) * 180 / Math.PI;      // Kompasswinkel zum Ziel (0 = Nord = -Z, 90 = Ost)
    }
    this.hud.auftrag({ titel: a.titel, zeilen, fertig: this.fertig, vorrat: this.vorrat, ziel: ziel ? ziel.name : '', dist, winkel });
  }
  info() { return { stand: { ...this.stand }, vorrat: this.vorrat, fertig: this.fertig, ziel: this.ziel ? this.ziel.name : null }; }
}
