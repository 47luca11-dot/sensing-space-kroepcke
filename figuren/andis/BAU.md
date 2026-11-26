# ANDIS – Bau (Stand 2026-11-25)

Neuer Scan vom 23.11.2026 (SplatKing, iPhone-LiDAR, 157 Fotos) ersetzt die alte Andis-Figur.
Rohdaten, Training und Zwischenstände liegen außerhalb des Repos in
`Claude Code/pipeline/scans/andis_lidar_20261123/` (dort `LOG.md` mit allen Zahlen).

## Kette

1. **Splat trainieren** (Spirula): `sfm auto` (148/157 Bilder, 0,67 px) → `sfm merge --metric-positions` auf die ARKit-Kamerazentren
   (Meter, RMS 1,5 cm) → `train --quality high --cap-max 1000000` (1,5 Mio. lief auf 8 GB VRAM in OOM).
2. **Freistellen**: Box um die Figur + Boden per Farbe + größte Voxel-Komponente, dann Personenmasken je Foto (GrabCut) und
   alle Splats weg, die in ≥ 15 % der Fotos neben der Person landen → 231 188 Splats, Größe echt gemessen 1,777 m.
3. **In den Figurenrahmen** (Z oben, Blick −Y, Füße z = 0) mit `splat_werkzeug.transformieren` → `andis_person.ply`.
4. **Figur** wie LUCA 1 (Skill `figur-einbauen`, Skripte aus `.claude/skills/figur-einbauen/scripts/`):
   ```
   blender -b --factory-startup -P vorlage_aus_bv9.py -- web/assets/bv9/bv9.glb <tmp>/vorlage_person1.glb
   blender -b --factory-startup --python figur_finger.py -- --id andis --quelle figuren/andis/andis_person.ply --out <build>
           --voxel 0.004 --schliessen 2 --carlos <tmp>/vorlage_person1.glb --skelett_von bv9
   blender -b <build>/andis.blend --python haende_proportion.py --python-expr "import bpy; bpy.ops.wm.save_mainfile()" -- --id andis --out <build>
   blender -b <build>/andis.blend --python gang.py          --python-expr "…save_mainfile()" -- --id andis --out <build>
   blender -b <build>/andis.blend --python arm_nachtrennen.py --python-expr "…save_mainfile()" -- --id andis --out <build> --mesh
   blender -b --factory-startup <build>/andis.blend --python skripte/loecher_schliessen.py --python-expr "…" -- --id andis --out <build>
   blender -b --factory-startup <build>/andis.blend --python skripte/mesh_bereinigen.py   --python-expr "…" -- --id andis --out <build>
   python figur_nachbessern.py <splats> <out> --skin … --joints … --nur kleidung,kopf,rueckseite
   python skripte/glanz_daempfen.py <in> <out> <skin.bin> <skin.json> <skill-scripts> 0.65 24
   ```
   - Clip-Vorlage = LUCA 1 (`bv9.glb`, Aktionen auf `person1_*` umbenannt). Der alte Carlos (`person1.glb`) wird nicht mehr verwendet.
   - `--skelett_von bv9`: Ohne diese Option lief die Arm-Verfolgung rechts in die Jacke (Daunenärmel liegen bis Ellbogenhöhe an),
     die Hand saß auf Hüfthöhe und beim Gehen schwang ein „Flügel“ aus Jacke mit. Mit LUCA-1-Proportionen ist das Skelett symmetrisch.
   - Finger im Scan verschmolzen → Hand-Vorlage (wie bei LUCA 1).
   - `arm_nachtrennen --mesh` hinterließ 32 offene Kanten, 6 Kanten mit > 2 Flächen und ~850 Drahtkanten → `loecher_schliessen.py` +
     `mesh_bereinigen.py`: Füll-Mesh jetzt **0 offene, 0 nicht-mannigfaltige Kanten**, ein Teil.
   - **Füll-Splats entfernt** (Bau 5 761 + `luecken_fuellen` 12 606): Auf der glänzenden schwarzen Daunenjacke wirkten die flachen,
     voll deckenden Füll-Splats als graue Tarnflecken. Ohne sie (nur Scan-Splats, dunkles Füll-Mesh darunter) sieht die Jacke echt aus.
     Splats und Skin auf die 208 305 Scan-Splats gekürzt.
   - `glanz_daempfen.py`: eingebackene Glanzlichter auf Stoff (Rumpf/Arme/Beine, nicht Kopf/Hände) zu 65 % zum lokalen Median.

## Ergebnis

61 Knochen (mit Fingern), 14 Clips wie LUCA 1 (Walk/Run aus Motion-Capture, Kontrapost-Idle, HeadTilt, Jump, Rail*, Slide, Sneak,
Crouch, Stumble), GLB 3,3 MB, 297 543 Splats (SH Grad 3), Skin in GLB-Gelenkreihenfolge.

**Gesicht (25.11.)**: in einer eigenen Sitzung geschärft (Protokoll `pipeline/scans/andis_lidar_20261123/LOG.md`, Abschnitt „Gesicht“; Körper bit-identisch).
`andis_person.ply` = diese Version (323 603 Splats). Neu gebaut mit `skripte/bau_kette.sh <person.ply> <build>` → 297 543 Scan-Splats.
`mesh_bereinigen.py` löst jetzt auch Sanduhr-Ecken auf (Füll-Mesh 0 offene / 0 nicht-mannigfaltige Kanten; an den Arm-Schnitten flache Deckel, unter den Splats).

**Hände (25.11.)**: Die Scan-Hände waren löchrig. `skripte/haende_anpassen.py` legt die Handform aus dem figuro-Modell von LUCA 2
(`figuren/bv10/figuro_bv10.stl`, Maßstab aus Andis' Handlänge 18,9 cm) per ICP auf seine hautfarbenen Scan-Splats; danach setzt
`haende_einsetzen.py` (Skill) die geschlossenen Hand-Meshes mit Haut-Splats in Andis' Scan-Farbe ein und blendet die Scan-Hände aus.
Schritte 10–12 in `skripte/bau_kette.sh`.

**Scharf (25.11.)**: Das erste Training verteilte 1 Mio. Splats auf die ganze Unterführung, für Andis blieben ~230 000.
Neu trainiert nur auf ihn (Personenmasken, 1,5 Mio. Splats, volle Auflösung, 60 000 Schritte), freigestellt, Gesicht 2 eingesetzt
(`LOG.md`, Abschnitt „Scharf“). Splat-Größe Median Rumpf 3,4 → 1,6 mm, Beine 4,4 → 1,8 mm.
`andis_person.ply` = diese Version (808 391 Splats). `bau_kette.sh` → 790 317 Scan-Splats + 17 208 Hand-Splats = **807 525 Splats**
(200 MB, lädt im Startbildschirm ~20 s; Rendern 2–3 ms pro Bild). Füll-Mesh 52 787 Ecken, 0 offene / 0 nicht-mannigfaltige Kanten,
61 Knochen, 23 Clips (gang.py erzeugt jetzt auch die Grapple-Clips).

**Fürs Spiel komprimiert (25.11.)**: Die 200-MB-PLY lud im Startbildschirm zu lange. Ausdünnen (`skripte/verkleinern.py`) und SH auf
Grad 1 kürzen machte das Gesicht sichtbar fleckiger, auch mit geschütztem Kopf – der feine Farbanteil steckt in SH 2–3.
Deshalb jetzt **SPZ** (`skripte/spz_schreiben.py`, Niantic-Format v2, gzip): alle 807 525 Splats, SH Grad 3, Position 12 Bit
Nachkomma, **15 MB statt 200 MB**, in der Nahaufnahme gleich wie die PLY. Spark erkennt SPZ am Dateiinhalt, deshalb heißt die Datei
in `web/assets/andis/` und `startbildschirm/assets/` weiter `andis_splats.ply` (kein Code geändert). Die echte PLY für die
Bau-Skripte liegt unverändert in `build/andis_splats.ply`.

**Gesicht im Spiel (25.11.)**: Im Spiel war das Gesicht verwaschen, obwohl der Splat scharf ist. Das Füll-Mesh liegt an Gesicht und
Kapuze bis ~4 cm vor den deckenden Splats, der Tiefenversatz `fillerPush` war 3 cm → das Mesh verdeckte die Splats. Lösung in
`web/js/carlos.js`: `andis: { …, push: 0.10 }`, `fillerPush = FIGURE.push ?? 0.03` (andere Figuren unverändert 3 cm). Mesh-Ecken
nach innen ziehen wurde verworfen (Restflecken an Auge/Wange, Ecken rutschten durch die Beine).
