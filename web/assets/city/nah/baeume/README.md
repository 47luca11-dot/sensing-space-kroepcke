# Straßenbäume (Atmosphäre-Modus und Cycles-Bake)

Belaubte Bäume des TIB-Renders (`output/tib_render/scripts/blender_trees.py`), für das Spiel aufbereitet von
`pipeline/kroepcke_cycles/baeume_bk.py` (headless Blender 5.3):

| Variante | Asset (BlenderKit) | Asset-ID | Einsatz |
|---|---|---|---|
| 0 | European Maple Acer Campestre („Campreste“) | e7032d9a-31fe-4a70-b305-3fefab646877 | große Straßenbäume (≥ 12 m) |
| 1 | European Maple Acer Campestre, schlankere Form | 4c89fc98-7e5a-4362-9523-dadf6717a9bd | mittlere Bäume (8–12 m) |
| 2 | Multi-stem Deciduous Tree | 0282c2fa-b532-4c53-89fc-d889d4f71167 | kleine Bäume (< 8 m) |

## Lizenz

Alle drei Modelle sind kostenlose BlenderKit-Assets mit der Lizenz **„Royalty Free“** (`meta.json`: `"license": "royalty_free"`,
`"isFree": true`). Nach den BlenderKit-Lizenzbedingungen dürfen sie in eigenen (auch kommerziellen) Projekten verwendet werden,
z. B. eingebaut in Renderings, Spiele und Anwendungen. **Nicht erlaubt** ist, das Asset selbst als eigenständige Datei weiterzugeben
oder zu verkaufen (auch nicht leicht verändert).

Deshalb liegen hier nur **verarbeitete, ins Spiel eingebaute Daten**: dezimierte/ausgedünnte Detailstufen in einer gemeinsamen
`baeume.glb` (eigene vereinfachte Materialien, eingerechnete UV-Mappings, gebackene Himmelssicht `_AOV`, meshopt-komprimiert) und
gerenderte Impostor-Atlanten. Die originalen `.blend`-Dateien bleiben außerhalb des Web-Ordners
(`output/tib_render/assets/blenderkit/<id>/asset.blend`, Zwischenstände in `data/baeume_bk/`, nicht im Spiel ausgeliefert).
Wer das Repository öffentlich weitergibt: die GLB ist Teil des Spiels, nicht als Einzel-Asset zum Herunterladen anbieten.

Texturen der Assets: Rinde „Bark001/Bark005“ (ambientCG, CC0), Blatt-Texturen aus den BlenderKit-Assets (gleiche Lizenz wie das Asset).

## Dateien

- `baeume.glb` – Objekte `var<v>_<nah|mittel|weit>_<laub|rinde|zweig>` in Einheitsgröße (Höhe 1, Stammfuß im Ursprung).
  Attribut `_AOV`: x = in Cycles gebackene Himmelssicht (Kronen-Inneres dunkler), y = Zufall je Blatt (Farbvarianz).
  Laub mit Alpha-Maske (alphaMode MASK).
  - nah: volle Geometrie (Blätter ggf. auf ≤ 260k Dreiecke ausgedünnt und vergrößert), Rinde ~60k, Zweige
  - mittel: 12 % der Blätter (× 2,9 vergrößert), Rinde reduziert, keine Zweige
  - weit: 2,5 % der Blätter (× 6,3), Rinde ~2–5k
- `impostor_farbe.webp` / `impostor_normal.webp` – 8 Ansichten je Variante (Zeile = Variante, von unten), Albedo + Deckung bzw.
  Normale (Baum-lokal, Spielframe) + Himmelssicht.
- `baeume.json` – 1792 Standorte (aus `pipeline/kroepcke_cycles/baeume.py`), je Baum Variante `v`, Maßstab `sx`/`sy`, Drehung `rot`,
  Fuß `y0`; `lod` = Detailstufen-Abstände; Spiel (`web/js/nahbereich.js` `loadTrees`) und Bake (`bake_nah.py` `add_tree_casters`)
  setzen dieselben Matrizen.
