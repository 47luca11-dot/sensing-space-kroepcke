# Korrekturen nach Street View – Kröpcke (fünf Kacheln)

Stand 27.11.2026. Alle GLBs liegen im **Spielframe** (Meter, Y oben, Ursprung Kröpcke-Uhr, +X Ost, −Z Nord),
ohne Texturen (nur Materialfarben), ohne Draco/Meshopt. Unreal: (x, y, z) m → (x, z, y) · 100 cm, wie die Kacheln.

## Einbau

1. `ersetzen.json` lesen. Für jeden Eintrag mit `glb` (und ohne `"anwenden": false`): aus den Kachel-Meshes
   (`kroepcke_nah_*`, `k_*_nah_*_raw`) alle Dreiecke löschen, deren Schwerpunkt im Polygon `grundriss_xz` (x, z)
   **und** im `y_bereich` liegt. Die Polygone sind die LoD2-Grundrisse + 0,8 m Rand (Schilder, Vordächer, alte
   Fassadendetails). Der Boden bleibt, weil `y_bereich` erst 0,12 m über dem LoD2-Gelände beginnt.
2. Die GLB ohne Transformation dazuladen.
3. **Materialnamen:** Glas heißt immer `Glas_*` (`alphaMode: BLEND` + `KHR_materials_transmission`, doppelseitig).
   Wände tragen die Namen der bestehenden PBR-Regeln aus `materialien.json` mit Blender-Suffix, z. B.
   `bldg_plaster.104`, `bldg_stone.108`, `bldg_brick.202`, `bldg_trim.102`, `bldg_panel.201`, `granite_dark.109`,
   `bldg_metal`, `bldg_roof_slate`, `bldg_roof_membrane`. Die Regeln schneiden das Suffix ab und greifen also direkt;
   die Grundfarbe steht im `baseColorFactor`. UVs sind weltprojiziert (1 UV = 1 m).
   Leuchtschriften und Deckenleuchten sind emissiv (`KHR_materials_emissive_strength`).
4. Nanite für die Glas-GLBs aus lassen (wie bei den Kacheln).

Erzeugt mit `Scripts/korrekturen/`: `fassaden.py` (Generator, Blender headless), `gebaeude.json` (Gebäudebeschreibungen),
`spec_*.py` (füllen gebaeude.json), `kiosk.py`, `mk_ersetzen.py`, `render_bbox.py` (Kontrollrender mit Ersetzung).
Neu bauen: `blender -b --factory-startup -P fassaden.py -- gebaeude.json <Import/korrekturen> [name …]`,
danach `uv run --no-project --python 3.11 --with shapely python mk_ersetzen.py`.

## Was der Generator baut

Aus den LoD2-Wänden (`data/lod2_buildings.json`) je Wand: Sockel (Granit, 1 m unter Gelände fortgesetzt),
Ladenzone mit Pfeilern, Blende, zurückgesetztem Schaufensterglas, Rahmen und **Ladeneinbauten** (Wandregal mit Ware,
Kleiderstangen, Tische, Schaufensterpuppen, Deckenleuchten), Pfosten-Riegel-Fassaden, Fensterbänder,
Lochfenster mit Laibung, Rahmen, Kämpfer, Fensterbank, Faschen, Jalousien und **Büroräumen** dahinter,
Gesimse, Lisenen, Attika/Hauptgesims, Balkone, Kolonnaden mit Rundstützen, Metall-Lamellen, Vordächer,
Schilder als echte Text-Geometrie (teils auf Tafeln, teils leuchtend). Brandwände zu gleich hohen Nachbarn bleiben glatt.
Dächer = LoD2-Dachflächen.

## Gebäude und Street-View-Belege (Fotos nicht abgelegt)

| GLB | Was | Beleg (Google Street View) |
|---|---|---|
| `city_kiosk_kroepcke.glb` | **„Kröpcke-Kiosk“ = City Kiosk am Kröpcke e.K.** (Google Maps, Georgstraße 26), im EG des Europa-Hauses an der Karmarschstraße, Mitte der Front (−44,3 / 11,4), Front nach Ost-Nordost. Arkadennische 2 m tief mit Natursteinpfeilern und heller Untersicht mit Leuchten, Rahmen aus dunklen Klinkerriemchen, Alu-Glasfront mit Oberlichtband, offene Schiebeflügel, innen Kühlschrankwand (blau/rot leuchtende Kopfblenden), Theke mit Kasse, Süßigkeitenregal, roter Teppich; davor rote Eistruhe, Wasserständer, Coffee-to-go-Aufsteller, Kundenstopper; Schild CITY KIOSK weiß auf dunkelrot; Nachbar GINA LAURA. Sitzt in einer Lücke von `europahaus_georgstr26.glb` – **beide zusammen laden** | Google-Maps-Foto des Geschäfts (Ladenfront), Nutzer-360° `CIHM0ogKEICAgID8h_OEZA` Blick 250°/295° (Gina Laura, Arkade), Pano `VcAo0oRX1hHBXqn0K-snkw` Blick 242°, OSM „City Kiosk“ |
| `kiosk_karmarschstr.glb` | **Kiosk** Ständehausstr./Karmarschstr. (Platz der Weltausstellung), (−79,8 / 168,2), fehlte im Modell. Metallrahmen, Vitrinen mit Zeitschriften, Verkaufsklappe, Leuchtkasten „KIOSK“ rot auf gelb, Werbepaneele, Flachdach mit Überstand, auf Pflasterhöhe −0,63 m | Pano `oMJSIWEAp55fccTMJR0FIQ` (Aug. 2022), Blick 218°; Google-Maps-Foto „Kiosk, Ständehausstraße 11“ |
| `hm_georgstr31_33.glb` | H&M: Rundecke zum Kröpcke, EG-Laden, 1.OG Ganzglas, 4 Fensterbänder mit weißen Brüstungen, verglaster Treppenturm mit weißem Sprossenraster, H&M-Schriften | Pano `VcAo0oRX1hHBXqn0K-snkw` (Kröpcke Nord, Aug. 2022), Blick 300° |
| `hugendubel_bahnhofstr14.glb` | Glasvordach, 1.OG Glasband, Paar-Fenster zwischen Lisenen, „Hugendubel“ auf roter Tafel | wie oben |
| `bahnhofstr1_o2.glb` | weißer Rasterbau mit tiefen Fensterkästen, o2-Blende blau um die Ecke, Telekom | `VcAo0oRX1hHBXqn0K-snkw`, Blick 60° |
| `europahaus_georgstr26.glb` | weiß, 2-flügelige Fenster, verglastes Staffelgeschoss, EUROPA-HAUS, CITY KIOSK, Jack the Ripper's, 2× STIEBEL ELTRON auf dem Dach | `VcAo0oRX1hHBXqn0K-snkw`, Blick 215° |
| `bahnhofstr2_loewenapotheke.glb` | beige Putz, durchlaufender Balkon 1.OG, LÖWEN-APOTHEKE | `0W8kpD-bD_7-BmUbySPoZQ` (Notizen) |
| `rathenaustr16_tui.glb`, `rathenaustr15.glb` | schwarze Glasfront TUI, Fensterbänder | `VoAE3zP7gKVtF5wuH2gJ0A` (Notizen) |
| `bahnhofstr3.glb`, `bahnhofstr4_fiveguys.glb`, `bahnhofstr5_apple.glb`, `bahnhofstr12.glb`, `bahnhofstr13_sparkasse.glb`, `bahnhofstr6_newyorker.glb` | Bahnhofstraße beidseitig: Mansarddächer, Faschen, dunkler Naturstein (Apple), Sparkasse-Dachschrift, NEW YORKER 3D-Buchstaben | `gkBm_0Wq4SGzBXBnsu0yjw`, `BQ1gGYOM0jDU9uETuMxElA`, `chbUZnwEZZ0fM2Ilor_9Tw` |
| `georgstr24_jdsports.glb` | historische Sandsteinfassade mit Pilastern/Gesimsen, JD / PANDORA | `DVPkjIijVC5-vByCosdhGg` |
| `karmarschstr4.glb`, `karmarschstr6_bluehouse.glb` | hellgrauer Stein, Glasvordach, zero, BLUE HOUSE, Herrenhäuser-Dachschrift | `EmjSfLzIfdpeHIrRAORJNg` |
| `georgstr23_glas.glb` | **blaue Glas-Vorhangfassade** (6 OG, Pfosten-Riegel, Büros dahinter) über EG-Kolonnade mit Rundstützen | `wG5yh1yoYiBz4ONcgAXdwA` Blick 10°, `Uow4fIQ-aVnBCo2XAmlElQ` Blick 330° |
| `georgstr16_vaund.glb`, `georgstr18.glb`, `georgstr20_douglas.glb`, `georgstr22_sidestep.glb`, `georgstr27.glb`, `georgstr29_ziegel.glb` | Georgstraße West: 2-geschossige Glasfront zwischen Granit, Glasvordächer, Ziegelbau | `wG5yh1yoYiBz4ONcgAXdwA`, `Uow4fIQ-aVnBCo2XAmlElQ`, `avmhmX4O-Qs5LPnCsB7QDQ` |
| `grpackhofstr30_31.glb`, `grpackhofstr16_hunkemoeller.glb` | Glas-/Steinbau mit Steinbändern (SportScheck), weißer Putzbau | `Jt53Rvg1PQlXEwBYJe3t6A` |
| `galeria_ernstaugustplatz5.glb` | Galeria: Metallpaneel- + Fensterbänder, Nordseite Bronze-Lamellen, GALERIA grün | `BQ1gGYOM0jDU9uETuMxElA` (Notizen) |
| `georgstr34_baender.glb`, `staendehausstr1_ziegel.glb` | Fensterbänder mit hellgrauen Brüstungen; Ziegelbau IMMOBILIEN AM KRÖPCKE | `_k32aUpTqARyJ-gv9xp3DQ` (Nov. 2022) Blick 235°, `oMJSIWEAp55fccTMJR0FIQ` |

## Nachtrag 27.11. (zweiter Durchgang)

- **`kiosk_opernplatz_entwurf.glb`** – der Kiosk-Entwurf des Nutzers („Civic Kiosk“, Opernplatz) aus dem Rhino-Modell
  `sources/Opernplatz_Kiosk+Umgebung-Detail_3D_v1.3dm`, alle 40 Layer „Kiosk Opernplatz::*“ (Wände, Eckstützen, Rahmen,
  Fenster mit Griffen/Bänken, Wellen-Lamellen vorn/links/rechts/hinten, Dachaufbau mit Sparren, Konterlattung,
  Stehfalz, Blechverkleidung, Entwässerung, Regale, Mittelregalstütze, Tresen mit Kaffeemaschine). Ursache des
  „schwarzen Latten-Häuschens“: alle Kiosk-Layer hatten Layerfarbe Schwarz und kein Material. Jetzt Materialien nach den
  Entwurfs-Renders in `Documents/Kiosk` (helles Holz, Kupfer-Stehfalz, helle Blechblende, Alu-Regale pulverbeschichtet,
  Edelstahl) und 36 Glasscheiben in den Fensterflügeln (im Rhino-Modell nicht modelliert). Ersetzt `detail/kiosk.glb`
  (Eintrag in ersetzen.json, Pflaster bleibt). Skript: `Scripts/korrekturen/kiosk_entwurf/`.
- **Dächer:** Formen und Höhen kommen aus LoD2 (amtlich). Neu nach Luftbild (Google Maps): Kiesdach (`bldg_roof_gravel`)
  auf Flachdächern, Attika-Brüstung mit Alu-Abdeckung, Dachaufbauten (Treppen-/Aufzugshäuser, Lüftungsgeräte mit
  Gittern, Rohre, Lichtkuppeln), Steildächer Schiefer/Ziegel. `dachaufbauten_detailmodell.glb` setzt nur die Dachtechnik
  auf die 46 Gebäude aus dem Rhino-Detailmodell (Süd-/Ostkachel) – **nur dazuladen, nichts löschen** (`nur_einsetzen`).
- **Alle übrigen LoD2-Gebäude** der fünf Kacheln (`auto_*.glb`, 94 Stück) sind jetzt ebenfalls gegliedert: Stil aus
  Höhe, Geschosszahl, Dachform und Straße (Altbau mit Faschen/Gesimsen, Nachkriegsbau mit Loch- oder Bandfenstern,
  Läden in Einkaufsstraßen), echte Fenster mit Innenräumen, Ladenschilder aus den OSM-Shopdaten (`data/shops.json`).
  Nicht angefasst: Landmarken (Kröpcke-Center, Café Kröpcke, Uhr …) und die Fassaden des Rhino-Detailmodells.
- Nach Street View (statische Vorschaubilder) nachgeschärft: Gr. Packhofstr. 17 (Hugendubel-Rückseite, Glasfassade),
  Gr. Packhofstr. 18 (dunkle Fliesen), Andreaestr. 1 (McDonald's, Bandfenster, Gastro-Einrichtung) – Pano
  `XVcboxcCsHmaLLrYewudBQ` Blick 95°/275°; Luisenstr. 4 (grauer Granit, LOGO) und 9 (rotbrauner Granit, weißes Raster,
  SCHLÖSSER) – Pano `_QEe33OUYTKAmHYbYsPcqg` Blick 80°/300°. Café-Kröpcke-Pavillon gegen `_voRUm7QJAPFAC39emM2zA`
  Blick 30° geprüft: stimmt (Glastonnen, Mövenpick-Portal, Schriftzug), daher unverändert.
- Umfang jetzt: 130 Einträge in `ersetzen.json`, ~4 Mio. Dreiecke, ~310 MB GLB.

## Hinweise

- **Peek & Cloppenburg = Kröpcke-Center** (Landmark `kroepcke_center.glb`): hat bereits echte Schaufenster (`KC Glass`,
  BLEND), Puppen und Glasvordächer und wurde nicht ersetzt. Wirkt das Glas in Unreal undurchsichtig, liegt es am
  Material-Import (`KC Glass` = baseColor 0,04 / Alpha 0,3) – dort als transluzentes Glas anlegen.
- **Kiosk am Opernplatz** ist der Entwurf des Nutzers und fehlt deshalb in Street View – er bleibt, jetzt als
  `kiosk_opernplatz_entwurf.glb` (siehe Nachtrag). OSM kennt seit 2025 einen „Kiosk am Kröpke“ bei (8 / 34) südlich vom Café Kröpcke; der ist in Street View (2022) noch
  nicht zu sehen und deshalb nicht modelliert.
- Höhen: Fassaden stehen auf dem LoD2-Gelände und reichen 1 m darunter. Wo das Kachelpflaster höher liegt,
  verschwindet der Sockel etwas im Boden (gewollt, keine Spalten).
- Kontrollrender: `Scripts/korrekturen/ende_*.png`, `zw_hm_cam0.png`.

## Nachtrag 27.11. (dritter Durchgang)

- **`kroepcke_center_pc.glb`** – Kröpcke-Center mit **Peek & Cloppenburg** (LoD2 ID_0a25725c, ersetzt das Landmark
  `kroepcke_center`): Travertin-Pfeilerraster, schmale hohe Fenster mit Bronzerahmen, verglaste Rundecke zum Kröpcke
  (EG Säulen, OG Pfosten-Riegel), Schaufenster in tiefen Laibungen mit Ladeneinbauten, Glasvordächer mit Stahlprofilen
  und Zugstangen, verglastes Staffelgeschoss, Gründach (olivbraun nach Orthofoto); Schilder: 3× „Peek&Cloppenburg“
  senkrecht weiß auf schwarz, „Peek & Cloppenburg“ an der Rundecke, U-Würfel blau, Tchibo, HERRENMODEN.
  Belege: Pano `VcAo0oRX1hHBXqn0K-snkw` 205°, `_voRUm7QJAPFAC39emM2zA` 280°, `od33uYse2OhBCozcHw9tVA` 70°.
- **`cafe_kroepcke_pavillon.glb`** – Café Kröpcke/Mövenpick (ersetzt `landmarks/cafe_kroepcke`): Glas als `Glas_Cafe`,
  Glastonnen als `Glas_Cafe_Tonne` (hellgrün, weiße Rippen), Kollisionshülle entfernt, JIM BLOCK, Tabak · Lotto ·
  Zeitschriften und LOTTO-Tafel an der Südostseite.
- **Dächer nach Orthofoto:** mittlere Dachfarbe je Gebäude aus LGLN DOP20 (WMS, CC BY 4.0, im Browser ausgewertet,
  nichts gespeichert) → Dachart Kies/helle Folie/Ziegel und Farbe je Dach (`bldg_roof_gravel.7xxx` usw.),
  Technikdichte (Lüftungsgeräte) nach der Unruhe im Dachbild. Dächer im Schlagschatten der Aufnahme behalten die
  Vorgabe. Formen und Höhen weiterhin aus LoD2 (amtlich, genauer als Google Earth).
- **Löschregel erweitert:** `y_bereich` beginnt 1,5 m unter dem LoD2-Gelände; neues Feld `boden_behalten_bis`:
  Dreiecke mit Normale nach oben (n_y > 0,7) darunter bleiben stehen (Pflaster am Hang).
- Alle GLBs neu exportiert (Vordächer mit Profilen und Zugstangen, Dachmaterialien).
- **Schriften einseitig (Nachtrag):** Buchstaben haben keine Rückseite mehr (keine Spiegelschrift von hinten). Tafeln haben
  eine geschlossene Rückwand (`Schild_Traeger`, Stahl dunkelgrau); freistehende Dachschriften (Sparkasse, STIEBEL ELTRON,
  Herrenhäuser) stehen auf einer Trägerplatte mit Pfosten und Schrägstreben bis zur Attika. Alle GLBs neu exportiert.
