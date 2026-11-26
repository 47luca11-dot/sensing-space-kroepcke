# Poly-Haven-Texturen (CC0)

Alle Dateien hier stammen von https://polyhaven.com und stehen unter **CC0 1.0 (Public Domain)** –
freie Nutzung ohne Namensnennung (Nennung trotzdem hier zur Nachvollziehbarkeit). Heruntergeladen 2026-11-23, 1k-JPG.

| Ordner | Asset | Autor | reale Kachelgröße | Verwendung |
|---|---|---|---|---|
| `granite_tile/` | [Granite Tile](https://polyhaven.com/a/granite_tile) | Charlotte Baglioni | 2,30 × 2,30 m | Kröpcke: graue Granit-/Betonplatten (Fußgängerzone) |
| `asphalt_02/` | [Asphalt 02](https://polyhaven.com/a/asphalt_02) | Rob Tuytel | 3,00 × 3,00 m | Fahrbahnen (Asphalt-Maske aus `kroepcke_ao_info.png`, Kanal G) |
| `yellow_brick/` | [Yellow Brick](https://polyhaven.com/a/yellow_brick) | Rob Tuytel | 2,00 × 2,00 m (26 Schichten) | Hauptbahnhof: gelber Klinker (+ rote Schichten, abgeleitet) |
| `sandstone_blocks_08/` | [Sandstone Blocks 08](https://polyhaven.com/a/sandstone_blocks_08) | Rob Tuytel | 3,00 × 3,00 m | Hauptbahnhof: Sandstein-Gliederung und Sockel |
| `roof_slates_03/` | [Roof Slates 03](https://polyhaven.com/a/roof_slates_03) | Rob Tuytel | 3,00 × 3,00 m | Hauptbahnhof: Schieferdächer der Flügel |

Je Ordner: `*_diff_1k.jpg` (Albedo, sRGB), `*_nor_gl_1k.jpg` (Normal, OpenGL-Konvention +Y, linear), `*_rough_1k.jpg` (Rauheit, linear).

Mittlere lineare Albedo (für die Normierung im Shader): granite_tile ≈ 0,077, asphalt_02 ≈ 0,110.

Nur für das Referenzbild (nicht im Spiel): HDRI [Kloofendal 48d Partly Cloudy (Pure Sky)](https://polyhaven.com/a/kloofendal_48d_partly_cloudy_puresky)
(Greg Zaal, CC0) unter `data/hdri/`.

Erzeugung/Weiterverwendung: `pipeline/kroepcke_cycles/bake_ao.py`, Einbau: `pipeline/kroepcke_cycles/OCC_INTEGRATION.md`.

Hauptbahnhof (2026-11-23): `pipeline/landmarks/hauptbahnhof/make_textures.py` leitet daraus farbkorrigierte Texturen ab
(`pipeline/landmarks/hauptbahnhof/tex/`: Klinker mit roten Schichten alle ~0,7 m, Ziegelrot, Sandstein hell/Sockel, Schiefer ohne Firstreihe,
prozedurales Zink-Stehfalzblech) – eingebettet in `web/assets/city/landmarks/hbf_front.glb`.

Ernst-August-Denkmal (2026-11-23): [Granite Tile 03](https://polyhaven.com/a/granite_tile_03) (Charlotte Baglioni, CC0, 1,80 × 1,80 m, 1k) in
`granite_tile_03/`. `pipeline/landmarks/ernst_august/make_textures.py` schneidet daraus eine fugenfreie Platte, kachelt sie gespiegelt
(nahtlos, 1,11 × 1,69 m), entsättigt sie zu hellem grau-beigem Harzer Granit (mittlere lineare Albedo ≈ 0,36) →
`pipeline/landmarks/ernst_august/tex/ea_granit_{col,nrm}.jpg`, eingebettet in `web/assets/city/landmarks/ernst_august.glb`.

Atmosphäre-Modus / Fassaden-Detail (2026-11-23, Einbau `web/js/nahbereich.js` `_detailFor`): Relief (Normal), Rauheit und ein leichtes
Helligkeitsmuster werden in Weltkoordinaten auf die Welt-/Kachel-Meshes projiziert (Farbe bleibt die des Stadtmodells):

| Ordner | Asset | Autor | reale Kachelgröße | Verwendung |
|---|---|---|---|---|
| `plastered_wall/` | [Plastered Wall](https://polyhaven.com/a/plastered_wall) | Amal Kumar | 2,00 × 2,00 m | Putzfassaden (Material `*plaster*`, `*putz*`, …) |
| `concrete_wall_008/` | [Concrete Wall 008](https://polyhaven.com/a/concrete_wall_008) | Dario Barresi, Charlotte Baglioni | 2,71 × 2,71 m | Beton/Paneele/Naturstein (`*concrete*`, `*panel*`, `*limestone*`, `*stone*`) |
| `red_brick/` | [Red Brick](https://polyhaven.com/a/red_brick) | Rob Tuytel | 1,40 × 1,40 m | Ziegel nur bei Materialien ohne eigene Ziegeltextur |

Bäume (Modelle, CC0, roh unter `data/polyhaven_raw/`, nicht im Web): [Jacaranda Tree](https://polyhaven.com/a/jacaranda_tree)
(Rob Tuytel, Rico Cilliers) und [Tree Small 02](https://polyhaven.com/a/tree_small_02) (Rico Cilliers) – nur Stamm + Äste (Winter, kahl),
dezimiert zu 3 Detailstufen → `web/assets/city/nah/baeume/baeume.glb` (`pipeline/kroepcke_cycles/baeume_ph.py`).


## Hochrealistische PBR-Sets für Atmosphäre-Modus und Blender (2026-11-24)

Alle **CC0 1.0** von Poly Haven, geladen und gepackt mit `pipeline/kroepcke_cycles/pbr_texturen.py` (Rohdateien in `data/polyhaven_raw/tex/`, git-ignoriert).
Je Ordner: `<id>_diff_<k>k.webp` (sRGB-Albedo, AO^0,5 eingerechnet), `<id>_nr_<k>k.jpg` (R,G = Normale XY OpenGL, B = Rauheit; JPEG 4:4:4), `pbr.json` (Herkunft, Autor, Kachelgröße, mittlere lineare Albedo).
Zuordnung Material → Set: `pipeline/kroepcke_cycles/materialien.json` (Kopie hier als `materialien.json` für die Laufzeit, `pbr_texturen.py --sync`).
Laufzeit `web/js/pbr.js` (über `Nahbereich._detailFor`), Blender `pipeline/kroepcke_cycles/materialien_blender.py` (`apply`/`restore`).

| Ordner | Asset | Autor | reale Kachelgröße | Auflösungen | Verwendung | Regeln |
|---|---|---|---|---|---|---|
| `asphalt_02/` | [Asphalt 02](https://polyhaven.com/a/asphalt_02) | Rob Tuytel | 3 × 3 m | 1/2k | Fahrbahn-Asphalt (dunkel) | `^(asphalt\|(d_)?ground[ _]asphalt.*)$` |
| `asphalt_04/` | [Asphalt 04](https://polyhaven.com/a/asphalt_04) | Jenelle van Heerden, Sergej Majboroda | 4.04 × 4.04 m | 1k | Asphalt hell/verwittert (Rad-/Nebenwege) | `^asphalt(2\|_red)$` |
| `bitumen/` | [Bitumen](https://polyhaven.com/a/bitumen) | Rob Tuytel | 20 × 20 m | 1k | Flachdach-Bitumenbahn | `^(bldg_roof_membrane\|Roof (Membrane\|Bitumen).*\|KC Roof Membrane\|Cafe_Dach_Bitumen)$` |
| `clay_roof_tiles_02/` | [Clay Roof Tiles 02](https://polyhaven.com/a/clay_roof_tiles_02) | Amal Kumar | 2.5 × 2.5 m | 1/2k | Dachziegel | `^(bldg_roof_tile\|AR_Dachziegel\|MK_Dachziegel)$` |
| `cobblestone_floor_03/` | [Cobblestone Floor 03](https://polyhaven.com/a/cobblestone_floor_03) | Rob Tuytel | 2.4 × 2.4 m | 1/2k | Kleinpflaster / Großpflaster (Fahrbahn, Rinne) | `^(setts_(small\|road\|rows)\|(d_)?ground[ _]setts.*)$` |
| `concrete_pavement_02/` | [Concrete Pavement 02](https://polyhaven.com/a/concrete_pavement_02) | Charlotte Baglioni | 1.8 × 1.8 m | 1/2k | Fußgängerzone/Gehweg: helle Betonplatten | `^slabs_(ped\|dark)$` |
| `concrete_wall_008/` | [Concrete Wall 008](https://polyhaven.com/a/concrete_wall_008) | Dario Barresi, Charlotte Baglioni | 2.71 × 2.71 m | 1/2k | Beton / Betonfertigteile / Paneele | `^(concrete\|concrete_panel\|(d_)?ground[ _]colour.*\|ground[ _]plain.*)$`, `^bldg_panel$` |
| `granite_tile/` | [Granite Tile](https://polyhaven.com/a/granite_tile) | Charlotte Baglioni | 2.3 × 2.3 m | 1/2/4k | Kröpcke-Platz: graue Granit-Großplatten | `^KC_Platz_Granit$`, `^(granite\|wallstone)$`, `^(d_)?ground[ _]slabs` |
| `granite_tile_03/` | [Granite Tile 03](https://polyhaven.com/a/granite_tile_03) | Charlotte Baglioni | 1.802 × 1.802 m | 1/2k | Bordstein, Granitstufen, Naturstein-Sockel | `^(kerb\|granite_step\|Granit_Stufe\|Cafe_Granit\|KC Granite\|stone_light\|granite_dark)$` |
| `gravel_floor_02/` | [Gravel Floor 02](https://polyhaven.com/a/gravel_floor_02) | Jenelle van Heerden, Dimitrios Savva | 2 × 2 m | 1k | Kies (Wege, Kiesdächer, Gleisschotter) | `^(gravel\|ballast\|KC Gravel\|bldg_roof_gravel\|Roof Gravel.*)$` |
| `metal_plate_02/` | [Metal Plate 02](https://polyhaven.com/a/metal_plate_02) | Rob Tuytel | 2 × 2 m | 1k | Metall (Zink-/Blechdach-Detail, Stadtmöbel) | `^(bldg_roof_metal\|HBF2_zink\|AR_Zink\|Roof Copper.*\|Cafe_Kupfer_(Falz\|Patina)\|MK_Kupfer.*)$`, `^(stainless\|steel\|steel_dark\|iron_dark\|paint_(grey\|dark\|green\|white)\|bin_grey\|bldg_metal\|Gusseisen_.*\|KC Steel.*\|Cafe_Stahl_.*\|Cafe_Edelstahl\|Stahl_verzinkt\|alu)$` |
| `patterned_cobblestone/` | [Patterned Cobblestone](https://polyhaven.com/a/patterned_cobblestone) | Rob Tuytel | 2.5 × 2.5 m | 1k | Segmentbogenpflaster | `^setts_arc$` |
| `pavement_04/` | [Pavement 04](https://polyhaven.com/a/pavement_04) | Jan Burghardt | 3.1 × 3.1 m | 1/2k | Gehweg: Betonsteinpflaster im Läuferverband | `^(pavers\|KC Pavers)$` |
| `plastered_wall/` | [Plastered Wall](https://polyhaven.com/a/plastered_wall) | Amal Kumar | 2 × 2 m | 1k | Gesimse/Fensterfaschen (trim), feiner Putz | `^bldg_trim$` |
| `plastered_wall_04/` | [Plastered Wall 04](https://polyhaven.com/a/plastered_wall_04) | Rob Tuytel | 3.2 × 3.2 m | 1/2k | Putzfassaden (eingefärbt mit der Stadtmodell-Farbe) | `^bldg_plaster$` |
| `red_brick/` | [Red Brick](https://polyhaven.com/a/red_brick) | Rob Tuytel | 1.4 × 1.4 m | 1/2k | Klinker/Ziegel der Gründerzeit-Fassaden | `^(bldg_brick\|clinker\|klinker)$` |
| `roof_slates_02/` | [Roof Slates 02](https://polyhaven.com/a/roof_slates_02) | Rob Tuytel | 3 × 3 m | 1k | Schieferdächer | `^(bldg_roof_slate\|AR_Schiefer)$` |
| `sandstone_blocks_08/` | [Sandstone Blocks 08](https://polyhaven.com/a/sandstone_blocks_08) | Rob Tuytel | 3 × 3 m | 1/2k | Sandstein-/Werksteinfassaden | `^(bldg_stone\|bldg_rubble\|sandstone)$` |
| `weathered_planks/` | [Weathered Planks](https://polyhaven.com/a/weathered_planks) | Dario Barresi, Dimitrios Savva | 2 × 2 m | 1k | Holz (Bänke, Kübel) | `^(wood\|Cafe_Holz\|Holz_Pflanzkuebel\|slats(_dark)?)$` |
| `yellow_brick/` | [Yellow Brick](https://polyhaven.com/a/yellow_brick) | Rob Tuytel | 2 × 2 m | 1k | gelber Verblendziegel | `^bldg_brick_y$` |

**v2 (2026-11-24 abends):** zusätzlich [Plaster Grey 04](https://polyhaven.com/a/plaster_grey_04) (Rob Tuytel, CC0, 1,5 m; Putzfassaden `bldg_plaster`) und [Concrete Wall 007](https://polyhaven.com/a/concrete_wall_007) (CC0, 2,16 m; Paneel-/Betonfassaden `bldg_panel`, `concrete`). Verwitterung (Sockelschmutz, Laufspuren, Flecken, Bodenschmutz/Kaugummi) prozedural in Weltkoordinaten, Höhe über Gelände aus `web/assets/city/ground/heightfield.bin`.

## ambientCG-Sets (CC0) + neue Regeln (2026-11-26)

Quelle [ambientCG](https://ambientcg.com) (Lennart Demes), alle **CC0 1.0 (Public Domain)**, geladen über die API
(`ambientcg.com/api/v2/full_json`, ZIP `ambientcg.com/get?file=<id>_<k>K-JPG.zip`) mit `pipeline/kroepcke_cycles/pbr_texturen.py`
(Wörterbuch `ACG`, Zweig `process_acg`, gleiches Ausgabeformat wie Poly Haven; Rohdateien in `data/polyhaven_raw/tex/<id>/`, git-ignoriert).
Die Ordner liegen trotz des Namens hier unter `polyhaven/` (gleiche Laufzeit, gleicher Pfad).

| Ordner | Asset | reale Kachelgröße | Auflösungen | Verwendung | Regeln |
|---|---|---|---|---|---|
| `SurfaceImperfections008/` | [Surface Imperfections 008](https://ambientcg.com/a/SurfaceImperfections008) | 1,5 m (gesetzt) | 1k | Glas: Schlieren/Wischspuren als Rauheit (Set ohne Roughness-Karte → Rauheit = Luminanz der Color-Maske), leichte Normalen-Welligkeit | `.` mit `glas: true` (alle Glas-Materialien) |
| `Metal027/` | [Metal 027](https://ambientcg.com/a/Metal027) | 1 m (gesetzt) | 1k | Pulverbeschichtung/Lack: Fenster-/Türrahmen, Sprossen, Brüstungspaneele, Portale, Rollgitter, Geländer, Rolltreppen | `^(bldg_spandrel\|AR_Fensterrahmen\|HBF2_(rahmen\|sprosse\|tuer\|vordach\|stahl)\|Cafe_Portal_Rot\|…)$` |
| `Metal009/` | [Metal 009](https://ambientcg.com/a/Metal009) | 1 m (gesetzt) | 1k | gebürsteter Edelstahl / eloxiertes Aluminium | `^(stainless\|Cafe_Edelstahl\|alu\|Lichtwolke_Alu_weiss\|KC Metal Bronze\|Stahlseil\|wire)$` |
| `Metal015/` | [Metal 015](https://ambientcg.com/a/Metal015) | 1,5 m (gesetzt) | 1k | Kupfer-Patina (Café-Kröpcke-Dach, Marktkirche, Altes Rathaus), Bronze | `^(Roof Copper.*\|Cafe_Kupfer_(Falz\|Patina)\|MK_Kupfer.*\|AR_Kupfer\|copper(_dark)?\|EA_Bronze\|MK_Bronze\|bronze)$` |
| `Fabric061/` | [Fabric 061](https://ambientcg.com/a/Fabric061) | 0,4 m | 1k | Markisentuch, Stoffbahnen | `^(Cafe_Markise_Stoff\|KC Textile .*\|cloth_[a-f])$` |
| `Tiles139/` | [Tiles 139](https://ambientcg.com/a/Tiles139) | 2 m (Regel: 4,8 m → Platten ≈ 0,8 m) | 1/2k | Jura-Kalkstein geschliffen (Kröpcke-Center / P&C), ersetzt `sandstone_blocks_08` | `^KC Limestone( Coping)?$` |

Neue Regeln mit vorhandenen Poly-Haven-Sets: `^AR_Tuer(_gruen)?$` → `weathered_planks` (lackierte Holztür), `^marking$` → `asphalt_02`
(Asphaltkorn unter der Markierung, nahtlos zur Fahrbahn), Granit/Mauerwerk mit eigener Modelltextur (Altes Rathaus, Marktkirche,
Hauptbahnhof, Georgspalais, Ernst-August-Sockel) → `plastered_wall` als fugenloses Mikrorelief + Rauheit + Verwitterung.
Laufzeit: `web/js/pbr.js` (`glas`-Regeln, `__pbr.info().namen/.ohneRegel` = Bestandsaufnahme, `&pbrregeln=<datei>.json` für A/B),
`web/js/nahbereich.js` reicht das Glas-Flag an `pbrDetail` durch; Blender (`materialien_blender.py`) überspringt `glas`-Regeln.
