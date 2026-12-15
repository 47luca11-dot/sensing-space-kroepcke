# Missionen (Missions-HUD + Zielpunkt, Stand 10.12.2026)

Luca: „es soll auch ein interface geben wo missionen angezeigt werden – wenn man zu bestimmten orten gehen soll, gibt es einen
leuchtenden punkt und eine distanz anzeige“.

## Was man sieht
- **Anzeige oben links**: Missionstitel (gold), aktueller Schritt, darunter `128 M · NW   P · MISSIONEN` (bei Ausrüstung `2/4 GEFUNDEN`).
  Ersetzt die alte Ziel-Zeile von WBP_Prolog (die wird jedes Bild ausgeblendet, prolog.py bleibt unverändert).
- **Zielpunkt**: leuchtender, pulsierender Punkt (Ring läuft nach außen) über dem Ziel, darüber der Name (KIOSK, LASTENAUFZUG …),
  darunter die Distanz in Metern. Ist das Ziel nicht im Bild oder hinter der Kamera, zeigt ein leuchtender Pfeil am Bildschirmrand
  die Richtung (mit Distanz). Näher als 4 m: Punkt aus (in der Kapsel nicht, dort ist alles nah).
- **Lichtsäule** (60 m, additiv, ohne Nebel) + Punktlicht am Ziel, ab 15 m Abstand – sieht man über die Dächer.
- **Banner** „NEUE MISSION“ / „MISSION ABGESCHLOSSEN“ oben mittig.
- **Übersicht Taste P** (J ist Kameradrehung): alle Missionen links (Haupt/Neben, Stand), rechts Beschreibung + Schritte
  (`—` erledigt, `›` aktuell, `·` offen). W/S wählen, Enter verfolgen, P schließen. Die Figur steht, solange sie offen ist.
- Aus bei Startbildschirm, Pause, Karte (M), Inventar (I).

## Dateien
| Datei | Inhalt |
|---|---|
| `Scripts/spiel/mission.py` | Logik + Zeichnen (Modul in `kern.installieren`) |
| `Scripts/spiel/story.py` → `MISSIONEN`, `MISSION_ORT`, `MISSION_*` | Texte (Platzhalter-Namen wie überall) |
| `Scripts/mission/ue_mission_assets.py` | baut `/Game/Mission`: `M_UI_Leuchtpunkt`, `M_UI_Zielpfeil`, `M_UI_Verlauf`, `M_Mission_Saeule`, `UI/WBP_Mission`, `BP_MissionWirt`, `L_MissionPool` |

Bau im Mini-Projekt Prolog_Bau: Pfad dieser Datei (ASCII, ohne BOM) nach `Prolog_Bau/Saved/prolog_skript.txt`, dann `bau.ps1` (ohne
Argument), danach `Prolog_Bau/Content/Mission` nach `KroepckeUE/Content/Mission` kopieren. Fehlt das Level, bleibt mission.py stumm.

## Woher der Fortschritt kommt
- **Prolog**: `prolog.PR["ziel"]` (gesetzt von `prolog.ziel(key)`) → Mission + Schritt nach `story.MISSIONEN`. Der Punkt erscheint
  nur, solange `PR["ziel"]` genau dieser Schlüssel ist (nicht im Lift, nicht bei Blende > 0,5).
- **Ausrüstung** (Nebenmission, erst nach dem Prolog oder ohne Prolog): `ausruestung.A["fund"]` / `A["gefunden"]`; Ziel ist das
  nächstgelegene nicht gefundene Fundstück.
- **Andere Module** (Akt 2, Bahn …):
  ```python
  mm = K.modul("mission")
  mm.ORTE["bahn_steig"] = lambda S: unreal.Vector(x, y, z)      # oder ein Actor
  mm.eigene(S, "bahn", "STADTBAHN", [("bahn_steig", "Geh zum Bahnsteig"), ("bahn_fahrt", "Fahr zum Ziel")], text="…")
  mm.schritt(S, "bahn", "bahn_fahrt"); mm.fertig(S, "bahn")
  ```

## Geprüft (10.12., eigenes -game im Template-Level, Saved/Screenshots/WindowsEditor/ScreenShot00595–00603)
Pool lädt, Anzeige oben links, Punkt mit Name + Distanz, Randpfeil (Ziel hinter mir), Übersicht P, Lichtsäule + Licht.
Nur offline (unreal-Attrappe) geprüft: Prolog-Schritte, Ausrüstung, Banner – im Kröpcke-Level noch nicht gesehen (RAM).
Fallen: `Shot` fotografiert ohne UI → `Shot showui`. ObjectBounds im Säulen-Shader lieferte keine brauchbare Höhe → Basis/Hoehe/Radius
setzt mission.py als MID-Parameter. Leuchtkraft der Säule hängt stark an der Belichtung: 60+ war im Template-Level reines Weiß.

## Abstimmen
`mission.HELL_REAL` / `HELL_VIRTUELL` = (Säulen-Leuchtkraft, Punktlicht) je Welt; Farben in den Materialparametern `Farbe`/`Kern`.
Offline-Test (unreal-Attrappe): Scratchpad `mission_test/lauf.py` der Sitzung vom 10.12.
