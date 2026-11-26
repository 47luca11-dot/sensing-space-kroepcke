# Kröpcke-Eingang G – eigener Scan im Spiel

Quelle: `Kröpcke Eingang.ply` (Scaniverse, 56 599 Punkte xyz+RGB, Z oben, LiDAR-Maßstab) → `sources/scans/kroepcke_eingang.ply`.

## Zuordnung: Eingang G (Platz der Weltausstellung), nicht H

- Scan: feste Treppe (3 Läufe à 10 Stufen, 16,4 cm / 30 cm, 2 Podeste), 2,43 m breit, 4,92 m tief, offen auf 7,6 m, danach Gang und Verteilerebene.
- In der Verteilerebene sind zwei weitere Aufgänge angeschnitten: einer 14 m links (westlich) parallel, Fuß 1–2 m weiter vorn; einer 31 m voraus und 14 m links in Gegenrichtung.
- OSM (Verteilerebene „Platz der Weltausstellung“, way 331531690) + Luftbild DOP20: G (Treppe 126562335, Mauer 2,7 × 7,8 m) hat genau diese Nachbarn – H (Rolltreppen Kr.67A/68A) 14,3 m westlich, I 14,5 m westlich und ~24 m voraus. Für H passt es nicht (I liegt in Flucht von H, G läge 14 m östlich).
- Die Beschreibung aus dem Luftbild (westliche Öffnung, 3 × 10 m, Rolltreppe) trifft auf H zu; der Scan selbst ist aber G (Treppe, keine Rolltreppe). Sicherheit: hoch.

## Dateien

- `pipeline/scans/kroepcke_eingang.py` – Scan → `data/pointcloud/stage/scan__kroepcke_eingang.npz` (**neue Stage-Datei**, 32,7 k Punkte; Flags zweiseitig + fein) + `data/pointcloud/scan_kroepcke_eingang.json`.
- `pipeline/scans/kroepcke_eingang_bau.py` – ersetzt in `data/ground_cache/ubahn.pkl` das generische G-Modell (Eingabe `ubahn_base.pkl`): Scan-Treppe + Deckenplatte s 7,6–10,3 + Gang + Verteilerebene (s 18,3–29, t −9,9…2,6), zweite Treppe (25 × 16 cm, Podest, 3 m breit) zur Ebene −2, Bahnsteig-Vorraum. `pipeline/ground/ubahn.py` ruft das am Ende selbst auf.
- danach `pipeline/ground/export.py` (alle Bodenkacheln + `collision_ground.glb` neu; inhaltlich ändert sich nur `ground_-1_1.glb`).
- `pipeline/scans/kroepcke_eingang_detailschnitt.mjs` – die ausgelieferte Detail-Straße (`web/assets/city/detail/street.glb`) lag ungeschnitten über G (der Fußabdruck `data/detail_replace/ubahn_G.json` wurde nie bis `web/assets` angewandt – G war vorher gar nicht begehbar). Das Skript schneidet nur G heraus (33 Dreiecke); Original in `data/detail_backup_vor_G/`. Andere Eingänge nicht angefasst (D, E, F, I sind offen; bei A/B liegt in 3 m Tiefe des Trogs Detailboden auf −0,6/+0,2 m – nicht weiter geprüft).
- Punktwolke: **neu abzutasten** sind `data/pointcloud/stage/detail__street.npz` und `data/pointcloud/stage/ground__ground_-1_1.npz` (gelöscht → `run_headless.py` tastet sie neu ab) und neu dazu `scan__kroepcke_eingang.npz`; dann `bl_tile` + `bl_light` (komplett).
- Auslöser „Wohin willst du?“: `pipeline/karte/build_stations.mjs` (G bekommt `zone`) → `stationen.json`; `web/js/karte.js` wertet `zone` aus (s 38,3–46, t −5,1…0,9, y < −8,34).
- Prüfszene: `bl_pruefung.py` → `kroepcke_eingang_pruefung.blend` (Scan als Punkte, Bauwerk, Kollision als Draht, begehbar ausgeblendet) + `vorschau_*.png`.

## H und I bis in die Verteilerebene (2026-11-23)

- `kroepcke_eingang_bau.py` `nachbarn_vertiefen()`: H (Rolltreppen Kr.67A/68A) und I (Treppe 331983711) aus `ubahn_base.pkl` werden auf die Ebene von G (y −5,336) vertieft: alles im Trog unterhalb y_top − 0,05 senkrecht gestreckt (H ×1,096 → Rolltreppen ≈ 32°, I ×1,113 → 29 Stufen à 17,6 cm), Trogwände bis unter die Ebene, Sturz (Stirnwand bei L_open) endet auf Hallendecke y −2,866. Tunnel + Stummelhalle von H und I entfallen. H hat jetzt auch Kollisionsplatten auf den Kammplatten oben/unten (vorher nur Rampe über das Stufenband → oben/unten Loch).
- Weststreifen (OSM 331531690: t −15,5…−12): t −16,3…−11,9, s vom Sturz H (≈ 9,3) bis Sturz I (≈ 31,6); die Halle von G reicht jetzt bis t −11,9 und ist über s 18,3…29 zum Streifen offen (zwei türkise Ovalstützen auf t −11,9, s 21,9 / 25,5). Wände Mosaik/Sockel/Lichtvoute, Lamellendecke mit Lichtbändern, Wegweiser vor beiden Füßen, Citylight an der Westwand. Boden als Polygon (ohne Kammplatten H / Aufmerksamkeitsfeld I).
- Scan-Punkte reichen nur bis t −9,9; westlich davon zeigt die Punktwolke das Modell.
- Menü: H und I haben `menue: false` (stationen.json) – sie lösen nichts aus, man läuft durch bis in den Vorraum von G (Zone wie bisher). A–F haben eine `zone` ab s > 9,5 (letzte Stufen/Treppenfuß) bis zum Ende der Stummelhalle, y unter y_top − 3,6 (build_stations.mjs `ZONE_AF`). Die Abblend-Zwischenlösung (`karte.halle()`, `art: 'halle'` in main.js) ist entfernt.
- Rolltreppen aller übrigen Eingänge (A–F, Steintor …) hatten dieselbe Kollisionslücke an den Kammplatten (man fiel oben nach ~0,7 m durch) – `nachbarn_vertiefen()` legt jetzt für jede Rolltreppenspur aus `layout.pkl` begehbare Kollisionsplatten oben/unten an (nur Kollision, keine Punkte).
- Licht: `bl_light.py` `INNEN` / `innenlicht()` – Rechteck im G-Rahmen (s −0,6…46,6, t −16,8…3,2), Punkte unter y −0,8 bekommen weich (voll ab −2,2) einen Deckenleuchten-Anteil (Boden 1,0 · Wand 0,70 · Decke 0,50, × AO) mit Farbe `INNEN_COL`. Gebackene Helligkeit (sRGB-Luma, Kachel-Auswertung) bei Faktor 1,55: Hallenboden 191 (Scan) / 211 (Weststreifen), Wände ~180, Tröge H/I/G 140–153, Vorraum ~189, Straße ringsum ~109 (bei 1,95 war der Boden mit ~227 schon ausgewaschen). Weitere unterirdische Bereiche können als weiteres Rechteck in `INNEN` ergänzt werden. ACHTUNG: bl_light überschreibt die Kachelfarben – nie zweimal hintereinander ohne bl_tile laufen lassen (`--nur-licht` nur direkt nach bl_tile).
- Geprüft im Spiel (window.__game, Mesh- und Punktmodus): Straße → G-Treppe → Gang → Halle → 2. Treppe → Vorraum; Straße → H (Rolltreppen-Rampe) → Weststreifen → Halle → Vorraum; Straße → I → Weststreifen → Halle → Vorraum; H → Streifen → I wieder hoch zur Straße. Menü jeweils erst im Vorraum (y −9,34). C/D/E/B/F/A lösen am Treppenfuß aus.
- FALLE (`add()` in kroepcke_eingang_bau.py): bei begehbaren Teilen mit Normale nach unten dreht `add` die Dreiecke UND negiert `nrm` – Teile mit schon korrekten `nrm`, aber falscher Wicklung bekommen so Normalen nach unten (Boden schwarz im Mesh-Modus, in der Punktwolke als Decke beleuchtet). Neue Böden daher selbst nach oben gewickelt übergeben.

## Offen

- Die alte Brüstung von G umfasst weiter die ganze Geländeöffnung (10,3 m); die Treppe ist ab 7,6 m mit einer Platte überdeckt, dort steht eine neue Stirnbrüstung.
- Der Rest der Verteilerebene östlich von G (OSM t 2,6…14, Treppen/Rolltreppen Kr.65A/66A zur Ebene −2 bei t 9…11) ist nicht gebaut; die Ostwand der Halle steht bei t 2,6 (Scan-Rand).
- Die Rolltreppen von H fahren nicht (man läuft die Rampe hinunter).
