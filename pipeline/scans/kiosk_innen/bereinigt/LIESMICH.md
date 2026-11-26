# Kiosk innen – Bereinigung (26.11.2026)

Arbeitsordner = `KIOSK_ARBEIT` (Standard: dieser Ordner). `orig.ply` = alte `gottfried_innen.spz` (Git-Stand vor dem 26.11.) per
`npx @playcanvas/splat-transform gottfried_innen.spz orig.ply`, Koordinaten relativ zu `ursprung` aus `gottfried_innen_ursprung.json`.

0. `analyse.py` (schreibt P/op/sc/C.npy aus orig.ply)
1. `floater_filter.py mitte=0.08 achse=0.05 ant=0.5 gd_s=0.05 gd_o=0.25 out=clean3` – Raumvolumen, Abstand zu dichten Oberflächen,
   große Splats entlang ihrer Achsen, große+durchsichtige, Inseln (-> clean3.ply, clean3_keep.npy). Strengere Werte (mitte 0.06) fressen Wände.
2. `boden_zurueck.py` (Material/Licht-Sitzung) – dünnen Boden + Teppich wieder dazu -> `kiosk_innen_bereinigt_mitBoden.ply`
   -> `splat-transform … web/assets/city/scans/gottfried_innen.spz`.
3. `boden_textur.py <ziel.jpg>` – Draufsicht der Boden-Splats (Push-Pull-Lückenfüllung) -> `web/assets/city/scans/gottfried_boden.jpg`;
   `bodenTex` in `gottfried_innen.json` (y = Bodenmitte − 1,2 cm). kiosk.js legt damit eine deckende Bodenplatte über den Stadtboden.
4. `hindernisse.py src=clean3` – Hindernis-Boxen nur aus dichten Splats 0,12–1,40 m über Boden -> `neu_lidar/obst_boxes.json`,
   dann `neu_lidar/einbau.py dummy --ohne-splats` + gltf-transform (README dort) -> `gottfried_innen_kollision.glb`.
