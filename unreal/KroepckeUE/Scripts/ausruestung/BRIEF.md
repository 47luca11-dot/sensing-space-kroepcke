# Ausrüstung – gemeinsame Vorgaben für alle Gegenstände (09.12.2026)

Spiel: realistisches Stadt-Spiel am Kröpcke (Hannover), Unreal 5.8, Figuren sind 3D-Scans echter Menschen.
Ausrüstung wird im Spielverlauf gesammelt und von allen Figuren getragen. Stil: glaubwürdige Near-Future-Ausrüstung,
wie echtes Outdoor-/Industrie-Gerät (Arc'teryx/Black Diamond/Petzl trifft Rüstungsindustrie-Prototyp): matte
Kunststoffe, eloxiertes Aluminium, Gurtband, Schnallen, Schrauben, Kabel, Warnaufkleber-Flächen. Kein Spielzeug-, kein
Sci-Fi-Glanz-Look, keine Fantasie-Formen. Maßstab und Mechanik müssen real funktionieren können.

## Referenz
- `Scripts/ausruestung/ref/luca1_rest.blend`: `bv9_mesh` (Scan-Körper LUCA 1, 1,80 m) + `bv9_rig` (Rigify-Knochennamen) in
  Ruhepose. Meter, Z oben, **Figur blickt nach −Y**, linke Körperseite = +X. Arme hängen schräg (A-Pose).
- Knochen (Kopf → Spitze, Welt): spine (Becken) z 0,91 | spine.003 (Brustkorb) (0,0.04,1.32)→(0,0.005,1.49) |
  spine.006 (Kopf) (0,−0.05,1.64)→(0,−0.056,1.71) | forearm.R (−0.30,−0.04,1.12)→(−0.44,−0.08,0.90) |
  shin.L (0.12,−0.02,0.50)→(0.17,−0.02,0.08) | foot.L (0.17,−0.02,0.08)→(0.20,−0.17,0.025). Rechts = gespiegelt (−X).
- Rumpf bei z 1,30: x ±0,20, y −0,17 (Brust) … +0,12 (Rücken).

## Was abgeliefert wird
- Ordner `Scripts/ausruestung/<gegenstand>/`:
  - `bau_<gegenstand>.py` – baut alles reproduzierbar: `"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b ref\luca1_rest.blend --python bau_<gegenstand>.py -- <ausgabe.blend>`
  - `<gegenstand>.blend` – Collection `AUS_<Gegenstand>` mit allen Teilen, sonst nur die Referenz.
  - `vorschau_*.png` – 3–4 Ansichten (vorn, seitlich, 3/4 hinten, Nahaufnahme) MIT Körper, EEVEE, 1200 px, gutes Licht.
- Jedes Teil ist ein eigenes Objekt mit Custom Property `knochen` = Name des Knochens, an dem es starr hängt
  (Objekte NICHT parenten, Transformationen angewandt, Lage in Weltkoordinaten passend an LUCA 1 in Ruhepose).
- Abstand zur Körperoberfläche 3–8 mm (nichts steckt im Körper; mit BVH-Abstandsprüfung nachweisen und im Bericht nennen).
- Polygonbudget je Gegenstand 15–45k Dreiecke; echte Fasen (Bevel-Modifier anwenden), Weighted Normals, glatt schattiert,
  keine kaputten Normalen, UVs (Smart UV Project reicht). Modifikatoren am Ende anwenden.
- Materialien NUR aus dieser Liste (Principled BSDF, Namen exakt so – Unreal stellt sie über den Namen ein):
  | Name | Look |
  |---|---|
  | Aus_Metall_Dunkel | dunkel eloxiertes Alu/Stahl, Base 0.05, Metallic 1, Roughness 0.35 |
  | Aus_Metall_Hell | gebürstetes Alu, Base 0.6, Metallic 1, Roughness 0.28 |
  | Aus_Polymer | matter schwarzgrauer Kunststoff (Nylon/PA12), Base 0.03, Roughness 0.62 |
  | Aus_Polymer_Grau | warmgrauer Kunststoff, Base 0.18, Roughness 0.55 |
  | Aus_Gummi | Gummi/Elastomer, Base 0.02, Roughness 0.85 |
  | Aus_Gurt | Gurtband/Textil, Base 0.04, Roughness 0.9 |
  | Aus_Carbon | Carbon, Base 0.02, Metallic 0.2, Roughness 0.25 |
  | Aus_Akzent | Signal-Orange (1.0, 0.33, 0.06), Roughness 0.5 – sparsam (Griffe, Warnflächen, Zuglaschen) |
  | Aus_Glas | getöntes Visier/Linse, Base 0.02, Roughness 0.05, Transmission 0.6 |
  | Aus_Leucht | Status-LEDs/Lichtleiter, Emission Cyan (0.5, 0.85, 1.0) Stärke 6 |
  | Aus_Duesenglut | nur Düsen-Inneres, Emission (1.0, 0.45, 0.12) Stärke 8 |
- NICHT benutzen: das Blender-MCP / den Live-Blender (der gehört der Hauptsitzung), Unreal, andere Ordner als den eigenen.
- Bericht am Ende (kurz): Dateien, Teileliste mit Knochen + Dreiecke, kleinster Körperabstand je Teil, offene Punkte.
