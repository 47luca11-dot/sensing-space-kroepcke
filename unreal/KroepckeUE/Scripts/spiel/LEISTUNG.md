# Leistung Richtung 60 fps (Stand 14.12.2026, 07:10)

## Kurzstand
In dieser Nacht lief **keine eigene Messung**. Von 03:40 bis 07:10 war Unreal durchgehend belegt: erst der Europa-Haus-Editor
(PID 42936, `europahaus.lock`), dann `ue_effekte.lock` und ab 04:46 das Glas-UI-Testspiel (PID 34488, `glas_ui.lock`).
Zeitweise waren auch weniger als 25 GB Commit frei. Deshalb gibt es **keine neuen Vorher/Nachher-Zahlen und keine geänderten Werte**.
`leistung.py` ist unverändert, die Sicherung liegt in `Saved/leistung_vor_60fps_1412.py` (identisch).

## Ausgangszahlen (alt, nicht neu gemessen)
| Szene | fps | GPU ms | Game ms | Quelle |
|---|---|---|---|---|
| Kröpcke-Kern (PIE, SP 80) | 28–42 | 21–34 | 13–15 | `Saved/_fps_mess.txt` Zeilen 30–55 |
| Fernkacheln Oper / k_344_-172 / k_0_-344 | 54–60 | 14,6–16,6 | 12–13 | ebenda |
| Effekte-Agent 1066×666: normal / Holo / Brille auf | – | 17,4 / 21,4 / 26–28 ms Bild | – | Auftrag |

Diese Zahlen stammen überwiegend aus PIE, nicht aus `-game`. Vergleichbare `-game`-Zahlen mit 2560×1600 und SP 60 fehlen noch.

## Fertige Messwerkzeuge (`Scripts/leistung/`)
- `start.ps1`: startet `-game -fullscreen` wie `Kroepcke spielen.bat`, mit eigenem Log `SpielLeistung.log`, und schreibt `Saved/_locks/leistung.lock`.
- `ue.py`: Remote-Python nur an das eigene Spiel (erkennt es an `SpielLeistung` in der Kommandozeile).
- `t.sh`: `taste "Enter"`, `py "<code>"`, `datei <datei>`.
- `mess.sh <name> "<cvar wert;...>" [bilder]`: setzt die cvars, wartet 90 Bilder und nimmt dann ein CSV-Profil über N Bilder auf.
  `lies.py` gibt danach Median-Frame/Game/Render/RHI/GPU, GPU p10/p90 und die teuersten GPU-Durchgänge aus (dafür vorher `r.GPUCsvStatsEnabled 1` setzen).
  Die Ergebnisse landen zusätzlich in `Saved/leistung_mess_1412.txt`.
- `pose_spiel.txt` mit `pose(x, y, z, yaw, pitch)` hält die Kamera fest für A/B-Bilder. `shot.sh <PID> <TAG>` holt vorher das Fenster nach vorn und speichert nach `Saved/LeistungShots`.
- `frei.ps1` / `warte.sh`: warten, bis kein fremdes Lock und kein fremder Editor mehr da ist und mindestens 25 GB Commit frei sind.
- Ablauf für den nächsten Lauf: `warte.sh` → `start.ps1` → Start-Enter → `Saved/profil_an.flag` anlegen → `mess.sh` je Szene, also Kern, Brille an (N) und die drei Fernkacheln wie in `_fstest.sh` → Flag wieder löschen.

## Befunde aus dem Code (Kandidaten, Gewinn im Spiel noch NICHT gemessen)
1. **gelaender.ziel()** prüft jedes Bild alle 434 Geländer-Segmente (16 Geländer) in reinem Python.
   Vorschlag: ein Raster mit 10 m Zellen, in dem jedes Segment um 270 cm erweitert eingetragen ist. `ziel()` prüft dann nur die Zelle der Hüfte.
   Getestet wurde nur außerhalb von UE: 20 000 Zufallsfälle ohne eine Abweichung, 0,49 → 0,07 ms je Aufruf in reinem Python.
   Nicht eingebaut, weil der Test im Spiel fehlt.
2. **scan.tick** kopiert jedes Bild die komplette PPV-`settings`-Struktur hin und zurück, um `auto_exposure_bias` zu setzen.
   Besser: nur schreiben, wenn sich der Wert ändert. Ohne Brille bleibt er gleich.
3. **splats.zeichnen**: Je Bild laufen etwa 64 `get_socket_transform`-Aufrufe plus Matrixrechnung in Python plus bis zu 192 MPC-Schreibvorgänge.
   Vermutlich der größte Python-Posten. Erste Verbesserung: die Parameternamen `"B%03d"` vorab berechnen und Funktionen lokal binden.
   Mehr bringt nur eine andere Bauweise, z. B. die Hautmatrizen auf der GPU aus dem Skelett lesen.
4. **hud.tick** fragt jedes Bild Viewport-Größe und Skala ab und setzt `set_global_time_dilation` auch dann, wenn sich nichts geändert hat.
   Klein. Ein anderer Agent arbeitet gerade an hud.py (Inventar), deshalb nur nach Absprache ändern.
5. **Punktbudget der Brille**: Der Pausen-Regler `opt-dup` setzt `r.LidarPointBudget = 2 000 000 × Wert`. Gespeichert ist 3, also 6 Mio.
   Ein kleineres Budget müsste über diesen Regler oder `leistung.py` laufen, sonst überschreibt die Option es beim Start.
   Bis 1,5–2,5 Mio. erst per A/B-Bild prüfen.
6. GPU-Hebel für die A/B-Reihe, in dieser Reihenfolge:
   - `r.Lumen.ScreenProbeGather.DownsampleFactor`
   - `r.Lumen.Reflections.DownsampleFactor` und `MaxRoughnessToTrace`
   - `r.Shadow.Virtual.ResolutionLodBiasDirectional`
   - `r.VolumetricFog.GridPixelSize`
   - Scalability-Gruppen einzeln von 3 auf 2 (GI, Reflexion, Schatten, PostProcess)
   - SP 60 gegen 50 mit TSR
   - danach DLSS

## DLSS – braucht Lucas Entscheidung bzw. direkte Bestätigung
- Offizielle Quelle: developer.nvidia.com/rtx/dlss/get-started, Datei `2026.10.16_ue5.8_dlss4.5plugin_v8.9.0.zip`.
  Das ist Plugin 8.9.0 für UE 5.8 mit SL 2.14.16 und NGX 310.9.16. Größe 1 166 608 575 Byte (≈1,17 GB).
  Der Link leitet ohne Anmeldung auf den NVIDIA-CDN `developer.download.nvidia.com` weiter. Hash oder Signatur bietet NVIDIA nicht an.
- **Nicht heruntergeladen.** Die Freigabe kam nur weitergeleitet über den Koordinator. Nach meinen Regeln muss Luca Downloads selbst bestätigen.
  Mit der Datei gilt außerdem die NVIDIA-Lizenz.
- Laut einem Forumsbericht stürzten UE 5.8 und gebaute Spiele mit einer *selbst gepatchten* Fassung ab, sobald Frame Generation an war.
  Die offizielle 8.9.0 ist neuer. Trotzdem erst testen.
- Erwartung (Schätzung, nicht gemessen):
  - DLSS-SR „Quality“ statt TSR bei gleicher Pixelzahl: Bild etwa gleich oder besser, GPU etwa 0,5–1,5 ms weniger, weil der TSR-Durchgang wegfällt.
  - „Balanced“ (≈58 % Auflösung) zusammen mit dem gesparten TSR: im Kern vermutlich 3–6 ms weniger.
  - Frame Generation: angezeigte fps etwa ×1,6–1,9, also aus 35 fps im Kern etwa 55–65 fps angezeigt. Die Reaktion bleibt bei der Grund-Bildrate, und FG kostet zusätzlich etwas Grafikspeicher (8 GB sind schon knapp).
- Einbau nach Freigabe:
  1. ZIP in einen leeren Ordner laden.
  2. `Plugins/DLSS` (und ggf. `Streamline`) nach `KroepckeUE/Plugins/` kopieren.
  3. Vorher `KroepckeUE.uproject` sichern.
  4. Plugin aktivieren, das ZIP löschen.
  5. In `leistung.py` zur Laufzeit `r.NGX.DLSS.Enable 1` und die Qualitätsstufe setzen, FG getrennt über `r.Streamline.DLSSG.Enable`.

## Offen
- Der komplette Messlauf (Schritt 1–3 des Auftrags), sobald Unreal frei ist.
- Patches 1 bis 4 einbauen und im Spiel prüfen, mit `profil.txt` vorher/nachher.
- DLSS nach Lucas direkter Bestätigung.
