// Alarm (2026-12-02): macht Lärm und Entdeckung zu einer Sache mit Folgen.
// Ein Pegel 0..3 steigt durch Lärm (Scan, Rennen, Düsen, Stampfer, Stolpern) und durch Drohnen, die den Spieler erfassen.
// Er sinkt wieder, wenn man eine Weile leise bleibt – schneller beim Schleichen oder Stillstehen.
//   Stufe 0 RUHIG       – Drohnen fliegen ihre Runden.
//   Stufe 1 AUFMERKSAM  – die nächste Drohne kommt nachsehen, alle sind etwas schneller.
//   Stufe 2 GESUCHT     – zwei Drohnen kommen, sie sehen weiter und erfassen schneller.
//   Stufe 3 RÄUMUNG     – alle in der Nähe kommen.
// Fang (jede Stufe): wird eine Drohne rot und hat den Spieler im Kegel, hält sie ihn fest. Er kann sich AL.fang Sekunden lang
// nicht bewegen und muss sie mit dem Grappler treffen (sie stürzt ab) – sonst wird er "geräumt" (Startpunkt, Alarm auf null).
// Die Folgen für die Drohnen stehen in drohnen.js (STUFE-Tabelle, horch()). main.js meldet Lärm über alarm.laerm(...).
import * as THREE from 'three';

export const AL = {
  scan: 0.5,            // ein Scan (F)
  rennen: 0.035,        // je Sekunde Rennen am Boden
  duese: 0.12,          // Düsenstoß, Schub, Salto, Wand-Absprung
  stampf: 0.3,          // Stampfer-Einschlag
  stolpern: 0.1,
  drohneRunter: 0.4,    // Drohne heruntergerissen
  erfasst: 1.0,         // Drohne funkt zum ersten Mal
  funk: 0.5,            // jeder weitere Funkspruch, solange sie den Spieler sieht
  ruhe: 10,             // so lange muss es still sein, bevor der Pegel sinkt (s)
  sinken: 0.03,         // Pegel je Sekunde
  sinkenLeise: 0.05,    // ... beim Schleichen oder Stillstehen
  fang: 3.0,            // so lange hat man festgehalten Zeit, die Drohne herunterzuholen (s)
  hyst: 0.3,            // Stufe fällt erst, wenn der Pegel so weit unter der Schwelle liegt
  horchPause: 2.5,      // frühestens so oft werden Drohnen zu einer Lärmquelle geschickt (s)
};
export const STUFEN = ['RUHIG', 'AUFMERKSAM', 'GESUCHT', 'RÄUMUNG'];

export class Alarm {
  constructor() {
    this.pegel = 0; this.stufe = 0; this.ruheT = 0; this.fangT = 0; this.horchT = 0;
    this.lautPos = new THREE.Vector3(); this.lautNeu = false; this.grund = '';
    this.faenger = null;        // Drohne, die den Spieler gerade festhält
    this.events = [];
    this.aktiv = true;
  }

  // Lärm melden: betrag in Stufen (1 = eine ganze Stufe), pos = wo es zu hören war
  laerm(betrag, pos, grund = '') {
    if (!this.aktiv || betrag <= 0) return;
    this.pegel = Math.min(3, this.pegel + betrag);
    this.ruheT = 0; this.grund = grund;
    if (pos) { this.lautPos.copy(pos); this.lautNeu = true; }
  }

  reset() { this.pegel = 0; this.stufe = 0; this.ruheT = 0; this.fangT = 0; this.lautNeu = false; if (this.faenger) this.faenger.haelt = false; this.faenger = null; }

  update(dt, player, drohnen) {
    if (!this.aktiv) return;
    // Rennen ist laut (im Admin-Modus nicht: der ist zum Testen da und läuft 14 m/s)
    if (player.running && player.grounded && !player.admin && player.actualSpeed > 3) this.laerm(AL.rennen * dt, player.pos, 'rennen');

    let gesehen = false, imKegel = false;
    if (drohnen && drohnen.aktiv) for (const d of drohnen.list) {
      if (d.state === 'erfassen' || d.state === 'alarm' || (d.state === 'suchen' && d.horch)) gesehen = true;     // solange gesucht wird, sinkt nichts
      if (d.state === 'alarm' && d.sieht) imKegel = true;
    }
    // Abklingen
    this.ruheT += dt;
    if (!gesehen && this.ruheT > AL.ruhe && this.pegel > 0) {
      const leise = player.careful || player.actualSpeed < 0.3;
      this.pegel = Math.max(0, this.pegel - (leise ? AL.sinkenLeise : AL.sinken) * dt);
    }
    // Stufenwechsel
    // (hoch sofort an der Schwelle, runter erst ein Stück darunter – sonst flackert die Stufe)
    let neu = Math.min(3, Math.floor(this.pegel + 1e-6));
    if (neu < this.stufe && this.pegel > this.stufe - AL.hyst) neu = this.stufe;
    if (neu !== this.stufe) { this.events.push({ type: 'stufe', von: this.stufe, stufe: neu }); this.stufe = neu; }
    // Drohnen zur Lärmquelle schicken
    this.horchT -= dt;
    if (this.lautNeu && this.stufe >= 1 && this.horchT <= 0 && drohnen) {
      drohnen.horch(this.lautPos, this.stufe >= 3 ? 99 : this.stufe);
      this.horchT = AL.horchPause;
    }
    this.lautNeu = false;
    if (drohnen) drohnen.stufe = this.stufe;
    // Fang: hat eine Drohne den Spieler rot im Kegel, hält sie ihn fest (main.js sperrt die Bewegung). Er hat AL.fang Sekunden,
    // sie mit dem Grappler herunterzuholen – sonst wird er geräumt.
    if (!this.faenger && drohnen && drohnen.aktiv && !player.admin) {
      const d = drohnen.list.find((x) => x.state === 'alarm' && x.sieht);
      if (d) { this.faenger = d; d.haelt = true; this.fangT = 0; this.events.push({ type: 'fang' }); }
    }
    if (this.faenger) {
      const d = this.faenger;
      if (d.state !== 'alarm') { d.haelt = false; this.faenger = null; this.fangT = 0; this.events.push({ type: 'befreit', abgeschossen: d.state === 'absturz' || d.state === 'aus' }); }
      else { this.fangT += dt; if (this.fangT >= AL.fang) { d.haelt = false; this.faenger = null; this.fangT = 0; this.events.push({ type: 'geraeumt' }); } }
    }
  }

  // für das HUD
  get anzeige() { return { pegel: this.pegel, stufe: this.stufe, fang: this.faenger ? this.fangT / AL.fang : 0, rest: this.faenger ? Math.max(0, AL.fang - this.fangT) : 0, sinkt: this.ruheT > AL.ruhe && this.pegel > 0 }; }
}
