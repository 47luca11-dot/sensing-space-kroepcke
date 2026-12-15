# Ausrüstung – Stand 09.12.2026 ~21:15

Auftrag (Luca): Ausrüstung (Scan-Brille, Grappler, Sprungdüsen, Sprungfedern) als im Spiel sammelbare Gegenstände, in Blender
modelliert, an allen Figuren tragbar, in Unreal. Mos Animationen hat die Sitzung "Mo's GitHub updates to Unreal Engine" übertragen
(parkour.py, kern.py, grappler.py, hud.py, scan.py gehören ihr – nicht anfassen; ihre Anschlüsse an ausruestung.py sind drin).

## Fertig
- Modelle (je Ordner bau_<teil>.py, <teil>.blend, Vorschauen, eigene STAND.md/Prüfdatei):
  brille/ (16 Teile), grappler/ (20, Klauen mit drehachse_welt/klappwinkel_auf_grad), duesen/ (9: Rückeneinheit, Gurte, Wadenbooster), federn/ (16).
- `passform.py` – an alle Figuren angepasst + exportiert: Import/Ausruestung/{bv9,bv10,bv11,bv12,andis}/SK_Aus_<Teil>_<Name>.fbx,
  Mech nur Federn (Import/Figuren/mech/mech_c.blend = mech_ue.blend in Metern; Mech: Skalierung 0,6–1,7 und +5 cm Strahlweite).
  Kein Teil im Körper (radiale Prüfung); bewusst weit weg: Grappler-Haken/LED (Konstruktion), Brillen-Gelenke Luca2/Andis.
  Neu 21 Uhr: Hüllen schieben Schale+Polster gemeinsam (Max je Winkel/Höhen-Feld), starre Baugruppen nur von Haut hinter sich wegschieben.
- `fund.py` – Import/Ausruestung/fund/SM_Aus_<Teil>.fbx.
- UE (Editor 25184, 21:05): ue_aus_import.py -> 21 SK + 4 SM in /Game/Ausruestung, MI_Aus_* (Eltern M_Mech);
  alte /Game/Spiel/Brille/SM_Brille: 9 leere Slots (fehlendes AR_Akku_Grau) mit MI_Aus_Polymer_Grau gefüllt.
  ue_aus_level.py -> Aus_Trage_* + Aus_Fund_* + Licht im Level (Ordner Spiel_Laufzeit), nur aktuelles Level gespeichert.
  Fundorte (Browser-m, UE ×100, Boden per Strahl geprüft): Brille (8,-6) Kröpcke z -23; Grappler (30,5) vor dem Café-Pavillon z -38;
  Federn (-55,-6) Georgstraße z 29; Düsen (-20,70) Dach Kröpcke-Center z 2218 (nur mit Grappler).
- `spiel/ausruestung.py` – is_hidden() gibt es in Python nicht -> eigener Zustand d["zeigen"] (behoben 21:06).
  Im -game-Test (LOG=SpielAus): alle 4 Trage-Actors hängen an der Figur (Carlos, SK_Aus_*_Carlos), keine Fehler mehr.

## Offen
0. ERLEDIGT 10.12. 00:07: Fundstücke waren 100× zu groß (fund.py global_scale 100 + UE-Umrechnung); fund.py korrigiert,
   ue_fund_import.py im Editor 34804 gelaufen, gespeichert. Halbe Ausdehnung jetzt (cm): Brille 15×15×5, Düsen 21×9×27,
   Federn 10×14×22, Grappler 13×7×12. Die Laufzeit-Notlösung in spiel/ausruestung.py (Skalierung 0,01 ab >500 cm) greift
   damit nicht mehr und kann raus. Sichtprüfung im Spiel am Fundort steht noch aus.
   Sichttest 22:10 bestanden: LUCA 1 trägt Jetpack, Grappler, Brille im Spiel (Saved/Screenshots/WindowsEditor/HighresScreenshot00016.png);
   zuruecksetzen() -> alle "NICHT GEFUNDEN", Teile verschwinden von der Figur.
   Aufheben im Spiel noch NICHT getestet (00:30 nur 7 GB Commit frei; -game braucht ~19 GB – vorher prüfen, sonst lagert der Haupteditor aus).
1. Sichttest im Spiel: Test-Spiel wurde für die Datensturm-Sitzung (Speicher) geschlossen. Beim nächsten Start: Menü per
   K.TEST["einmal"].add("Enter") verlassen statt S.clear() (sonst bleibt die Menükulisse), dann HighResShot 1600x1000
   (Saved/Screenshots/WindowsEditor). Testhilfen: scratchpad ue/run_pid.py <datei> SpielAus|editor (Code per exec-Wrapper schicken,
   Dateien mit Kommentar am Anfang deutet Remote-Exec sonst als Pfad).
2. Aufheben testen (TEST alles_frei aus, ausruestung.zuruecksetzen(), Figur zum Fundort setzen -> Toast).
3. Grappler-Klauen öffnen (Bone-Rotation fehlt, Klauen sind starr am forearm.R), Düsenglut bei Zündung prüfen.
4. Andis: Schultergurt ragt über der Kapuze hoch; Gurte liegen teils 0 mm auf der Haut (z-Fighting möglich).
