# Atmosphäre-Modus als fotorealistische Stadt: gebackene Kacheln (Cycles-Lightmaps)

Seit 2026-11-23 zeigt `?atmo` die Stadt als **Flächen** statt als Punktwolke:

1. **Gebackene Kacheln** (`web/assets/city/nah/<kachel>/`): Original-Meshes und -Materialien der Stadtmodelle, Licht in
   Cycles gebacken (Himmelslicht mit Bounces/AO + indirektes Sonnenlicht). Direkte Sonne bleibt dynamisch (Tageszeit-Regler)
   mit Schattenkaskaden, im gebackenen Bereich zusätzlich eine feine Kaskade (~1,3 cm/Texel) nur aus den Kachel-Meshes.
2. **Übrige Stadt**: die normalen Sicht-Meshes (`world.js`) mit demselben Shader, Himmelslicht genähert (kein Bake),
   Schatten aus den Kollisions-Kaskaden. Übergang zu den Kacheln: komplementäres 4-cm-Weltraster in einem 10-m-Streifen.
3. **Punkte** nur noch dort, wo keine Fläche liegt (Bäume/Pflanzen, eigene Scans mit Flag „fein“) und jenseits der
   Mesh-Sichtweite (Horizont). Punkte auf Flächen verwirft der Punkt-Vertexshader per Tiefenvergleich (`uNahD`).

`?atmo&nonah` = alter reiner Punktwolken-Look.

## Backen

Headless, fasst den Live-Blender nicht an. Eine Kachel (alle Stufen):

```
"C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b --factory-startup -P pipeline/kroepcke_cycles/bake_nah.py -- \
   --tile k_172_0 --cx 172 --cz 0 --half 86 --rand 0 --d-boden 0.07 --d-wand 0.12 --d-dach 0.22 --samples 160
```

Mehrere Kacheln nacheinander (Raster 172 m, Kachel = ±86 m um die Mitte; bereits gebackene werden übersprungen, `NEU=1` erzwingt):

```
bash pipeline/kroepcke_cycles/bake_kacheln.sh                  # Kröpcke-Umkreis ~250 m + Hbf-Front
bash pipeline/kroepcke_cycles/bake_kacheln.sh 344 0 344 -172   # weitere Kachelmitten x z x z ...
```

Rest der Stadt nachbacken: Kachelmitten auf dem 172-m-Raster (x, z = k·172) um die gewünschte Gegend an
`bake_kacheln.sh` übergeben, z. B. Altstadt/Marktkirche (≈ −340…−170 / −170…170). Die Laufzeit liest
`web/assets/city/nah/index.json` und lädt alle Kacheln bis 900 m (Kachelrand) um den Start; das Gesamtrechteck der
Kacheln bestimmt den Übergangsstreifen (Kacheln möglichst rechteckig zusammenhängend backen).

Stufen (`--stage prep|uv|bake|export|all`, Zwischenstände `data/kroepcke_cycles/<kachel>_<stufe>.blend`):

- **prep**: alle Sicht-/„both“-GLBs aus `manifest.json` im Kontext (±136 m) importieren (Bäume/Pflanzen weg, ebenso Nur-Kollisions-Knoten
  `col_*`/`*_collision` wie in `world.js` – sonst stehen z. B. `KC_collision` und `col_Cafe_Kroepcke_Huelle` als flache weiße
  Hüllen vor den Fassaden, behoben 2026-11-25), gleiche
  Materialien zusammenlegen, auf die Kachel zuschneiden (Fläche gehört der Kachel ihres Mittelpunkts), Höhenraster als
  Boden dort, wo kein Boden-Mesh liegt (Kröpcke-Platz, Poly-Haven-Granit), Kollisionsgebäude bis 300 m als graue Verdecker.
- **uv**: Aufräumen (verkehrt orientierte Flächen umdrehen – Strahlen zum Himmel von Vorder-/Rückseite; Innenräume
  `KC Interior`, Unterseiten unter Straßenniveau und von parallelen Flächen < 6 cm verdeckte Flächen entfernen), Klassen
  Boden/Wände/Dächer, räumlich in Atlanten geteilt, eigene Lightmap-Inseln (Hauptrichtung der Normale, zusammenhängend,
  48-m-Raster) mit Regal-Packen bei fester Texelgröße (Blenders Smart-UV liefert auf diesen Daten kaputte UVs).
- **bake**: Cycles OptiX, je Atlas Position+Normale (1 Sample) für den Filter, dann
  `sky` = Diffus direkt+indirekt bei weißem Himmel (Radianz 1, keine Sonne) und `gi` = nur indirektes Sonnenlicht
  (Sonne Irradianz 1, Uhrzeit `--sonne`, Standard 15:30). Geometriegeführter À-trous-Filter (Position/Normale), WebP.
- **export**: GLB je Atlas (TEXCOORD_0 = Original-UV, TEXCOORD_1 = Lightmap), Meshopt mit 16-bit-UV/Position,
  `nah.json` je Kachel + Eintrag in `nah/index.json`.

Kodierung: `L = (Pixel/255)² · max` (sky max 1,25: 1 = freie waagerechte Fläche; gi max 0,6: Anteil der Sonnen-Irradianz).

## Laufzeit

`web/js/nahbereich.js` (Klasse `Nahbereich`), eingehängt in `web/main.js` (`renderPoints`: nach den Verdeckern,
vor den Punkten) und `web/js/atmo.js` (Punkt-Vertexshader verwirft Punkte auf Flächen; `VIS`/`COMP` behandeln
Alpha 2…2,45 als feste Fläche; Schattenkaskaden mit Kachel-Meshes, Kollision im gebackenen Bereich ausgespart).
Licht im Shader: `E = Sonne·(N·L·Schatten + L_gi·k) + Himmel(uSkyUp/uSkySide)·L_sky`, GGX-Glanz + Himmelsspiegelung
(Nässe), Glas spiegelt, nachts Fenster/Lampen wie bei den Punkten, danach dieselbe Luftperspektive (`aerial`).
Fehlersuche: `__game.pc.au.uNahDbg.value` = 1 Albedo, 2 Schatten, 3 L_sky, 4 L_gi, 5 Beleuchtung.

## Weg A mit belaubten Bäumen (2026-11-24)

- **Tageszeit fest 15:30**, alles Licht gebacken: `sky` + `gi` + **`sun`** (direkte Sonne, N·L × Sichtbarkeit mit Halbschatten,
  `lm_<k>_sun.webp`, `S = v² · 1,1`). Spiel: `atmo.lock(15.5)`, AgX; Shader-Define `USE_SUNLM` nimmt im gebackenen Gebiet die Sonne
  aus der Lightmap (Normal-/Detailkarten-Relief als Verhältnis N·L/N·L_geo), Live-Schatten nur noch im Randstreifen/außerhalb.
- **Bäume**: BlenderKit-Bäume des TIB-Renders (Feldahorn ×2, Mehrstamm) statt kahler Poly-Haven-Gerüste –
  `pipeline/kroepcke_cycles/baeume_bk.py` -> `web/assets/city/nah/baeume/` (README.md: Lizenz, Dateien). In der Bake-Szene setzt
  `add_tree_casters` dieselben Instanzen (Detailstufe `nah`, Blatt-Alpha) -> gesprenkelte Laubschatten in `sun`, Verdeckung in `sky`.
  Im Spiel (`nahbereich.js loadTrees`): nah < 16 m (volle Geometrie), mittel < 42 m, weit < 120 m, Impostor < 420 m (8 Ansichten),
  Schattenwerfer mit Blatt-Alpha (mittel < 45 m, weit < 170 m), Windschwung (`TREES.wind`), Gegenlicht durch Blätter, gebackene
  Kronen-Himmelssicht (`_AOV`).
- **PBR-Albedo im Bake**: `materialien.json` (Agent 2 / Texturen) – nur Regeln mit `mode: ersetzen` ändern die Albedo der
  Bake-Materialien (Farbbluten der Bounces), Box-Projektion `kachel_m`; gibt es `materialien_blender.py` mit `apply()/restore()`,
  wird das benutzt. Vor dem GLB-Export immer zurückgesetzt (Spiel behält die Original-Materialien, `pbr.js` legt PBR zur Laufzeit an).
- **Lauf**: `bash pipeline/kroepcke_cycles/bake_kacheln3.sh` – fertige Kacheln komplett neu (nur `--stage bake` aus `<kachel>_uv.blend`,
  wegen der neuen Baumschatten), dann Referenzbilder (`referenz_render.py` -> `screenshots_2026-11-23/wegA_blender_*.jpg`), dann
  restliche Kacheln vollständig. Kacheln mit `"baeume": "bk…"` in `nah.json` werden übersprungen (`NEU=1` erzwingt). Log
  `data/kroepcke_cycles/kacheln_log.txt`. Nur ein Cycles-Prozess gleichzeitig.

## Modus „Cycles-Punkte“ (2026-11-24): gebackene Kacheln als dichte Punktwolke

`?atmo&bakepunkte` (Taste P: Mesh → Punktwolke → Atmosphäre → Cycles-Punkte → Mesh). Code: `web/js/nahpunkte.js` (+ Worker
`web/js/nahpunkte_worker.js`), Einhängung in `web/main.js` (`bakeP.draw(camera)` direkt nach `nah.draw`). **Keine eigenen Daten**:

- Abtastung zur Laufzeit aus den geladenen Kachel-Meshes (eine Offline-Punktwolke mit 1,5–2 cm Abstand hätte bei ~1,6 Mio. m²
  Kachel-Oberfläche 4–7 Mrd. Punkte). Der Worker legt die Dreiecke im Umkreis 140 m in 8-m-Behälter (große Dreiecke > 1 m² geteilt)
  und erzeugt auf Anfrage Knoten eines LOD-Baums (additiv wie Potree): Ebene 0 = 64-m-Würfel mit 48 cm Punktabstand … Ebene 5 =
  2-m-Würfel mit 1,5 cm. Je Dreieck R2-Folge mit Rang ρ = (k + φ)/n → jedes Präfix ist gleichmäßig; der Vertexshader blendet Punkte
  je Abstand ein (ρ < (1,5 cm / s)², s = max(1,5 cm, `BP.kpx` px)). Punkt = 12 B (Uint16-Position im Knoten + ρ, Int8-Normale).
- Bäume: je Variante und Stufe (nah/mittel) eine nach ρ sortierte Punktmenge im Einheitsraum, Windschwung wie die Meshes.
- Farbe: aus dem fertig beleuchteten Atmo-Bild (rtMain-Kopie mit linearer Tiefe) an der Bildstelle des Punkts, nur bei passender
  Tiefe – identisch zum Flächenlicht von `nahbereich.js` (Lightmaps, PBR, Glanz, Luftperspektive), Licht-Änderungen dort wirken mit.
  Die Flächen bleiben darunter gezeichnet (Lückenfüller: kein Durchblick), Punkte liegen um ihren Radius davor, Alpha-Marker 2…2,45.
- Tuning zur Laufzeit: `__bp.BP` (`kpx`, `size`, `rim`, `jit`, `range`), `__bp.off = true` = Vergleich ohne Punkte,
  `__bp.stats()`.
- Kübelpflanzen (Welt-Meshes mit KEEP, z. B. Kröpcke-Bambus) bekommen noch keine Punkte: `world.js` gibt ihre CPU-Geometrie nach dem
  Upload frei (`releaseAfterUpload`), `nahpunkte.js` überspringt sie dann. Abhilfe bei Bedarf: dort für `?bakepunkte` die Freigabe
  auslassen (wie `KEEP_CPU` in `nahbereich.js`), kostet aber Arbeitsspeicher für alle Welt-Meshes.
- GPU-Kosten (RTX 5070, 1920×1080, Timer-Query, Median aus 7): Punkt-Durchgang ~7 ms bei ~4,9 M Punkten vor dem Verwerfen,
  Kopie < 0,5 ms; ganzes Bild 138 ms mit gegenüber 131 ms ohne Punkte.
