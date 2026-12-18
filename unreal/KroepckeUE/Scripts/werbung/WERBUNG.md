# Medienfassaden am Kröpcke – Unreal (Mo, 16.12.2026)

Umsetzung des Briefs „Kröpcke: The advertisement of a perfect world“ für das Unreal-Spiel, übertragen aus der Browser-Fassung (`web/js/werbung.js`, Doku `story/medienfassaden_kroepcke.md` auf Branch `mohammad/medienfassaden`).

**Stand: gebaut, aber noch nie in Unreal gestartet.** Auf dem Mac gibt es kein UE 5.8. Ohne Unreal geprüft wurden:
- die Videos (decodiert mit macOS/AVFoundation, 110 s, H.264),
- die Laufzeitlogik `spiel/werbung.py` gegen einen nachgebauten `unreal`-Ersatz (260 s Spielzeit mit allen Ebenenwechseln).

Die Bau-Skripte selbst (Material, Medien, Level, Strahltest) liefen noch nie.

## Was es ist

Sieben große LED-Screens rund um die Kröpcke-Uhr. Sie werben für das Gerät **TORQ** des Studios **MERIDIAN** (Namen aus `spiel/story.py` NAMEN). Es gibt zwei Ebenen:

| Ebene | wann | was |
|---|---|---|
| **VR** | normale Karte, virtuelle Welt, mit Brille | Hochglanz-Kampagnen: „UPGRADE YOUR EXISTENCE.“, „BE ANYONE.“, „THE REAL WORLD IS OPTIONAL.“ … |
| **Code** | Code-Ansicht (Taste Ö, `splats.SP["ho"]`), echte Welt ohne Brille (`welten.WE["zustand"] == "real"`) | dieselben Flächen als interne Steuerung: TRUE OBJECTIVE: BEHAVIORAL CONTROL, Nutzerprofile, Monetarisierung, Überwachung |
| kurz Code | verschlissene Brille reißt (`S["holo_flacker"]`) | Code blitzt auf allen Screens auf |
| Kacheln | Brillen-Glitch (`S["brille_glitch"]`) | einzelne Kacheln reißen kurz in den Code auf |

Zum Wechsel zwischen den Ebenen:
- Er läuft als Welle vom Spieler über den Platz (0,022 s je Meter).
- Die Fläche bricht dabei in Kacheln auf, mit leuchtenden Fugen.
- Dazu spielt der UI-Ton „auf“ bzw. „zu“ über `S["ui_ton"]`.

**Übernahme:** Nach 24 s und danach alle 110 s laufen alle Screens gemeinsam: Countdown, eine Lichtwelle über alle Flächen, dann TORQ / NOON.

**Hero-Screen** (NW-Eckhaus, 12,4 × 7 m):
- Bei Launch und Übernahme öffnet er sich zu einem Schaukasten mit Parallaxe im Shader (2,6 m Tiefe).
- Das 3D-Produkt tritt heraus: vorerst `SM_Brille` als Platzhalter.
- In der Code-Ansicht wird das Produkt zum Drahtgitter, und drei Sensor-Kegel zielen auf den Spieler.

Vorschau aller Motive ohne Unreal: `web/werbung_vorschau.html` (Dev-Server web/, Port 5177), z. B. `werbung_vorschau.html?alle&t=8`.

## Dateien

| Datei | Inhalt |
|---|---|
| `Content/Movies/Werbung/<id>.mp4` | je Screen ein 110-s-Zyklus, **oben VR, unten Code** (immer synchron), 30 fps, H.264, zusammen 184 MB – nicht im Repo, siehe unten |
| `Import/werbung/werbung_plan.json` | Zeitplan je Screen (Kampagnen-Slots, Übernahme), Lichtfarben je 0,25 s für beide Ebenen |
| `Import/werbung/werbung_platz.json` | entsteht beim Bau: gemessene Lage je Screen |
| `Scripts/werbung/ue_werbung_bau.py` | Bau im Editor: Material, Medien-Assets, Nachlade-Level `/Game/Werbung/L_Werbung` |
| `Scripts/werbung/werbung_screen.hlsl` | Shader der Screens (Custom-Knoten) |
| `Scripts/spiel/werbung.py` | Laufzeit: Level nachladen, Videos im Takt halten, Ebenen, Welle, Schaukasten, Produkt, Licht |
| `Scripts/spiel/kern.py` | nur `"werbung"` in `installieren()` ergänzt |
| `pipeline/werbung_video/render.mjs` + `web/werbung_render.html` | Videos neu erzeugen (Chrome, keine Zusatzprogramme) |

## Videos fehlen im Repo (LFS-Kontingent voll)

Beim Hochladen am 16.12. war das Git-LFS-Kontingent des Repos aufgebraucht. Deshalb sind die 7 Videos **nicht** im Pull Request.
Zwei Wege:
- Selbst rendern (etwa 2 Minuten), siehe „Videos neu rendern“ unten. Sie landen in `Content/Movies/Werbung/`.
- Oder die Videos von Mo direkt bekommen und nach `Content/Movies/Werbung/` legen.

Zeitplan und Lichtfarben (`Import/werbung/werbung_plan.json`) sind im Repo. Beim Rendern werden sie neu geschrieben, mit denselben Werten.

## Bauen und starten

1. Kröpcke-Editor offen. Dann: `python Scripts/ue_run.py Scripts/werbung/ue_werbung_bau.py`.
   - Das Skript lädt `/Game/Maps/Kroepcke` und misst die Fassaden mit Strahlen nach.
   - Danach legt es `/Game/Werbung/L_Werbung` an und lädt am Ende wieder die Karte.
   - In der Ausgabe steht je Screen „gemessen …“ oder „verworfen …“. Bei „verworfen“ gilt der Browserwert. Die Lage steht danach in `werbung_platz.json`.
2. Spiel starten (PIE oder `Kroepcke spielen.bat`). Im Log muss `[spiel] werbung: bereit [...]` erscheinen.
3. Test über Remote-Python:
   - `import spiel.werbung as w; w.info()` zeigt den Zustand.
   - `w.zur_uebernahme()` startet die Übernahme in 1 s.
   - `spiel.kern.TEST["werbung_code"] = 1` erzwingt die Code-Ebene, `= None` schaltet zurück auf automatisch.

Wie Prolog und Mission verändert das Modul nichts an der Kröpcke-Karte. Python kann im Spiel keine Actors erzeugen; deshalb liegen alle Teile versteckt bzw. fertig in `L_Werbung`.

## Abstimmen (ohne Neubau, oben in `spiel/werbung.py`)

- `WB["hell_vr"]`, `WB["hell_code"]`: Helligkeit der Ebenen.
- `WB["anpassung"]`: 0 bedeutet, die Screens ignorieren die Augenanpassung und sind bei Tag und Smog gleich hell.
- `WB["gamma"]`: auf 2.2 stellen, falls die Videos blass wirken, auf 0.45, falls zu dunkel. Das hängt vom Farbraum der Media-Textur ab.
- `WB["licht"]`: Stärke der Rechtecklichter vor den Screens.
- `EBENE["real_ohne_brille"]`: 0, falls die echte Welt auch die schöne Werbung zeigen soll.
- `PRODUKT["yaw"/"neigung"]`: falls das Produkt falsch herum steht.

Lage und Größen ändern: in `SCREENS` oben in `ue_werbung_bau.py` und neu bauen. Für Größe und Seitenverhältnis müssen auch die Videos neu gerendert werden.

## Videos neu rendern (z. B. bei anderen Namen)

```
# Dev-Server für web/ (Port 5177, z. B. `python -m http.server 5177` im Ordner web/) und ein Chrome mit Debug-Port:
chrome --headless=new --remote-debugging-port=9333 --user-data-dir=<leerer Ordner>
node pipeline/werbung_video/render.mjs                 # alle Screens, ~2 min
MARKE=MERIDIAN PRODUKT=TORQ WORT1=TORQ WORT2=NOON node pipeline/werbung_video/render.mjs hero
```

## Was beim ersten Lauf schiefgehen kann (bitte darauf achten)

- **Media-Assets anlegen:** Die Fabriken `FileMediaSourceFactoryNew`, `MediaPlayerFactoryNew` und `MediaTextureFactoryNew` werden über Python angesprochen. Fehlen sie, legt das Skript die Assets ohne Fabrik an. Der Pfad `./Movies/Werbung/<id>.mp4` ist relativ zu `Content/`.
- **Videos spielen nicht:** Unter Windows spielt Electra/WMF H.264 normalerweise ab. Bleibt ein Screen schwarz, zuerst `MP_<id>` im Editor öffnen und abspielen.
- **Material:** Der Custom-Knoten bekommt Welt- und Kameraposition direkt. Falls UE 5.8 dort wegen Large World Coordinates meckert: `WP`/`CP` über einen *Transform Position*- oder *LWC*-Knoten zuführen. Zur Not liefert die Weltposition-Option „Camera Relative“ dieselbe Rechnung mit `Mitte` minus Kamera.
- **Strahltest:** Er braucht Kollision an den Kachel-Meshes. Treffen die Strahlen Bäume oder Markisen, wird die Messung verworfen.
- **Produkt:** Ausrichtung und Pivot von `SM_Brille` sind nicht bekannt. Größe wird aus den Bounds berechnet. Für die Lage gibt es `PRODUKT` in `werbung.py`.
- **Kegel:** `/Engine/BasicShapes/Cone` wird mit der Spitze (+Z) ans Produkt gedreht. Falls er falsch herum steht, in `_produkt` `make_rot_from_z` umdrehen.

## Offen

- Ein echtes TORQ-Modell (Nackenkragen) statt `SM_Brille` als Produkt.
- Ton der Übernahme (Countdown, Bass) über `spiel/sound.py`.
- Leistung: 7 Videos dekodieren gleichzeitig. Bei Bedarf ferne Screens mit kleinerer Auflösung rendern (`render.mjs` → `KBIT`, Format in `web/js/werbung_kampagnen_basis.js` FORMATE).

## NOON + gecrackte Brille (17.12.2026, Auftrag Luca) – noch NICHT im Spiel getestet

Die Screens hängen auch in NOON (Prolog `virtuell` und freies Spiel `normal` mit angelegter Brille). Zwischendurch reißt der Screen auf, den der
Spieler gerade ansieht, und zeigt 1–3 s die Code-Ebene (versteckte Botschaft). Regler: `RISS` in `spiel/werbung.py`; von Hand `w.riss("hero")`, `w.riss("alle", 3.0)`.
Der kurze Prolog-Glitch (echte Stadt blitzt durch) zeigt die Botschaften sofort. Bildzucken: `scan.bild_riss`. Gilt für jede Figur.

- **Aus/an:** `Saved/werbung_aus.flag` vorhanden = ganz aus (seit 17.12. für die Demo gesetzt). Zum Testen löschen, dann Spiel neu starten.
- **Test:** `Scripts/werbung/test/w.sh start | py "<code>" | shot <name> | ende` (eigene Sperre), `sim.py` = Logik ohne Unreal (aus dem Ordner KroepckeUE starten).
- **Lage:** Bau vom 16.12. 23:27 ohne Fassadenmessung (0 Treffer). `test/messen.txt` misst im laufenden Spiel nach (über `ue_run_pid`).
- **Zu prüfen:** Lage, Lesbarkeit der Botschaften, Bildrate mit 7 Videos, Verhalten im Holo-Modus.
- Alte Fassungen: `Saved/sicherung/2026-12-16_vor_werbung_riss`.

## Erster Spieltest 17.12.2026, 13:30–14:07 – Screens sind AN

`Saved/werbung_aus.flag` gelöscht (Kopie in `Saved/werbung_sicherung_1712/`). Neu gebaut mit Fassadenmessung, alle 7 gemessen. Beweisbild: `Saved/werbescreens_test_1712.jpg`.

Zwei Fehler behoben:
- **Alle Screens schwarz:** `werbung_screen.hlsl` ignorierte Augenanpassung unter 1e-4. Bei Tag liegt sie um 3e-5, die Screens waren 40000-mal zu dunkel. Schwelle jetzt 1e-9 (0 in Lumen-Durchgängen fällt weiter auf 1).
- **Hero 3,2 m zu tief:** `boden()` maß mit einem Strahl und traf vor H&M den U-Bahn-Abgang (−319 cm). Jetzt 3×3 Strahlen, oberes Viertel.

Geprüft: Lage aller 7 (ecke liegt jetzt um die runde Ecke statt im Glastreppenhaus), Helligkeit bei Tag, Risse der Brille in NOON (`w.riss`, ~1 Riss je 20 s), Bildrate 28 fps im 1080p-Fenster, gleich mit und ohne Videos.
Nicht geprüft: Holo-Modus, Smog/Nacht-Helligkeit, Prolog-Glitch, Übernahme-Schaukasten mit Produkt. Sicherung vor dem Neubau: `Saved/werbung_sicherung_1712_1341/`.
