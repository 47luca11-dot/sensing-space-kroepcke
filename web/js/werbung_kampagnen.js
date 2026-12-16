// Werbe-Kampagnen der Medienfassaden am Kröpcke (2026-12-15) – Bildinhalte für js/werbung.js.
// Konzern: HALCYON (fiktiv). Produkt: das AR-Headset aus assets/brille/ar_brille.glb, vermarktet als "HALCYON · REALITY 2.0".
// Jede Kampagne hat zwei Zeichenfunktionen auf ein Canvas-2D:
//   vr(ctx, f)   – die schöne Oberfläche der Simulation (spricht MIT dem Menschen)
//   code(ctx, f) – was die defekte Brille dahinter sieht (spricht ÜBER den Menschen)
// f = {
//   t      Sekunden seit Kampagnenbeginn auf diesem Screen (lokal, beginnt bei 0)
//   T      globale Zeit in s (für Dinge, die über alle Screens synchron laufen)
//   dur    Länge des Kampagnen-Slots in s (Ausblenden kurz vor dur)
//   w, h   Canvas-Größe in px (Seitenverhältnis je nach Format, siehe FORMATE)
//   kind   'hero' | 'corner' | 'vertical' | 'band' | 'small'
//   seed   0..1, je Screen fest (für Variation)
//   reveal 0..1: wie weit der Übergang in den Code-Modus ist (1 = Code voll sichtbar); vr() bekommt denselben Wert
//   sync   0..1: Stärke der gemeinsamen Übernahme aller Screens (Kampagne 'takeover')
//   part   bei 'takeover': {i, n} = welcher Teil des platzübergreifenden Bildes dieser Screen zeigt
// }
// Regeln: jede Funktion zeichnet das ganze Canvas deckend neu (kein Alpha nötig); keine Bilddateien, alles prozedural;
// keine echten Marken/Logos; Schrift nie kleiner als ~h/22 (Screens hängen 20–60 m entfernt).
//
// Aufbau: FORMATE, CI und alle Zeichen-Helfer (Wortmarke, Headset, Code-Grundelemente) liegen in werbung_kampagnen_basis.js,
// die Kampagnen selbst in werbung_kampagnen_1.js und werbung_kampagnen_2.js. Diese Datei setzt nur alles zusammen.

import { FORMATE, CI } from './werbung_kampagnen_basis.js';
import * as K1 from './werbung_kampagnen_1.js';
import * as K2 from './werbung_kampagnen_2.js';

export { FORMATE, CI };

const P = (titel, wahr, k, mehr) => ({ titel, wahr, vr: k.vr, code: k.code, ...mehr });

export const KAMPAGNEN = {
  launch: P('REALITY 2.0 — UPGRADE YOUR EXISTENCE.', 'DEPLOYMENT / BEHAVIORAL CONTROL', K1.launch),
  kapsel: P("YOUR CAPSULE IS SMALL. YOUR WORLD DOESN'T HAVE TO BE.", 'PHYSICAL CONFINEMENT / VIRTUAL COMPENSATION', K1.kapsel),
  immunitaet: P('GET AWAY WITH MURDER. UPGRADE TO IMMUNITY+.', 'VIRTUAL IMPUNITY / MORAL DESENSITIZATION', K1.immunitaet),
  reichtum: P('BE RICHER. INSTANTLY.', 'VIRTUAL WEALTH / REAL DEBT', K2.reichtum),
  glueck: P('HAPPINESS IS NOW A SUBSCRIPTION.', 'EMOTIONAL_DEPENDENCY / RETENTION', K2.glueck),
  privat: P('YOUR PRIVACY. OUR PRIORITY.', 'SURVEILLANCE / DATA_EXTRACTION', K2.privat),
  kontrolle: P('YOU ARE ALWAYS IN CONTROL.', 'CONSENT_SIMULATION / AUTONOMY_OVERRIDE', K2.kontrolle),
  identitaet: P('BE ANYONE. LEAVE YOUR OLD SELF BEHIND.', 'IDENTITY_REWRITE / PROFILE_MONETIZATION', K2.identitaet),
  optional: P('THE REAL WORLD IS OPTIONAL.', 'REALITY_AVOIDANCE / SOCIAL_ISOLATION', K2.optional),
  // takeover läuft nach der globalen Zeit f.T in einer Schleife von `dauer` Sekunden (Start am besten bei T = Vielfaches von dauer)
  takeover: P('REALITY 2.0 — LAUNCH', 'COORDINATED DEPLOYMENT', K1.takeover, { dauer: 14 }),
};
