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

## Ketten-Schwung 2026-12-01
- Fokus (`main.js`, `fokus`/`FOKUS`): in der Luft zielen = Zeitlupe (Welt ×0,28), Kamera/Maus in Echtzeit. Akku 2,6 s echte Zeit,
  lädt am Boden (0,7/s), +0,35 je Kettenglied; leer -> erst wieder ab 30 % oder am Boden. Nicht am Boden und nicht bei kleinen Hüpfern.
- Haken fliegt in Echtzeit (`hookSpeed / fokus.k`).
- Zielhilfe (`updateAim` -> `_aimEval`): in der Luft bei ungültiger Bildmitte Suche im Umkreis 2,5/5/8° (oben zuerst).
- Am Seil kein Schuss ohne gültiges Ziel (`keinziel`): das haltende Seil bleibt.
- Kette (`this.kette`): ab dem 2. Haken ohne Bodenkontakt +max. 2 m/s in Flugrichtung, +1,2 m/s nach oben, Anzeige „KETTE ×n“.
- Auto-Zug (`autoZug`/`autoL`): in der Luft eingehakt und Seil länger als Ankerhöhe − Boden − 1,8 m -> Winde holt von selbst ein,
  trägt die Schwerkraft ganz und baut Fall-/Seitentempo ab (gerader Zug), bis der Pendel-Tiefpunkt über dem Boden liegt. C bricht ab.
- Laufende Winde nimmt loses Seil mit (vorher: schneller Anflug als 9 m/s -> Seil schlaff -> Absacken).
- Wand voraus (Strahl 3,6 m in Flugrichtung): Tempo auf die Fassade wird auf ~3 m/s abgebremst, danach greift das Abstützen.

## Parkour-Paket 2026-12-02
- Wand-Absprung (`grappler.pre`): Leertaste am Seil mit Füßen an der Wand (`g.wand.dist < 0,95`) -> 6,2 m/s von der Wand weg,
  +5,8 m/s nach oben, Ereignis `wandsprung`. Im freien Flug dreht die Figur in Flugrichtung (`pl.yaw` und `G.face`, 7 rad/s).
- Hochziehen ohne Seil (`grappler.tryMantle`, `this.frei`): Wand vor der Figur, Oberkante 0,85–2,65 m über den Füßen (in der Luft
  0,5–2,3 m) und Stehplatz dahinter -> Kanten-Ablauf ohne Haken/Seil. Auslöser: Leertaste am Boden (`player.update`, nach dem
  Übersteigen-Test) oder in der Luft mit „vorwärts“ gegen die Wand. Eigene Bahn in Phase B: gerade hoch bis 16 cm über die Kante,
  dann nach vorn; Dauer 0,75–1,2 s; Ledge-Clip läuft bis zum Aufrichten durch (`g.ledge.frei`).
- Höhenausgleich des Ledge-Clips folgt sofort (`kq` 140 solange `wK > 0,01`): vorher sackte die Hüfte nach dem Hochziehen ~0,75 m ab.
- Abrollen (`player.js`): C in der Luft (0,5 s vorher) oder gehalten -> bei Aufprall 5,6–13,5 m/s Rolle statt Stolpern
  (`rolle`, `this.roll`: 0,75 s, ~1,7 m Rollweg, Eingaben gesperrt), `carlos.rolle()` erzwingt den Roll-Clip.
- Düsen-Schub (`inp.schub`, Taste Y = KeyZ/KeyY): Stoß in Eingaberichtung (Boden 12,5 m/s über `slide`, Luft 6,5 m/s + Auftrieb),
  0,9 s Abklingzeit, 0,07 Ausdauer, nur mit Düsen. Figur neigt sich in die Richtung und geht in die Knie (`st.schub`).
- Korrigiert: in `stepLedge` standen `pl.grounded/mode/vy` seit dem 1.12. versehentlich hinter einem Kommentar.

## Bewegungs-Paket 2 (2026-12-02): Abseilen, Balancieren, Rutschen, Stampfer, Wandlauf, Drohnen-Haken, Tricks
Geprüft mit einer Regressionsliste (20 Punkte Mech, 12 Punkte LUCA 1) über `__game.step`, alle bestanden, keine Konsolenfehler.

- **Abseilen** (`grappler.findDrop/startAbseil/stepAbseil`): R ohne Zielen am Dachrand (Boden endet < 1,5 m voraus, dahinter ≥ 3 m
  tief, auch geneigte Dächer). Haken an die Kante, Kanten-Weg ohne Seil rückwärts (1,05 s) + 0,55 m ins Seil (0,4 s), dann
  Seil-Physik (`vomDach`): C lässt nach, Umschalt zieht hoch bis aufs Dach, unten löst sich das Seil. Keine „Seil blockiert“-Prüfung.
  Hinweis „R · ABSEILEN“ (`abseilHinweis`, alle 0,2 s).
- **Balancieren** (`player.schmal`): links und rechts in 34 cm Abstand > 0,5 m Tiefe. Tempo max. 0,85 × Gehen, Kippeln
  `P.stegA/stegB` (4,4 / 6,8 je m/s), bei |bal.x| > 0,9 seitlich abrutschen. Abgestimmt: ohne Gegenhalten ~1/3 Abstürze auf 10 m,
  mit Q/E selten, mit beiden nie. Arme gehen raus (`st.schmal`).
- **Rutschen**: Gefälle zieht (`slideV −= (slideFric + grade·11)·dt`, bis 9,5 m/s, am Hang kein Zeitlimit), flache Kapsel
  (passt unter ~1,0 m durch, bleibt geduckt bis der Kopf frei ist: `slideEng`), Leertaste = Weitsprung (`slideV + 2,6`),
  Gleichgewicht ruht beim Rutschen, Überschuss läuft am Ende als Schwung aus. In der Stadt gibt es kaum niedrige Hindernisse:
  das Durchrutschen wurde an einer im Test eingefügten Schranke (Unterkante 1,0 m) geprüft.
- **Stampfer** (`player.stampf`, X in der Luft, nur Düsen, ab 2,2 m): 0,18 s Halt, dann bis 30 m/s nach unten; Einschlag ohne
  Stolpern, 0,45 s Hocke, Druckwelle (`druckwelle`), `drohnen.stoss(pos, 14)` macht Drohnen 5,5 s blind (`gestoert`).
- **Wandlauf** (`player.findWandlauf/updateWandlauf`, nur Düsen): in der Luft Umschalt + vorwärts, Wand < 0,85 m seitlich und
  höchstens ~35° schräg. Bis 1,7 s, 5,6–8,5 m/s, 32 % Schwerkraft, Abstand 0,42 m; Leertaste = Absprung (4,6 m/s weg,
  5,65 m/s hoch). Danach erst wieder nach Bodenkontakt. Figur rollt 30° (Füße zur Wand, `st.wandlauf`).
- **Drohnen** (`drohnen.js`: `strahl/haken/last/absturz/stoss`, Zustände `gestoert`, `gefesselt`, `absturz`, `aus`): Fadenkreuz
  greift Drohnen (Kugel 0,95 m), Haken fliegt ihr nach. Am Boden: Umschalt 0,85 s = herunterreißen. Abspringen oder in der Luft
  einhaken: Auto-Zug bis unter die Drohne (sie sackt unter der Last ab), Leertaste = abstoßen (+6,4 m/s hoch), Drohne stürzt ab,
  liegt 12 s und startet neu.
- **Tricks** (`carlos.trickClip`): Vorwärts-, Seitwärtssalto (L/R) und Schraube werden beim Laden aus `mech_Backflip` errechnet
  (Salto-Winkel der Wurzel herausrechnen, andere Drehung einsetzen). T + Richtung relativ zur Blickrichtung der Figur wählt den Trick.
- **Düsen federn Landungen ab**: Stolpern mit Düsen erst ab 9,6 m/s Aufprall (~3,4 m) statt 7,2 m/s.
- **Korrigiert**: Absprung mit eingehaktem Seil übergab das Steigtempo nicht (`this.v.y = pl.vy` in `grappler.step`).

## Durchsicht aller Bewegungen (2026-12-02)
Gemessen je Bewegung (60 Hz): größte Hüft-Beschleunigung, größter Hüft-Sprung je Bild, größte Rumpf-Drehung je Bild; Mech und LUCA 1.
- Saltos: Dreh-Sprung 60–73° in einem Bild kurz nach dem Absprung -> 12–21° (normale Drehung). Der Salto-Clip blendet schon im
  Einfedern ein (`st.flip = 0` bei `flipPending`) und verdrängt den Sprung-Clip; früh gelandet läuft die Drehung zügig zu Ende.
- Abseil-Einstieg: Figur sprang 180° um (Ruck 1047, 58°/Bild) -> 245, 18°/Bild. Die Wurzel dreht selbst (`g.ledge.abseil`).
- Düsen-Schub: Tempo-Sprung in einem Bild (Ruck 780) -> 275; der Stoß baut sich über 0,07 s auf (`schubRest`).
- Rolle: beginnt ~0,14 s vor dem Aufsetzen (`st.bodenT`, `st.rollVor`), blendet weicher ein.
- Bewegungs-Clips (Sprung, Rutschen, Geländer, Übersteigen, Salto) werden nach dem Quadrat ihrer Gewichte überblendet statt hart
  umgeschaltet: LUCA Rutschen -> Sprung 51 cm Hüftsprung/27° -> 23 cm/9°.
- Zeitlupe nur noch ab 1,4 m Höhe (nicht beim kleinen Hüpfer), kein Sprung/Schub mitten in der Rolle, kein Kantengriff im Stampfer.
- Bewusst belassen: Aufprall bei Rolle/Stampfer (Ruck 1200–1400 ist der Einschlag), die schnelle Drehung im Roll-Clip (bis ~45°/Bild).
