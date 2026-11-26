# Gottfrieds Feinkiosk – neuer LiDAR-Splat-Scan (Stand 25.11.2026)

Ersetzt den alten Innenraum (Splats innen1/innen3/innen2 + LiDAR Lager/WC, `pipeline/scans/kiosk_innen/*`). Im Spiel gibt es jetzt
nur noch den Verkaufsraum; Lager, WC und Werkstatt sind weg. Die alten Dateien liegen in `archiv/kiosk_innen_alt/`.

Quelle: SplatKing-LiDAR-Aufnahme vom 23.11.2026 (`documents-export-2026-11-24.zip` → `LidarSeries_20261123_223947/06_export/*.ply`),
Scan-Frame +Y oben, Meter, Boden y = −1,262.

## Lage
Die Ladentür des Scans (Türwand u = −3,15, Tür v −2,12…−0,98 im gedrehten Scan-Rahmen u/v, `angle.npy`) sitzt auf der Ladentür in der
Rückwand der Kiosk-Nische des Hausmodells (`build_gottfried.py`: Nische n = −2,2, Tür u 2,06…3,04), Türwand parallel zur Holzmarkt-Fassade:
`u_haus = v + 4,10`, `n = −5,35 − u`. Damit liegt auch die kleine Ausbuchtung neben der Tür hinter der Fassade, der Raum steht parallel zu
beiden Fassaden. Boden im Spiel −1,879.

## Schritte (aus `output/hannover`)
1. `crop.py` / `obstacles.py` (hier im Ordner, aus der ersten Einpassung): Ladenpolygon `keep_poly.json`, Kundenstopper `sign_box.json`
   entfernt → `kiosk_crop.ply`; Hindernis-Boxen `obst_boxes.json` (Bierpyramide, Regale, Kühlschränke, Theke, Sessel …).
2. `python -I pipeline/scans/kiosk_innen/neu_lidar/einbau.py <kiosk_crop.ply>` (numpy, scipy, trimesh, shapely) schreibt:
   - `web/assets/city/scans/gottfried_innen.ply` → danach `splat-transform -w gottfried_innen.ply -H 1 gottfried_innen.spz` (PLY löschen)
   - `web/assets/city/scans/gottfried_innen.json` (kiosk.js: Grundriss, Boden, Ursprung, Ausblend-Box; `ply` zeigt auf die .spz)
   - `pipeline/scans/kiosk_innen/puzzle/innen_grundriss.json` (Ladenpolygon, 0,3 m Mindestwand zur Außenkante, Türdurchgang)
   - `data/landmarks_raw/gottfried_innen_kollision.glb` (Boden, Wände mit offener Tür, Decke, Hindernis-Boxen; Tür und Platz des
     Kundenstoppers frei)
   - `data/pointcloud/stage/scan__gottfried_innen.npz` (feine Punkte, Flags 1|2|8)
3. Hausmodell neu (EG-Hohlraum = neuer Grundriss, Innenflächen hell verputzt, kein Kundenstopper):
   `"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b --factory-startup -P pipeline/scans/kiosk_innen/neu_lidar/haus_headless.py`
4. Web-Kopien: `npx -y @gltf-transform/cli@4 optimize data/landmarks_raw/<f>.glb web/assets/city/landmarks/<f>.glb --compress meshopt
   --texture-compress false --simplify false --instance false --join false` für `gottfried_holzmarkt6` und `gottfried_innen_kollision`;
   Bounds/Dreiecke der beiden Einträge in `manifest.json` anpassen.
5. Punktwolke: `data/pointcloud/stage/landmarks__gottfried_holzmarkt6.npz` löschen, dann
   `blender -b --factory-startup -P pipeline/pointcloud/run_headless.py`.
