# Grappler – Bewegungs-Spezifikation (2026-11-25)

Nutzerwunsch: Punkte auf Fassaden anvisieren, mit einem Grappler (hochentwickeltes Gerät, kein Netz) einen Haken
hineinschießen, an einem **echten Seil** hängen und sich grappling-artig durch die Stadt bewegen, auch auf Dächer.
Alles in Blender sauber geriggt, hyperrealistisch, **keine Verzerrungen im Skelett**, alle Bewegungen natürlich.

Referenzen (nur lokal, git-ignoriert): `data/grappler_referenz/`
- `ayeQ3CTLlMU.webm` Spider-Man 2 (Schwingen ab ~80 s), Bildbögen `sm_*.jpg` (1 fps ab 56 s), `smz_*.jpg` (3 fps, 104–110 s / 112–118 s, Ausschnitt)
- `C2QGUewjo48.webm` Arc Raiders (Seil-Gadget), Bögen `arc_*.jpg` (2 fps)
- `EB7gSc6g4rM.webm` Fortnite Grappler, Bögen `fn_*.jpg` (3 fps)

## Beobachtungen

**Arc Raiders (Seil, am nächsten an unserem Gerät)**
- Gerät wird mit einer Hand nach vorn-oben abgefeuert (Arm gestreckt, Schulter zieht mit, Oberkörper dreht zum Ziel).
- Danach hängt die Figur **mit einer Hand am Seil, Arm voll gestreckt in Seilrichtung über dem Kopf**; Schulter hochgezogen,
  Kopf seitlich am Oberarm vorbei. Zweite Hand frei: zur Balance seitlich/vorn, locker angewinkelt, oder greift kurz nach.
- Körperachse zeigt entlang des Seils (Pendel): Becken unter der Hand, Beine angezogen (Knie ~70–100°), Unterschenkel hängen,
  Füße leicht gekreuzt / ein Knie höher. Bei schnellem Schwung kippen die Beine nach hinten (Trägheit), Rumpf leicht gebeugt.
- Seil ist straff und gerade, solange Zug drauf ist; beim Lösen schlackert es.
- Beim Einholen (Aufrollen) zieht der Körper Richtung Anker, Beine voraus zur Wand / zum Dachrand.

**Fortnite Grappler (Zug zum Ziel)**
- Zielen über die Schulter, Gerät in der rechten Hand vor dem Körper; Schuss → Haken fliegt sichtbar, Seil spannt.
- Zug: Körper fliegt fast gerade zum Anker, Gerät-Hand nach vorn gestreckt, Gegenarm nach hinten, ein Knie angezogen,
  anderes Bein nachgezogen (Laufpose „eingefroren“), leichte Körperrotation.
- Am Dachrand: Beine nach vorn, Landung auf dem Dach mit Abfangen (Hocke) bzw. Hochziehen über die Kante.

**Spider-Man (Schwung-Dynamik, Luftposen)**
- Bogen: Absturz/Anlauf → Unterpunkt (Beine vor, Körper gestreckt, maximale Geschwindigkeit) → Aufschwung →
  Lösen am oberen Drittel → Flugphase mit Schwung nach vorn-oben.
- Flugphase nach dem Lösen: Arme ausgebreitet, Brust offen, Beine gespreizt / ein Knie gebeugt (Gleit-/„Sternpose“), oder
  Rolle/Salto bei hohem Tempo; Kopf schaut in Flugrichtung.
- Fallen aus großer Höhe: Kopf voraus Tauchpose (Arme angelegt) – im Spiel nur ab großer Fallhöhe.
- Landung: je nach Vertikaltempo weiche Hocke, Abroll, oder „Superheldenlandung“ (eine Hand am Boden) – realistisch eher Abroll.

## Zustände (Spiel)
| Zustand | Beschreibung | Clip / Pose |
|---|---|---|
| `aim` | Zielen (Schulterkamera, Fadenkreuz, gültiger Ankerpunkt hervorgehoben) | Arm mit Gerät vorgestreckt, Oberkörper dreht zum Ziel (additiv über Gehen/Stehen) |
| `fire` | Abschuss, Haken fliegt (~60–90 m/s), Seil rollt sich ab | kurzer Rückstoß-Clip |
| `swing` | Pendel am straffen Seil, Schwerkraft + Luftwiderstand, WASD pumpt/lenkt | Hängepose, Arm entlang Seil (IK), Beine je nach Phase (vor am Unterpunkt, hinten beim Aufschwung) |
| `reel` | Seil einholen → Zug zum Anker | Zugpose, Beine voraus zur Wand / Dachkante |
| `release` | Seil gelöst, Flug mit Schwung | Sternpose → Salto bei hohem Tempo |
| `land` | Landung Boden/Dach | Abfangen (Hocke) / Abrollen |
| `ledge` | Anker an Dachkante erreicht | Hochziehen über die Kante aufs Dach |

## Regeln für die Animation
- Ein Skelett für alle Scan-Figuren (gleiche Knochennamen wie bisher, siehe `.claude/skills/figur-einbauen/`), Clips in Blender
  erstellt, als glTF-Animation mit Präfix `<ID>_` wie die bestehenden (`Jump`, `Slide`, `Sneak` …) – Zeit wird im Spiel aus dem Zustand gesetzt.
- Keine Knochenlängen-Änderung, kein Skalieren von Knochen, Gelenkgrenzen anatomisch (Ellbogen/Knie nur beugen, Schulter
  max. ~170° Abduktion), Wirbelsäule verteilt Biegung über mehrere Wirbel. Prüfen von allen Seiten im Live-Blender.
- Die Seilhand wird im Spiel per Zwei-Knochen-IK genau auf das Seil gesetzt (Griff um das Seil), der Rest kommt aus dem Clip.

## Schnittstelle Mechanik ↔ Animation (verbindlich)
Mechanik (Agent A) besitzt: `web/js/grappler.js` (neu: Zielen, Haken-Flug, Seil-Physik, Seil-Darstellung, Fadenkreuz),
Einhänge in `player.js`, `camera.js`, `input.js`, `hud.js`, `main.js`.
Animation (Agent B) besitzt: Blender-Skripte in `pipeline/grappler/` (bzw. `.claude/skills/figur-einbauen/scripts/grappler_posen.py`),
neu exportierte Figuren-GLBs in `web/assets/{bv9,bv10,bv11,bv12,andis}/`, und `web/js/carlos.js`.

`player.grapple` ist `null`, wenn der Grappler nicht benutzt wird, sonst ein Objekt (von der Mechanik jedes Bild aktualisiert):
```
{
  state: 'aim'|'fire'|'swing'|'reel'|'release'|'ledge',  t: Sekunden im Zustand,
  aimDir: Vector3 (Welt, normiert), aimValid: bool, target: Vector3|null (anvisierter Ankerpunkt),
  hook: Vector3 (Haken-Position, fliegt in 'fire'), anchor: Vector3|null (Haken steckt),
  grip: Vector3   // Welt-Soll-Position der Seilhand = Pendel-Drehpunkt am Körper (Physik rechnet damit)
  bodyUp: Vector3 // Körperachse Füße→Seilhand (normiert); im Stand (0,1,0), am Seil ≈ Richtung zum Anker
  vel: Vector3, speed, taut: 0..1 (Seilspannung), reel: 0..1 (Einholen), swing: -1..1 (Pendelphase: -1 hinten oben, 0 Unterpunkt, +1 vorn oben),
  hand: 'R',      // Seilhand (Gerät in der rechten Hand)
  ledge: { point: Vector3, normal: Vector3, k: 0..1 } | null  // Hochziehen über die Dachkante, k = Fortschritt
}
```
- `main.js` gibt es an die Figur weiter: `carlos.update(dt, { …, grapple: player.grapple })`.
- Die Figur (carlos.js) kippt die Wurzel so, dass die lokale Hochachse `bodyUp` folgt (Drehpunkt = Seilhand), spielt die
  Clips aus dem Zustand, setzt die Seilhand per Zwei-Knochen-IK auf `grip` und schreibt die tatsächliche Handposition nach
  `carlos.gripWorld` (Vector3). Das Seil wird von `carlos.gripWorld` (falls vorhanden, sonst `grip`) bis `hook`/`anchor` gezeichnet.
- `player.pos` bleibt der Fußpunkt (Kollision/Kamera wie bisher); in der Luft gilt `grip = pos + bodyUp * gripH` (gripH ≈ Schulterhöhe + Armlänge, aus der Figur, Mechanik nimmt 2,05 m an).
- Testzugang: `__game.grapple` (Mechanik) zum Setzen fester Zustände für Screenshots.

## Umsetzung Animation (Agent B, 2026-11-25)
- Clips je Figur (`<id>_…`, in alle fünf Figuren-GLBs eingesetzt, alte GLBs in `archiv/grappler_vorher/`):
  `GrappleAim` (2 s Schleife), `GrappleFire` (0,33 s), `GrappleHang` (Zeit = (swing+1)/2), `GrappleReel` (0..1: Zugpose → Beine voraus),
  `GrappleRelease` (0..0,3 Lösen → Sternpose, 0,3..1 Gleiten), `GrappleFlip` (Salto, 0,92 s), `GrappleLand` (harte Landung, 0,71 s),
  `GrappleRoll` (Abrollen, 0,92 s), `GrappleLedge` (Zeit = ledge.k).
- Erzeugt mit `.claude/skills/figur-einbauen/scripts/grappler_posen.py` (über `gang.py`/`gang_bv12.py -- --id <id> --nur_grappler --ohne_mocap`,
  optional `--grappler_nur g_hang,g_reel`), eingesetzt ohne Mesh/Skin anzufassen mit
  `node pipeline/grappler/glb_clips_einsetzen.mjs <ziel.glb> <export.glb> <aus.glb> <id>_Grapple` (prüft Ruhelage der Knoten).
- Hang/Reel stehen im **Seilrahmen**: Faust (Griffpunkt = 85 % Handgelenk → Mittelfinger-Grundgelenk) bei (0, 2,05 m, 0) im Figurrahmen,
  Schwerpunkt genau darunter. carlos.js dreht den Kipp-Knoten so, dass die Hochachse `bodyUp` folgt, und verschiebt ihn so, dass diese Faust
  auf `grip` liegt; Rest per Zwei-Knochen-IK (Ellbogen bleibt in der Clip-Ebene außen/hinten, nie überstreckt). `carlos.gripWorld` = Faust.
  `carlos.gripH` = 2,05.
- Ledge (v3, Zip-up + Vault): Mechanik (grappler.js startLedge/stepLedge, Agent B) A = Seilzug an der Wand bis Hände an der Kante,
  B = Vault-Parabel (0,55 s) von der Wand über Kante/Attika auf den Stehplatz 0,7 m dahinter (Füße ≥ 15 cm über der Attika), dann Ende.
  `g.ledge` hat zusätzlich `phase` ('A'|'B'), `s` (0..1 im Abschnitt), `top` (Attika-/Dach-Oberkante), `p0y`. Figur: A Zugpose am Seil +
  Wand-Tritte (Füße abwechselnd AUF der Wand, IK), B Ledge-Clip 0,50..0,80 (Stütz → Hocke drüber), Hände stützen bis s 0,6 auf der Kante,
  danach GrappleLand (Hocke mit Gewicht). Keine Durchdringung: Füße/Zehen/Knie/Hände ≥ 4 cm vor der Wandebene bzw. über der Attika (IK).
- Am Seil schaut die Figur in die Schwungebene (beim Einholen zum Anker), auch im Flug nach dem Lösen; nicht mehr starr auf player.yaw.
- Nach `release` hält die Figur Flug/Salto, bis `player.grounded`; dann je nach Fallgeschwindigkeit Abrollen (vy < −11 oder vy < −8 bei > 7 m/s),
  harte Landung (vy < −5,5) oder normale Landung (Lauf-Clips). Salto nur bei Seiltempo > 13 m/s beim Lösen.
- Testzugang Figur: `__carlos.grapple = {...}` überschreibt `st.grapple` (z. B. `{state:'aim', aimDir}`), `null` = wieder Mechanik.
- Lockerheit (Laufzeit-Schicht in carlos.js `federn`/`blick`/`nachfedern`, abschaltbar mit `__carlos.locker = false`): Drehfedern je Glied
  (Becken, 4 Wirbel, Schlüsselbeine, freier Arm, Ober-/Unterschenkel; Rumpf k 95–140, Unterarm/Unterschenkel k 32–40, ζ 0,30–0,45,
  links/rechts verschieden), angeregt durch die gemessene Beckenbeschleunigung (Glied bleibt zurück: d × −a) + Rauschen 0,3–0,9 Hz in
  Hänge-/Flugposen; Kopf blickt verzögert zum Anker / in Flugrichtung / zum Boden bei der Landung (max. ~45°); Nachfedern ~0,3 s nach der
  Landung. Kontakte (Seilhand-IK, Wand-/Attika-Korrektur) laufen danach und bleiben hart.

## Echte Bewegungsaufnahmen (2026-11-25, nur bv9 neu exportiert)
- Download vom Nutzer freigegeben; 8 CMU-Aufnahmen (BVH, 14 MB) in `figuren/_mocap/`, Quelle/Zitat in `figuren/_mocap/QUELLE.txt`.
- `.claude/skills/figur-einbauen/scripts/grappler_mocap.py` (am Ende von grappler_posen.py per exec geladen, abschaltbar mit
  `--ohne_grappler_mocap`):
  - **GrappleHang**: 43_02 (Stange, Körper schwingt), größter halber Schwung hinten oben -> vorn oben, Parameter = Schwungwinkel.
    Rumpf/Beine/Kopf 75 % Aufnahme + 25 % alte Schlüsselposen (`--hang_mocap`), Seilarm/Balance-Arm/`am_seil()` wie bisher.
  - **GrappleRoll**: jetzt 26 Bilder (1,08 s). 0–0,12 Aufprall in die Hocke (Schlüsselposen-Landung), 0,12–0,34 Überblenden in die
    Hechtrolle 127_23 (0,86–1,90 s) mit erzwungener Vorwärtsdrehung (sonst kippt slerp rückwärts auf den Hintern), dann Aufnahme:
    über die Schulter, Rücken, Aufsitzen, Laufhocke. Boden je Bild aus Rücken/Schultern/Kopf/Knien/Füßen mit Körperradius.
  - **GrappleLand** bleibt Schlüsselposen: 01_11 (Absprung ~0,8 m, Arme noch über dem Kopf) war zu weich; mit `--land_mocap` abrufbar.
- Aufruf wie bisher (`--nur_grappler --grappler_nur g_hang,g_land,g_roll`), Clips mit glb_clips_einsetzen.mjs je Clip eingesetzt;
  bv9-GLB vorher: `archiv/grappler_vor_mocap/bv9.glb`. bv12/andis noch mit den alten Clips (startbildschirm/assets/bv9.glb unverändert).
- Prüfbilder: `screenshots_2026-11-23/mocap_hang_*.jpg`, `mocap_roll_blatt.jpg`.

## Glättung 2026-12-01 (Mech-Branch)
Gemessen mit `__game.step` (60 Hz): Hüft-Beschleunigung je Bild; Spitzen vorher -> nachher in m/s².
- Abheben beim Einholen (1300 -> 290): Körperachse dreht beim Einholen mit Rate 9 statt 30 ein, Neigung auf 55° begrenzt
  (schräg-aufrecht statt waagrecht „Superman“ knapp über dem Boden).
- Ankunft an der Wand (560, harter Stopp 10 -> 1 m/s -> weg): `startLedge` übernimmt schon 2,4 m vor dem Anker; Phase A ist eine
  Hermite-Kurve mit dem Ankunftstempo als Start und Steigtempo 3,2 m/s als Ende, Phase B (Vault) setzt dort stetig an.
- Vault: Dauer nach Steighöhe (0,55–0,85 s), Füße erst über die Kante, wenn sie hoch genug sind; Aufsetzen mit halbem Tempo.
- Seil bleibt in Phase A straff (`Lc` wird nachgeführt), Blick dreht weich zur Wand.
- Figur (`carlos.js`): Wurzelbewegung des Ledge-Clips wird aus seiner Hüft-Spur mit genau dem Clip-Gewicht abgezogen (vorher
  gemischte Pose × Gewicht -> Hüfte zuckte bis 35 cm); Hände greifen schon am Ende von Phase A zur Kante; halbe Landehocke.
- Lösen (1750 -> weg): Körper wird nur am Griffpunkt ausgerichtet, solange die Hand am Seil ist (`amSeil`).
- Haken sitzt, Füße am Boden (`G.amBoden`): normal stehen/gehen, nur der Arm zeigt zum Anker (vorher Hängepose am Boden).
- Flug nach dem Lösen (`flugPose`): Schicht aus Steig-/Falltempo über dem fast statischen Release-Clip.
- Schnelle Landung (> 6,5 m/s waagrecht, `player.js`): die Hälfte des Schwungs läuft über `slide` aus (`carryT`, zählt nicht als Rutschen).
- Abstützen an der Wand (`grappler.publish` -> `g.wand`, `carlos.wandStuetze`): am Seil vor einer Fassade ohne Kante zwei Strahlen
  auf Hüftbreite; näher als ~0,6 m und langsamer als ~3,5 m/s -> Füße per IK auf die Wand (Knöchel 15 cm davor, Zehen berühren),
  Hüfte drückt weg (Körperachse 0,13 zur Wand geneigt). Füße stehen fest und setzen ab 22/34 cm Abweichung um (Schritte).
