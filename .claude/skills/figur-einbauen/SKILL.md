---
name: figur-einbauen
description: "Baut aus einem 3D-Scan einer Person (Gaussian-Splat-PLY oder farbiges KIRI-Mesh) eine spielbare Figur für Startbildschirm und Hannover-Spiel: ausschneiden, lückenlos machen, riggen (23 Knochen wie Carlos), Animationen übertragen, exportieren, eintragen, im Browser prüfen. Verwenden, wenn neue Scans, Fotos oder Figuren ins Spiel sollen."
---

# Figur einbauen

Ein Durchlauf macht aus einem Scan eine Figur, die im Startbildschirm steht und im Spiel läuft, rennt und stolpert.
Alle Skripte liegen in `scripts/` (Blender 5.x headless + numpy, kein pip nötig).

| Datei | Zweck |
|---|---|
| `scripts/splat_werkzeug.py` | Splat-PLY lesen/schreiben, Person in einer Szene finden (`ansicht`), freistellen + aufrichten + skalieren (`ausschneiden`) |
| `scripts/figur_bauen.py` | Blender: geschlossene Hülle, Skelett, Gewichte, Animationen von Carlos, Splats + Skin, GLB, Testbild |
| `scripts/carlos_skelett.json` | Ruhepose der 23 Knochen (Rigify-Namen) – Vorlage für jede Figur |
| `scripts/figur_hybrid.py` | **In Arbeit:** KI-Mesh (figuro-STL) als Körper + echte Scan-Splats darauf + menschliches Skelett mit Fingern |
| `scripts/skelett.py` | Skelett-Anpassung an Körper-Mesh (Becken, Schultern, Arme, Hände mit Fingererkennung), Finger entspannen, Hand-Gewichte |
| `scripts/mensch_skelett.json` | 61 Knochen: 23 Spiel-Knochen (Achsen wie Carlos) + Rigify-Hände (Handfläche, Daumen, 4 Finger à 3 Glieder) |

Blender: `/Applications/Blender.app/Contents/MacOS/Blender`. Zwischenergebnisse in den Scratchpad, nicht ins Repo.

## 0. Material sichten und zuordnen

1. **Fotos**: Kontaktbogen bauen (Blender kann JPEGs laden, Video-Bilder über den Sequencer) und Personen/Outfits unterscheiden.
2. **Splat-PLY** (Kopf hat `f_dc_0`, `opacity`, `scale_0`, `rot_0`): oft eine ganze Szene (Flur, Boden, Wände). Mit `ansicht` rendern und die Person suchen; KIRI-/COLMAP-Szenen haben meist **oben = -y**.
3. **STL** (z. B. figuro): KI-Modelle aus Fotos, ohne Farbe, Größe normiert (~1900 mm). Saubere Form (Finger, geschlossene Hülle), aber Proportionen nur geschätzt. Spielbar als Mesh-Figur, wenn es einen Splat-Scan derselben Person für die Farbe gibt (`--art stl --farbe`).
4. Zuordnung über Kleidung, Frisur, Schuhe, Kabel/Accessoires. Ergebnis dem Nutzer als Tabelle zeigen.
5. Beste Vorlage wählen: echte Splats mit Farbe > farbiges Mesh > STL. Freie Arme (A-Pose), freie Hände, Ärmel (nackte Arme werden in Splats fleckig), wenig Bodenfarbe an den Füßen.

## 1. Person ausschneiden (nur Splat-Szenen)

```bash
python3 scripts/splat_werkzeug.py ansicht <szene.ply> <out.png> --oben -y            # Übersicht, Person finden
python3 scripts/splat_werkzeug.py ansicht <szene.ply> <out.png> --oben -y --zentrum " x,y,z" --radius 1.1
python3 scripts/splat_werkzeug.py ausschneiden <szene.ply> <person.ply> --zentrum " x,y,z" --oben -y --groesse 1.80 --vorschau <out.png>
```

- `--zentrum` aus der Übersicht ablesen (Bildmitte = Zentrum, Kachelbreite = 2 × Radius). In zsh mehrere Aufrufe einzeln schreiben (`set -- $var` teilt nicht).
- Ergebnis: Z oben, Blick nach -Y, Füße auf z=0, echte Größe. Vorschau = vorne, links, hinten, rechts. **Prüfen**: Kopf oben, Gesicht in Bild 1, keine Wand-/Bodenreste.
- Boden = unterste 0,5 % der Säule unter der Person, Ebene per RANSAC. Größe ist eine Annahme (Standard 1,80 m) – im Bericht nennen.

## 2. Figur bauen

```bash
Blender -b --factory-startup --python scripts/figur_bauen.py -- --id <id> --quelle <person.ply> --art splats --modus splat --arme a --out <ordner>
Blender -b --factory-startup --python scripts/figur_bauen.py -- --id <id> --quelle "<KIRI ..._mesh.ply>" --art scan --modus mesh --arme a --out <ordner>
Blender -b --factory-startup --python scripts/figur_bauen.py -- --id <id> --quelle <figuro.stl> --art stl --farbe <person.ply> --modus mesh --arme a --out <ordner>
```

| Option | Werte |
|---|---|
| `--art` | `splats` (ausgeschnittene Splats) · `scan` (farbiges KIRI-Mesh, Y oben) · `stl` (farbloses Mesh, Z oben; wird mit Maßstab per ICP auf `--farbe <person.ply>` ausgerichtet, 4 mm geschlossen neu vernetzt und aus den Splats eingefärbt) |
| `--modus` | `splat` = Punktwolke über verstecktem Füll-Mesh (sieht am echtesten aus) · `mesh` = Mesh mit gebackener Textur (robust, wenig Daten) |
| `--arme` | `a` = Arme frei, Arm-Animation per Welt-Drehung von Carlos · `taschen` = Hände in Taschen, Arme ruhig |

Was passiert (Splat-Figuren): Splats → Voxel (1 cm) → 3 cm schließen → innen füllen → Würfel-Außenflächen → Remesh + Glätten = **geschlossene** Hülle (0 offene Kanten) → Farben aus den Splats (Voxel-Farbfeld) → Lücken in der Punktwolke mit neuen Splats füllen → Skelett an Körper anpassen → Füll-Mesh = Körper 2 Voxel geschrumpft → Heat-Gewichte → Carlos-Animationen → Splat-Gewichte per Data-Transfer vom Füll-Mesh → Splats nach glTF drehen (SH mitgedreht, nur Grad 1 behalten) → GLB → Skin in GLB-Gelenkreihenfolge → Testbild.

Dauer: ~1 min (Splat-Figur) bzw. ein paar Minuten (Mesh mit Textur-Backen) – **bei freier CPU**. Laufen Videoanruf, Archicad o. Ä., bekommt Blender nur ~10 % CPU und alles dauert 10× länger → Nutzer bitten, Programme zu schließen. Fortschritt steht sofort im Log (`[  12s] 3 Spiel-Mesh`).

**Prüfen**: `REPORT`-Zeile (offene_kanten = 0, nicht_mannigfaltig = 0, 7 Clips, 23 Knochen) und `_test/<id>_test.png` ansehen (Gehen/Laufen/Stolpern, vorne + seitlich): keine abgerissenen Teile, Arme schwingen, Füße auf dem Boden.

## 2b. Hybrid: KI-Mesh + Scan-Splats + Skelett mit Fingern (in Arbeit)

```bash
Blender -b --factory-startup --python scripts/figur_hybrid.py -- --id <id> --stl <figuro.stl> --farbe <person.ply> --out <ordner>
```

1. STL per ICP auf die Scan-Splats, 4 mm geschlossen neu vernetzt (sauberer Körper, echte Finger).
2. Skelett aus `mensch_skelett.json`: Becken/Schultern/Wirbelsäule aus Querschnitten, Hände über die Oberfläche: Entfernung vom Handgelenk über die Haut (Dijkstra) → Finger = Äste im Verschmelzungs-Baum, Daumen = Ast, der am nächsten am Handgelenk abzweigt; Knöchel nach Handproportion (Zeige 0,52 · Mittel 0,53 · Ring 0,50 · Klein 0,45 × Handlänge). Kleiner Finger, der am Ringfinger klebt, wird daneben ergänzt.
3. Gewichte: Heat + **Jacken-Regel** (oberhalb der Hüftgelenke keine Bein-Gewichte → Jacke schwingt nicht mit den Beinen) + **Hand-Gewichte geometrisch** je Finger-Ast.
4. Scan-Splats auf die Mesh-Oberfläche gelegt (> 3 cm daneben = verworfen), Hände und Lücken mit neuen Splats aus dem Mesh.
5. **Finger entspannen**: nebeneinander, leicht zur Handfläche gekrümmt; als neue Ruhepose übernommen (Mesh + Splats gleich), damit die Spiel-Animationen sie nicht spreizen.

Stand 2026-11-12: läuft durch (Trainingsjacke: 61 Knochen, 5 Finger je Hand erkannt, 0 offene Kanten). **Noch nicht im Spiel getestet** – vor dem Eintragen Testbilder und Fingerhaltung prüfen. Skelett lässt sich live über Blender MCP (Port 9877) ansehen: Körper laden, `skelett.anpassen` + `rig_bauen` ausführen, Ansicht per `region_3d` setzen, Screenshot.

## 2c. Splat-Scan mit Fingern (Standard seit 2026-11-18, im Live-Blender über das Blender-MCP)

```bash
python scripts/splat_werkzeug.py ausschneiden <szene.ply> figuren/<id>/<id>_person.ply --zentrum "x,y,z" --oben -y --groesse 1.80 --vorschau <png>
```
Dann im Live-Blender (MCP, `execute_blender_code`): `sys.argv = ["blender","--","--id",<id>,"--quelle",<person.ply>,"--out",<ordner>]` setzen,
`sys.modules.pop("skelett")`, `scripts/figur_finger.py` per `exec` in einem `bpy.app.timers`-Callback ausführen (Log in eine Datei umleiten) –
der Lauf dauert ~1,5 min und blockiert sonst den MCP-Aufruf. Headless geht auch: `Blender -b --factory-startup --python scripts/figur_finger.py -- …`.

- Körper = geschlossene Hülle aus den Splats (`--voxel 0.006` Standard; bei verschmolzenen Fingern `--voxel 0.004 --schliessen 2`).
- Skelett 61 Knochen (`mensch_skelett.json`), **Schulter aus der Oberarm-Achse** (robust gegen Haare/Kapuzen), **Arm-Verfolgung entlang des Arms**
  (A-Pose, flache Arme, Scan-Lücken bis 14 cm), Finger per Oberflächen-Ästen; ohne Erkennung Vorlage + geometrische Gewichte zur nächsten Vorlage.
- Finger werden entspannt und als Ruhepose übernommen → im Spiel nie gespreizt. Export nur aus der aktiven Szene (`use_active_scene`).
- Scan-Viewer-Extraktion erkennt „oben“ bei diesen Flur-Szenen oft falsch (Wand als Boden) – Achse selbst prüfen (KIRI/COLMAP: `-y`).
  `scripts/aus_viewer.py` nutzt die Viewer-Werte (Mitte/oben/Höhe) und skaliert die Szene vorab auf Meter.

## 2d. Bevorzugt: figuro-STL + Scan-Splats, eigene Bewegungen (Stand 2026-11-18)

Wenn es ein figuro-STL der Person gibt, immer damit bauen – geschlossener Körper mit echten Fingern, keine Löcher:
1. `figur_hybrid.py -- --id <id> --stl <figuro.stl> --farbe <person.ply> --out figuren/<id>/hybrid` (im Live-Blender per Timer wie 2c).
   ICP mit Maßstab, danach Körper + Splats gemeinsam auf den Boden; Splats auf die Fläche gelegt, **nur deckende Scan-Splats (Deckkraft > 0,45)
   zählen als Abdeckung**, überall sonst (Abstand > 4 mm, `--luecke`) neue Splats aus dem Mesh mit Scan-Farbe → lückenlos.
2. `gang.py -- --id <id> --out <ordner mit <id>_skin.json>`: ersetzt Walk/Run/Idle_Breathing durch eigene Zyklen (IK-Beine mit
   Fersenaufsatz/Abrollen, Becken-Höhe/Pendel/Rotation, Rumpf-Gegenrotation, stabilisierter Kopf, Armpendel gegengleich, Laufen mit
   Flugphase und ~85° Ellbogen), exportiert die GLB neu und prüft, dass die Gelenk-Reihenfolge zum Skin passt.
   In Blender prüfen: Aktion auf das Rig legen, `look` mit `mode=frames`, `view=right`.
Ohne STL (z. B. bv9): `figur_finger.py --voxel 0.004 --schliessen 2` + `gang.py`.

**Scan-treu**: Scan-Splats bleiben unverändert (Position, Form, volle SH); Füll-Splats nur in echten Löchern (kein deckender Splat
im Umkreis von 2,5 cm). Nie Splats aufs Mesh ziehen oder Hände ersetzen – das hat Gesicht und Details zerstört.

**Gelenke (skelett.py, geprüft mit Prüf-Agenten 2026-11-18)** – Zielwerte als Anteil der Körperhöhe H:
- Schultergelenk: 4,7·k unter der Schulter-Oberkante bei |x| 17–21 cm (≈ 0,78–0,80 H), links/rechts gleich hoch, seitlich aus der
  Oberarmachse, symmetrisch um die Körpermitte auf Schulterhöhe. Nie die Armachse bis zur Schulter verlängern (6–8 cm zu hoch).
- Hüftkopf ≈ 0,505 H (nicht unter Schritt + 6 cm), 8,2–9,2·k neben der Beckenmitte, Tiefe = Mitte des Becken-Querschnitts.
- Knie/Knöchel: Mitte des Bein-Querschnitts (Ausdehnung, nicht Punktschwerpunkt); Knöchel 0,045 H.
- Wirbelsäule je Höhe an der Querschnittsmitte; Tiefe Becken 55 %, Lende 62–68 %, Brust 72 % von vorn; C7 4,5·k unter der Rückenhaut;
  Atlas (Kopfgelenk) bei H − 0,09 H (Ohrläppchen) mittig/hinten im Kopf; Schlüsselbein beginnt vorn am Brustbein.
- Finger: geodätische Entfernung vom Handgelenk + Merge-Tree (Persistenz) → die längsten Äste sind Finger, Sattel = Schwimmhaut.
  Verschmolzene Finger: Ast nach Breite (~1,9 cm/Finger) in Streifen teilen. Knöchel tief in der Handfläche (Fingerlänge als Anteil der
  Handlänge: Zeige .47, Mittel .51, Ring .48, Klein .39). Hand-Gewichte nur für Punkte ≤ 4,5·k von Hand-/Fingerknochen (sonst hängt
  z. B. Jackensaum an der Hüfte an den Fingern → Stachel beim Armschwung).

**Stand 2026-11-18 abends – maßgeblich:**
- Alle Scan-Figuren (bv9, bv10, bv11) **nur aus dem Scan** bauen (`figur_finger.py --voxel 0.004 --schliessen 2`, Ausgabe `build/`).
  Die figuro-STL-Variante (`figur_hybrid.py`, Ausgabe `hybrid/`) verschmiert Textur an den Armen – nicht mehr verwenden.
  LEDERJACKE (bv9) ist der Qualitätsmaßstab für Textur/Detail.
- Gehen/Laufen kommen aus **echten Motion-Capture-Aufnahmen** (CMU Graphics Lab, frei auch kommerziell; `figuren/_mocap/`):
  `07_01.bvh` Gehen (Knie im Stand ~9°, Spitze ~66° bei ~67 % – am nächsten an der Normkurve), `35_17.bvh` Joggen.
  `gang.py` überträgt sie per `mocap.py` (Welt-Drehungen relativ zur T-Pose, A-Pose-Angleichung je Knochen, Zyklus nahtlos,
  Becken auf der Stelle, tiefster Fußpunkt je Bild auf den Boden). Andere Aufnahme: `--walk_bvh <datei>` / `--run_bvh <datei>`.
  `--ohne_mocap` nimmt die alten prozeduralen Zyklen (nicht empfohlen). Idle bleibt prozedural.
- Kniekurve prüfen: Hilfsskript `knie.py` (Scratchpad-Muster): Knie-/Hüftwinkel je Bild gegen die Normkurve (Winter).

**figuro-STL + Scan, sauber (`figur_stl.py`, Stand 2026-11-19, Ausgabe `figuren/<id>/stl/`)** – Alternative zu `build/` für Figuren mit STL:
```
sys.argv = ["blender","--","--id","bv10","--out","<figuren/bv10/stl>","--saum_hinterkopf"]   # STL/Scan aus figuren/<id>/
exec(figur_stl.py) per bpy.app.timers (wie 2c), danach gang.py -- --id <id> --out <derselbe ordner>
```
- STL 2 mm gleichmäßig neu vernetzt (figuro ist vorn viel dichter vernetzt → Querschnitts-Mediane im Skelett verrutschen; 4 mm verschmilzt Finger).
- ICP mit Maßstab ohne Arme, dann **gelenkweise**: Kopf starr (Drehung + Verschiebung, Hals halb), Ober-/Unterarm, Ober-/Unterschenkel
  nur Schwenk um ihr Gelenk (Zuordnung Scan → STL, Ziele = Scan-Punkte mit demselben nächsten Knochen), weich gemischt wie LBS;
  Beine unter der Hüfte gestreckt, bis die STL-Sohlen auf z = 0 stehen (figuro-Beine ~3–5 % zu kurz). Danach Scan-Abstand im Log.
- Scan-Splats unverändert; weg: > 2,2 cm außerhalb STL, halbtransparente Fransen > 1 cm, tief innen, Hände distal vom Handgelenk,
  gesättigtes Boden-Orange an Armen/Rumpf/Beinen (`--ohne_orange` schaltet ab), optional `--saum_hinterkopf` (heller Gegenlicht-Saum
  unter den Haaren, bv10). Löcher (kein deckender Splat in 2 cm) → flache DC-Splats, Farbe = lokaler Median **derselben Körperregion**
  (Regionen aus den Skin-Gewichten). Hände = dichte Splats aus der STL-Hand, Hautton = Median der Unterarm-Haut, Falten/Handfläche dunkler.

**Gang prozedural (alt, nur Fallback)**: Doppelschritt ≈ 0,82·k/0,6 (≈ 1,3 m) – das Spiel spielt Walk bei 1,5 m/s; zu kurze Schritte = Trippeln/„Pferd“.
Beckenhöhe aus der Beinreichweite (Pendel ~5 cm, nicht dauerhaft eingeknickt). Ferse löst sich ab ~35 % des Zyklus, Fuß rollt über den
Ballen (Knöchel geht hoch UND nach vorn), Hüftstreckung hinten ~15°, Zehen im Schwung 2 cm über dem Boden. **Vorzeichen**: Blick −Y →
Fuß-Kipp `Rotation(-kipp, 'X')` (+kipp = Zehen hoch). Laufen: Doppelschritt ≈ 2,8 m, Stand 27 %.

## 3. Ins Spiel eintragen

1. Dateien kopieren nach `web/assets/<id>/` **und** `startbildschirm/assets/`: `<id>.glb`, bei Splat-Figuren zusätzlich `<id>_splats.ply`, `<id>_skin.bin`, `<id>_skin.json`.
2. `web/js/carlos.js` → `FIGS`: `<id>: { base: 'assets/<id>/' }` (+ `mesh: true` bzw. `handsInPockets: true`).
3. `startbildschirm/main.js` → `CHARACTERS` (Name in Großbuchstaben, Rolle, `x`-Platz, `timeOffset`, Werte, Bio; `mesh: true` bei Mesh-Figuren) und `PLAYABLE`.
4. Lange Namen: `#c-name.long` (>6 Zeichen) und `.xlong` (>9) in `startbildschirm/ui.css` greifen automatisch.

## 4. Im Browser prüfen

Dev-Server `sensing-space` (Port 5177) starten → `/startbildschirm/` → Figur auswählen → BEREIT → im Spiel laufen/rennen.
Konsole muss fehlerfrei sein (insbesondere keine Meldung `skin/splat count mismatch`). Screenshot von Startbildschirm und Spiel zeigen.

## 5. Hochladen

Große Dateien laufen über Git LFS (`.gitattributes` deckt .glb/.ply/.bin ab). iCloud-Duplikate (`… 2.glb`) nie mit committen. Branch + Pull Request für Luca.

## Bekannte Fallen

- **Gelenk-Reihenfolge**: three.js nimmt `skeleton.bones` in der Reihenfolge der GLB (`skins[0].joints`), nicht der Vorlage. Skin-Indizes deshalb erst nach dem Export schreiben (macht `figur_bauen.py`). Falsche Reihenfolge = Kopf hängt am Oberarm („Flügel“, „Geister-Gesicht“).
- **Mitte der Figur** aus den Beinen bestimmen, nicht aus den Füßen (Bodenreste/ungleich dichte Füße verschieben sonst alles um ~10 cm; dann sitzen Wirbelsäule und Kopf-Knochen neben dem Körper).
- `--art scan` + `--arme a`: Haut zwischen Arm und Rumpf (Schwimmhaut) wird noch **nicht** automatisch geschnitten – beim Stolpern sieht man Lappen unter dem Arm. Das alte `figuren_rig/daunenjacke_bauen.py` (Schritt 3b, nur lokal bei Mohammad) hat dafür eine Lösung, die noch zu übernehmen ist.
- Hände/Saum können die Bodenfarbe tragen (oranger Flurboden) – sichtbar, aber nicht störend; bei Bedarf Splats nahe Boden mit Bodenfarbe entfernen.

- **Scan-Qualität entscheidet**: Hände in Taschen lassen sich nicht nachträglich herausholen; Gegenstände in der Hand verlängern den Arm (Länge wird auf 0,76 m gedeckelt); Boden-Reflexe färben Hände/Schuhsohlen.
- Splat-Szenen haben eine Hülle aus Hintergrund-Splats bei Radius ~240 – nie über den ganzen Datensatz mitteln, immer um die Person herum arbeiten.
- numpy auf macOS meldet bei `@` Fehlalarme („divide by zero in matmul“) – sind im Werkzeug unterdrückt.
- Blender 5: Aktionen haben Slots/Channelbags (`action.layers[0].strips[0].channelbags`), Posen müssen QUATERNION sein.
- Zu Anfang sicherstellen, dass die Datei-Größe im Spiel passt: Splat-PLY mit SH Grad 1 ≈ 116 Byte je Splat.

## Rezepte (bisher gebaute Figuren)

| Figur | Quelle | Befehle |
|---|---|---|
| trainingsjacke | `Bothfeld-Vahrenheide-3.ply` (Flur-Szene, 2 Personen; ausgeschnitten: `figuren/trainingsjacke/jacke_splats_roh.ply`; Fotos: WhatsApp 14.23.32–14.23.36 (11)) | `ausschneiden … --zentrum " 0.17,-0.40,0.01" --oben -y --groesse 1.80` → `figur_bauen.py --id trainingsjacke --art splats --modus splat --arme a` |
| (frei) | `Bothfeld-Vahrenheide-2.ply`: zweite Person, schwarzes T-Shirt, kurze Locken, braune Stiefel | `--zentrum " -0.05,0.32,-0.135" --oben -y` – gut nutzbar, nackte Unterarme etwas fleckig |
| trainingsjacke hybrid (in Arbeit) | `figuren/trainingsjacke/figuro_trainingsjacke.stl` + `figuren/trainingsjacke/jacke_splats_roh.ply` | `figur_hybrid.py --id trainingsjacke --stl … --farbe …` |
| jackemesh (Test) | `figuro-19a5….stl` + Farbe aus `trainingsjacke`-Splats | `--art stl --farbe jacke_splats_roh.ply --modus mesh --arme a` – Abstand zum Scan nach Ausrichtung ~1 cm, ~20 % der Fläche > 3 cm daneben (KI-Proportionen) |
| daunenjacke | `KIRI Person Daunenjacke_mesh.ply` | `--art scan --modus mesh --arme a` (ursprünglich mit eigenem Skript gebaut) |
| bv9 „Lederjacke" | `Bothfeld-Vahrenheide (9).ply` | `ausschneiden … --zentrum "0.164,-0.2,0.02" --oben -y` → `figur_finger.py --id bv9 --voxel 0.004 --schliessen 2` (Finger verschmolzen → Vorlage + geometrische Gewichte) |
| bv10 „Locken" (jetzt figuro_bv10.stl + Scan, gang.py) | `Bothfeld-Vahrenheide (10).ply` | `--zentrum "0.349,0.0,-0.019" --oben -y`, danach 180° um z drehen (Blick war verkehrt), orange Bodenreflexe bis Knie entfernt → `figur_finger.py --id bv10 --voxel 0.004 --schliessen 2` (5+5 Finger) |
| bv11 „Boots" (jetzt figuro_bv11.stl + Scan, gang.py) | `Bothfeld-Vahrenheide (11).ply` | `--zentrum "-0.106,0.3,-0.129" --oben -y` → `figur_finger.py --id bv11` (5+5 Finger) |
| mohammad | `KIRI Person Weste_mesh.ply` | `--art scan --modus splat --arme taschen` (ursprünglich mit eigenem Skript gebaut) |

**Stand 2026-11-19:**
- bv10 (Luca 2) und bv11 (Mo) werden aus figuro-STL + Scan gebaut: `figur_stl.py -- --id <id> --out figuren/<id>/stl [--saum_hinterkopf]`
  (STL als Hülle/Skelett/Hände, Scan-Splats unverändert, Schwebeteile >2,2 cm raus, Lücken-Splats nur mit Farbe derselben
  Körperregion, Hände aus der STL mit Hautfarbe vom Unterarm). bv9 (Luca 1) weiter `figur_finger.py` (kein STL).
- Danach `haende_proportion.py -- --id <id> --out <ordner>` (Hand höchstens 0,105 x Körperhöhe) und dann `gang.py`.
- Schultergelenk höchstens 0,095 H neben der Mitte, ~5 cm innerhalb der Deltamuskel-Außenseite (skelett.py).
- mocap.py: Schlüsselbein übernimmt nur die Schwingung um die mittlere Haltung (halb so stark) – sonst zog die T-Pose der
  Aufnahmen die Schultern beim Gehen hoch.
- Vor dem Export im Live-Blender keine Objekte der Figur ausblenden (sonst exportiert gang.py eine leere GLB: KeyError 'skins').
- Startbildschirm-Auswahl vorerst nur LUCA 1 (bv9), LUCA 2 (bv10), MO (bv11); übrige Figuren in WEITERE_FIGUREN (startbildschirm/main.js).

**Stand 2026-11-19 nachmittags – maßgeblich (ersetzt die STL-Variante):**
- Nutzer: STL-Variante von LUCA 2/MO sah schlechter aus (Schultern zu eng, Hautfarbe der STL-Hände/Lücken wie rosa Fell). Alle drei
  Figuren wieder **nur aus dem Scan** (`figur_finger.py --voxel 0.004 --schliessen 2`), Ausgabe bv9 → `build/`, bv10/bv11 → `scan/`.
  `figur_stl.py`/`stl/` nicht mehr ins Spiel übernehmen.
- Hülle: zusätzlich **grob geschlossen** (doppelte Voxel, 3 Voxel weiten+schrumpfen, Splats mit Deckkraft > 0,1, nur über 9 cm Höhe)
  – dünn belegte nackte Unterarme (bv10 links) und schwarze T-Shirts (bv10 Brust, Tunnel durch den Rumpf -> Wirbelsäule zickzack)
  reißen sonst auf. Unter 9 cm nicht, sonst wird der orange Bodenreflex zwischen den Füßen Teil des Körpers (Streifen beim Gehen).
- Schultergelenk 0,098–0,11 H neben der Mitte (wie LUCA 1, ~18 cm); 0,082–0,095 H war sichtbar zu eng.
- Arm-Verfolgung überbrückt Lücken bis 26 cm und läuft am Ende im 7-cm-Zylinder bis zur Fingerspitze weiter.
- Ablauf headless (Live-Blender des Nutzers nicht anfassen): Bau + `haende_proportion.py` + Blend speichern, dann `gang.py` auf der
  gespeicherten Blend + Blend speichern. `haende_proportion.py` nie zweimal auf dieselben Splats (skaliert sonst doppelt) – Blend und
  Splats müssen zusammenpassen (bv9: Splats aus c3f7693 + Blend vom 18.11. neu durchgerechnet).
- gang.py: **Hände ausrichten** (Handfläche zum Oberschenkel, 60 % Unterarm-Drehung + Rest Handgelenk, max. 45°) im Mocap-Gehen/Laufen
  und im Stand; Finger locker gekrümmt, gescannte verschmolzene Finger mit 55 %. **Idle = Kontrapost** (Gewicht links, rechtes Bein
  locker vor/außen, Becken verschoben und auf der Spielbeinseite gesenkt, Arme hängen neben dem Oberschenkel). HeadTilt_L/R werden als
  eigene Idle-Varianten aufgenommen, Carlos' `Pockets` wird gelöscht (passte nicht zu freien Armen).
- Prüfbild headless: Aktion auf das Rig, Workbench vorn/seitlich (Skript-Muster im Scratchpad `render_frames.py`), Skelett über Hülle plotten.

**Stand 2026-11-19 abends – gilt (ersetzt den Nachmittags-Absatz für bv10/bv11):**
- Nutzer: Scan-Hülle verwächst die Arme mit dem Rumpf und lässt Schwebepunkte stehen -> **LUCA 2 (bv10) und MO (bv11) wieder auf
  dem figuro-STL** (`figur_stl.py`, Ausgabe `figuren/<id>/stl/`, bv10 mit `--saum_hinterkopf`): STL = Hülle, Skelett, Gewichte
  (Arme frei vom Rumpf), Scan-Splats > 2,2 cm außerhalb weg.
- **Scan-Hände bleiben** (neu Standard). Die alten hautfarbenen STL-Hand-Splats wirkten wie rosa Fell -> nur noch mit `--stl_haende`.
  Löcher (auch an den Händen) = Median der nächsten deckenden Scan-Splats derselben Körperregion.
- Schultern über skelett.py 0,098–0,11 H (bv10 0,177 m, bv11 0,18 m). Danach `haende_proportion.py` + `gang.py` (Hände zum Oberschenkel,
  Kontrapost-Idle). LUCA 1 (bv9) bleibt `build/` (figur_finger, kein STL).
- Headless-Lauf: Scratchpad-Muster `bau_stl.py` (figur_stl -> haende_proportion -> Blend speichern -> gang -> Blend speichern).
- **Anschmiegen (figur_stl.py, Standard):** nach dem gelenkweisen Ausrichten wird die STL-Fläche entlang der Normalen an den Scan
  gezogen (Median der Normalabstände naher Scan-Punkte derselben Körpergruppe, -2..+5 cm, geglättet; Hände bleiben wie im STL).
  figuro schätzt Proportionen – bei MO lagen vorher 12 % der Rumpf-Splats > 2 cm außerhalb und wurden mit den Schultern
  weggeschnitten (Schultern zu eng, Körperbau komisch); danach 1,2 %. Abschalten: `--ohne_anschmiegen`.

## Nachbessern fertiger Figuren (Stand 2026-11-22)

- **Arm/Rumpf hart trennen** (`scripts/arm_rumpf.py`, genutzt von `stoff_bv12.py`): unterhalb der Schulterkappe gehört jeder Splat ganz
  zum Arm oder ganz zum Rumpf – gemischte Gewichte zwischen Ärmel und Mantelflanke spannen sonst eine Schwimmhaut („Arme angewachsen“).
  Wo der Scan eine Lücke zwischen Ärmel und Flanke zeigt, trennt allein die Lücke; sonst max. 6–8,5 cm medial der Armachse.
  Fertigen Skin nachträglich trennen: `Blender -b <ordner>/<id>.blend --python scripts/arm_nachtrennen.py -- --id <id> --out <ordner>`.
  Mit `--mesh` auch das Füll-Mesh (wird unter den Splats gezeichnet): Gewichte hart trennen, Brücken-Dreiecke zwischen Arm und Rumpf
  entfernen, Öffnungen getrennt schließen, GLB neu exportieren.
- **Mantel-Flügel weg** (`scripts/fluegel_weg.py`, bv12): Mantelflanke unter den Armen auf eine gerade Mantellinie und so weit zurück,
  dass die Ärmel in Steh-/Geh-Pose Platz haben (max. 5 cm, nicht an der Achsel). Splats/Mesh werden verschoben, nicht gelöscht (Textur bleibt).
  Danach Armwinkel in `gang_bv12.py`: Stehen `--arm_abd_idle 0` (~10° gesamt), Gehen `--arm_abd 6`, Laufen `--arm_abd_run 16` + Unterarme
  nach außen (`--unterarm_aus_walk 8`, `--unterarm_aus_run 22`). Reihenfolge: gang_bv12 -> fluegel_weg (braucht die neuen Clips).
- **Nur Atmen/Kopfneigen neu** (Gehen/Laufen bleiben): `Blender -b <id>.blend --python scripts/gang.py --python-expr "import bpy; bpy.ops.wm.save_mainfile()" -- --id <id> --out <ordner> --nur_idle`
  (bv12: `gang_bv12.py`). Atmung: 1 Atemzug je 4-s-Clip; Kopf im Stand voll stabilisiert (vorher 1 Atemzug/s + Gegennicken = wackelig).
- **Splat-Ausreißer** (`scripts/figur_nachbessern.py <in.ply> <out.ply> --skin <id>_skin.bin --joints <id>_skin.json`): helle/hautfarbene
  Flecken im Haar am Hinterkopf zur Haarfarbe, schwach deckende Streupunkte ohne Nachbarn ausblenden, extreme Arm-Sprenkel halb zum
  Nachbar-Median. Splat-Anzahl bleibt (Skin passt). Angewendet auf bv10/bv11.
- **Durchscheinende Stellen schließen** (`scripts/luecken_fuellen.py`): Körperfläche (Füll-Mesh) abtasten, wo kein deckender Scan-Splat
  innerhalb 1,2 cm liegt, neue Splats (Farbe vom nächsten Scan-Splat, Gewichte von der Fläche) anhängen; Kopf/Hände bleiben aus.
  Nötig, sobald das Füll-Mesh verändert wurde (Schnitt/Verschieben) – vorher hat es die dünnen Scan-Stellen (Mantelrücken) verdeckt.
  bv12: 29 207 neue Splats. Prüfen mit `srender.py … --bg 1,1,1` (weißer Hintergrund zeigt jedes Loch).
- Füll-Mesh-Deckel nie weiß lassen (`arm_rumpf.farben_flicken`), Splat-Größen beim Verschieben nicht verkleinern.
- `figur_nachbessern.py` kann außerdem Kleidung: helle Reflex-Sprenkel auf Stoff halb zum Nachbar-Median (dunkle nie – schwarzes Shirt ist
  echt dunkel) und Rückseiten je 10-cm-Band zur Vorderseite abdunkeln (Gegenlicht), nie aufhellen. Graue Flecken im `srender`-Bild auf
  schwarzen Shirts sind Transparenz (grauer Hintergrund), im Spiel liegt das dunkle Füll-Mesh dahinter. Teilschritte mit `--ohne kopf,streu,arme,kleidung,rueckseite`.
- **Nackte Arme wie in der Vorschau** (`figur_nachbessern.py`, Schritte `arm_sh`, `arm_kontur`, `arm_rund` + `luecken_fuellen.py --nur_arme`):
  Hautsplats im Scan sind oft papierdünne lange Ellipsen – `srender.py` zeichnet sie als runde Scheiben (sieht gut aus), das Spiel als echte
  Ellipsen (Schuppen, Lücken, milchig). Darum Arm-/Hand-Splats rund machen (0,8 x größte Achse, 1,5–8 mm), SH-Rest aus (orange Ränder),
  überstehende Fransen ausblenden, Lücken in Scan-Hautfarbe füllen (ohne Hände). Angewendet auf bv10/bv11. Immer im Startbildschirm gegenprüfen,
  nicht nur mit srender.

## Saubere Hände und Arme (bv10/bv11, Stand 2026-11-22) – so prüfen: Startbildschirm, Figur bildfüllend (camera.setViewOffset), vorn/hinten
Reihenfolge je Figur (Kopie, dann einspielen):
1. `figur_nachbessern.py … --nur arm_sh,arm_dicke,arm_kontur,kopf` (vom Original-Scan) + `luecken_fuellen.py --nur_kopf_hinten`
2. `stl_haende.py` (figuro-STL: ganzer Körper per ICP mit Maßstab aufs Füll-Mesh, je Hand starr nachjustiert, ab Handgelenk geschnitten,
   kein Voxel-Remesh – das zerstört die Hand) -> `haende_einsetzen.py` (Scan-Hände aus, Haut-Splats auf STL-Hand, Hand starr am Handknochen,
   Füll-Mesh-Hand ersetzt, GLB neu)
3. (veraltet, Skript liegt in archiv/skripte_alt/) `knochen_dump.py` -> `arm_rohr.py` (Arm vom Ärmelsaum bis Handgelenk als geglättete Ellipsen-Querschnitte aus dem Scan, dicht mit
   Hautsplats in Scan-Farbe, Gewichte vom Scan) -> `fuellmesh_arme_weg.py --saum_L/R` (Werte aus dem arm_rohr-Bericht): das Voxel-Füll-Mesh
   ist an den Armen dicker/zackiger und war die eigentliche Ursache der fransigen Arm-Kontur im Spiel.
Nicht verwenden: `arm_rund` (Finger werden Klumpen), `streu` (löscht Punkte am Rücken), Metaball-/Primitiv-Hände (`hand_bauen.py`, archiviert – sehen nicht echt aus).
- **Stand 2026-11-22 abends (ersetzt arm_rohr):** ganze Arme aus dem figuro-STL: `stl_haende.py --saum_L/--saum_R <m>` (Schnitt ab Ärmelsaum,
  Auswahl nur nahe der Armknochen < 8,5 cm, sonst schneidet es Rumpfteile mit) -> `arme_einsetzen.py --saum_L/R` (Haut-Splats in Scan-Farbe,
  Gewichte Oberarm/Unterarm weich, Hand starr; Füll-Mesh ersetzt). Prüfen im Live-Blender 5.3: PLY-Splats werden nativ als Gauß-Punktwolke
  importiert; `pose_helfer.py` (laden/posieren) posiert sie mit dem echten Skin -> `look` mit 6 Ansichten (Rig sichtbar lassen!).

## Bewegungs-Clips (Stand 2026-11-23): Sprung, Geländer, Rutschen, Schleichen
- Posen in `scripts/sprung_posen.py` (wird von gang.py/gang_bv12.py geladen): `<id>_Jump` (Laufsprung, Zeit kommt im Spiel aus dem
  Sprungzustand: 0–0,2 Ausholen, 0,2–0,72 Flug aus vy, 0,72–1 Landung), `<id>_RailHop_R/L` + `<id>_RailSit_R/L` (Geländer: Gesäß auf
  dem Rohr 0,6 m über der Wurzel, Rohr 12 cm zur Rohrseite, Figur schaut entlang des Rohrs; R/L = Treppe rechts/links),
  `<id>_Slide` (Boden-Rutschen, Schleife), `<id>_Sneak` (geduckter Gang, gleiche Phase wie Walk).
- Nur diese Clips neu aufnehmen (Gehen/Laufen/Idle bleiben):
  `blender -b <id>.blend --python scripts/gang.py -- --id <id> --out <ordner> --nur_bewegung --ohne_mocap` (bv12: gang_bv12.py),
  danach GLB nach `web/assets/<id>/` und `startbildschirm/assets/` kopieren.
- Im Live-Blender per exec: nach `open_mainfile` im selben Aufruf schlägt der glTF-Export am Kontext fehl → Export in eigenem Aufruf.
- Behobener Fehler: IK-Streckung + Matrix-Kopie im Arm-Abduktions-Wrapper schrieb Skalierung in die Knochen (Unterarme bis 2,8×);
  jetzt `use_stretch=False` und `pb.scale` wird je Bild zurückgesetzt.
- Spiel (`web/js/carlos.js`): genau ein Bewegungs-Clip überlagert die Fortbewegung (`clipOv`); die alten prozeduralen Ebenen
  (Luft-Tuck, Rutsch-Pose, Hocke, applySitz) greifen nur noch, wenn die Clips fehlen.
- **Behoben 2026-11-23 (Schleichen/Deckung/Sprung sahen bei allen Figuren verdreht aus):** (1) `E(pitch=+)` aus gang.py kippt in
  Wahrheit nach HINTEN – sprung_posen.py nutzt jetzt `_EV` (Vorzeichen gedreht): Schleichen/Sprung lehnen vor, Rutschen/Geländer zurück.
  (2) Blenders IK beugt Knie/Ellbogen in Richtung des winzigen Knicks der Ruhepose (Scan-Skelette: zufällig nach hinten/außen) ->
  X-Beine. Alle Bewegungs-Clips laufen jetzt durch `ik_anwenden()` (analytische Zwei-Knochen-IK in der Ebene Gelenk–Ziel–Pol,
  Scharnier = lokale X-Achse). (3) Neuer Clip `<id>_Crouch` (geduckt stehen); carlos.js mischt Crouch (Stand) und Sneak (Gang)
  nach der Hocke (stehende Deckung hocke 0,15 bleibt aufrecht). Clips in fertige GLBs einsetzen ohne Mesh anzufassen: Scratchpad-
  Muster `glbmerge.mjs` (Animationen per Knotenname aus neuer GLB übernehmen).
- **Stand (Idle/Kopfneigen) ebenfalls analytisch (2026-11-23 nachmittags):** Blender-IK gab im Stand 15–26° Kniebeugung nach
  hinten/außen (O-Beine, Gesäß verdreht) bei allen Figuren. gang.py/gang_bv12.py rufen jetzt `idle_ik()` (sprung_posen.py): Becken so
  hoch, dass das stärker gebeugte Knie ~6° hat, Knie nach vorn, Ellbogen nach hinten. Neu aufnehmen mit `--nur_idle --ohne_mocap`.
- bv9 (figur_finger, Heat-Gewichte) hatte Unterarm/Hand-Gewichte auf Hüfte/Gesäßtasche (rechts ~3000 Splats) -> Beule am Hintern beim
  Armschwung. Behoben mit `arm_nachtrennen.py --mesh` (Splat-Skin + Füll-Mesh getrennt; Füll-Mesh danach 26 offene Kanten am Schnitt).

## Grappler-Clips (Stand 2026-11-25)
- `scripts/grappler_posen.py` (von gang.py/gang_bv12.py nach sprung_posen.py geladen): Aim, Fire, Hang (Pendelphase), Reel, Release, Flip,
  Land, Roll, Ledge – Spezifikation und Spiel-Schnittstelle in `pipeline/grappler/BEWEGUNG.md`.
- Nur diese Clips neu: im Live-Blender die Figuren-Blend öffnen, `gang.py -- --id <id> --nur_grappler --ohne_mocap` per Timer ausführen
  (bv12: gang_bv12.py; Stoff läuft nicht zyklisch: erst auf Bild 0 einschwingen), Rig + Spiel-Mesh als GLB exportieren und mit
  `node pipeline/grappler/glb_clips_einsetzen.mjs` in die fertige GLB einsetzen (Mesh/Skin/alte Clips bleiben; Ruhelage wird verglichen).
- Bausteine: `rumpf()` verteilt Biegung über Becken + 3 Wirbel + 3 Halswirbel, `schluessel()` hebt/schiebt das Schlüsselbein,
  `bein_w()` Beine aus Hüft-/Kniewinkeln, `am_seil()` dreht die Figur um die Faust, bis der Schwerpunkt darunter hängt, `faust()` schließt
  die Finger (gescannte Finger 80 %), `_spline()` monotone Catmull-Rom-Kurve zwischen Schlüsselposen, Beine/Arme laufen 0,03–0,07 nach.
- Prüfen: Splats mit `pose_helfer.py` posieren, Seil-Hilfsobjekt in Seilrichtung, `look` von 6 Seiten; Bilder `screenshots_2026-11-23/grappler_blender_*`.
