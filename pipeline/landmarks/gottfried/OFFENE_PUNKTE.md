# Gottfried's Feinkiosk im Leibnizhaus (Holzmarkt 6) – offene Punkte für Fotos / Maße

Stand 18.11.2026. Modell: `build_gottfried.py` (läuft im Blender über das MCP), Ergebnis `web/assets/city/landmarks/gottfried_holzmarkt6.glb`.
Grundlage bisher: LoD2-Grundriss (ID_8399e9b2, 20,7 m, 6 Geschosse), Google Street View und Maps-Nutzerfotos (2025), nur angesehen.
Alle Maße unten sind **aus Proportionen geschätzt** – bitte vor Ort messen (Laser/Zollstock) und frontal fotografieren.
Spiel-Koordinaten: Südostecke x = −432,4, z = 353,5; Kiosk-Nische ca. x = −434, z = 351 (Ostseite, Holzmarkt).

## Priorität 1 – bestimmt die Form

1. **Kiosk-Nische (Ostseite, rechts neben dem Eckpfeiler)** – modelliert: 3,1 m breit, 2,2 m tief (ab Vorderkante Eckblock 2,55 m), lichte Höhe 2,95 m.
   Messen: Breite, Tiefe, Höhe; ist die Nische nur zum Holzmarkt offen oder auch um die Ecke zur Schloßstraße (Arkade)?
   Fotos: Nische frontal aus 5 m, beide Seitenwände, Decke (Material, Leuchten – modelliert 3 Downlights), Boden.
2. **Eckpfeiler** – modelliert 1,25 m breit. Maße beider Seiten, Sockel?
3. **Geschosshöhen** – modelliert EG 3,45 m, OG je 3,25 m, Attika 1,0 m. Brüstungs- und Sturzhöhen der OG-Fenster (modelliert 0,85 / 2,35 m über Fußboden).
4. **Bronze-Erker Ostseite** – modelliert: A 2,2 m breit mit 3-teiligem Fenster, B 2,65 m mit 4-teiligem Fenster, Vorsprung 0,12 m, Pilaster dazwischen 0,8 / 0,7 m breit, 0,5 m vorspringend.
   Messen: Breiten, Vorsprünge, Fensterteilung je Geschoss (gleich in allen OG?), Abstand der Stehfalze (modelliert ~0,42 m).
5. **Balkonachse am Leibnizhaus** – modelliert 1,1 m zurückgesetzt, französische Fenster, Stabgitter (Stäbe alle 12 cm, Handlauf 1,0 m).
   Fotos: Gitter nah, Tiefe des Rücksprungs, Deckenstirnen.
6. **Südfassade (Schloßstraße)** – modelliert: Hauseingang 0,8 m (0,4 m Rücksprung), Pfeiler mit Satteldach-Rollschicht + Bank, Bronze-Erker (3,6 m breit, 0,45 m Vorsprung), dahinter 4 Fensterachsen.
   Fotos: ganze Südfassade frontal + 45°, EG-Abschnitt am Eingang, Pfeilerabdeckung nah; Fensterachsen zählen.

## Priorität 2 – Material und Farbe (mit Farbkarte, bewölkt)

7. **Klinker** – modelliert sandgelber Klinker NF (24 × 7,1 cm, Läuferverband, helle Fuge). Format, Verband, Fugenfarbe/-tiefe prüfen; 4–6 überlappende Materialfotos aus 1 m.
8. **Gesimsbänder** – modelliert als vortretende dunklere Bänder an jeder Geschossdecke und als Gesims über dem EG (mit Haken für die Lichterkette). Ausbildung (Rollschicht? Betonband? Blech?) und genaue Lage.
9. **Bronzeblech** – Farbe/Glanz (modelliert dunkle Bronze #64503b), Falzhöhe.
10. **Fensterrahmen** – Farbe/Profilbreite (modelliert 6 cm, bronzebraun).

## Priorität 3 – Kiosk-Front und Ausstattung

11. **Glastür + Seitenteil** in der Nischen-Rückwand – modelliert 1,6 m breit, 2,45 m hoch, dunkler Rahmen, Griffstange. Frontal fotografieren (ohne Spiegelung), Maße.
12. **Fenster mit Kreidetafel** links der Tür – Maße, wird die Tafel getauscht?
13. **Blechkasten über der Tür** (dunkelgrau, mit Downlights) – Maße, Tiefe, Farbe.
14. **Logo-Schild** „Gottfried's Fein Kiosk im Leibnizhaus" – modelliert 1,85 × 0,75 m, Unterkante 2,2 m, dunkelblau mit weißer Schrift.
    Messen: Größe, Höhe, Bauart (Leuchtkasten? Einzelbuchstaben?); frontales Foto für eine Textur.
15. **Schaufenster unter Erker B** (4 Felder + Oberlicht) – gehört es zum Kiosk oder zu einem anderen Mieter? Auslage/Innenansicht.
16. **Bronzefigur auf Konsole** am Anschluss Leibnizhaus – Motiv (Leibniz?), Größe, Höhe der Konsole; Fotos von 3 Seiten → später als Scan.
17. **Lichterkette** – Verlauf, Abstand der Haken, Birnenabstand.
18. **Möblierung** (wechselt): Bistrotisch, rote/blaue Stühle, Holzhocker, Kundenstopper, Stehlampe mit Stoffschirm, Getränkekiste – Anzahl und typische Aufstellung.
19. **Boden vor dem Kiosk** – Pflasterart (Granit-Kleinpflaster?), Entwässerungsrinne, Bordstein.

## Nicht modelliert (bewusst)

- Innenraum des Kiosks – folgt als echter Scan (Nischen-Rückwand hat dafür hinter dem Glas nur eine dunkle Fläche).
- Temporäres: „KIOSK"-Mast mit Luftballons, Fahrräder, Baustellengerüst.
- Rück-/Hofseiten (West, Nord) sind schlichter Klinker ohne Fenster.

## Stand 22.11.2026 – Innenraum eingebaut

- Innenraum-Scans (pipeline/scans/kiosk_innen, Bericht dort) sind begehbar: Erdgeschoss-Baukörper ist bis YF + 3,30 ausgehöhlt
  (`INNEN_A/INNEN_B/INNEN_H` in build_gottfried.py), Ladentür steht offen nach innen, Seitenteil verglast, keine dunkle Platzhalterfläche mehr.
- Lage: Rahmen K -> Spiel per `ergebnis/spiel_transformation.json` (0,85 m weiter nördlich als der erste Vorschlag, sonst ragte der
  Verkaufsraum durch die Südfassade). Kollision: `spiel_einbau_bl.py` -> `landmarks/gottfried_innen_kollision.glb` (Manifest-Art "collision").
  Punkte: `spiel_punkte.py` -> `data/pointcloud/stage/scan__gottfried_innen.npz` (leuchtend, gedämpft), dann run_headless.py.
- Annahmen, die Fotos/Scans klären müssten: welche Wand die Ladenfront ist, Maßstab der Splat-Räume (aus Getränkekisten),
  Türlagen Verkaufsraum–Lager–WC–Werkstatt (keine Verbindungsscans).

## Stand 23.11.2026 – Nische, Südfassade, Innenraum neu

- Street View (Panos an Schloßstraße/Holzmarkt): Nische schmal (u 1,25–3,2), tief bis n −2,2, Glastür hinten, gefaltetes
  Blechornament oben an der rechten Kante, Logo rechts daneben auf dem Eckblock. Südseite EG: Eckpfeiler, blinde Einbuchtung
  im Eckblock, zurückgesetzte Glastür „KIOSK", Pfeiler mit abgetrepptem Ziegelrelief + Satteldach, tiefe Einbuchtung mit
  Schaufenster + Bänken (`SUED_BUCHTEN`, auch aus dem Baukörper geschnitten).
- Innenraum: Nutzer hat die Scans in Blender relativ zueinander angeordnet (`kiosk_nutzer_platzierung.blend`); im Haus um 180°
  gedreht, damit der Splat-Verkaufsraum hinter der Ladentür liegt und Lager/WC dahinter (`puzzle/lage_im_haus.json`).
  Kette: `innen_wolke.py` (bereinigen, Doppelungen je 25-cm-Würfel weg, Splats -> feine Punkte) -> `innen_grundriss.py`
  (Grundriss, Kollision) -> build_gottfried.py (EG minus Grundriss, exakter Boolean) -> run_headless.py.
- Offen: echte Türlagen zwischen Laden, Lager, WC; ob die Südfenster in den Laden blicken.
