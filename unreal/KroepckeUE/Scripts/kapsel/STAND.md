# Wohnkapsel-Prolog: Stand 10.12.2026

## 14.12.: Neuimport, Toilette überall, geschlossene Luken, Steg 1,8 m
- FBX jetzt global_scale 1.0 (vorher 100 -> 100-fach in UE). Import mit KAPSEL_SKALA 1.0, `masstab()` erkennt das selbst.
- SM_Kapsel_Innen (Rückfall) hat jetzt eine vereinfachte Kassettentoilette + Eckbecken (`toilette_einfach`).
- Neu: SM_Kapsel_AussenZu_A/B/C (Schale + geschlossene Luke vereint), SM_Kapsel_StegTor (Geländerlücke 0,62 m für die Leiter).
  Steg jetzt 1,8 m lang (Feldbreite).
- Kapsel 2 in UE: das Glas-Material ist durchscheinend, darum zeichnet UE die ganze Schale mit dem Nanite-Fallback. Der war auf 2822
  von 88k Dreiecken reduziert -> Schlauch/Kabel „zerknittert“. ue_prolog_assets.py setzt jetzt Fallback 100 % (neu gebaut und kopiert
  07:25, im Spiel noch NICHT angesehen).

## 10.12.: Kapsel größer (Toilette), Kabel aus der Wand, Schlauch-Fix
- Innenraum jetzt 3,00 x 1,50 x 1,45 m (vorher 2,20 x 1,30 x 1,25). Bett/Matratze am Kopfende (-X) unverändert, am Fußende (+X)
  Nasszone an der -Y-Wand: Kassettentoilette (Sitzhöhe 0,42, Deckel offen an der Wand), Klopapierhalter + Rolle, Klobürste,
  Eck-Waschbecken (Edelstahl, Pumphahn aus der Fußwand), 10-l-Kanister darunter, Kalk/Urinstein. Durchgang Bett -> Luke an der
  +Y-Seite ca. 1 m. Auge, Matratze und Bildschirm bleiben relativ zum Kopfende gleich.
- Gebaut wird im „Bau-Rahmen“ (Kopfwand x -1.10 und -Y-Wand y -0.65 wie früher); erst beim Export wird um OFF = (0.40, 0.10, 0)
  verschoben, damit der Pivot wieder Mitte unten des Innenraums ist. JSON-Punkte ebenso (`punkte.toilette`, `waschbecken`,
  `wasserkanister`, `kabelstellen` neu).
- Kabel aus der Wand: 5 Stellen (`KABELSTELLEN` in bau_kapsel_innen2.py): 3 aufgerissene Verkleidungen mit Lappen, 2 offene
  Dosen ohne Deckel (Deckel liegt am Boden bzw. hängt von der Decke). Bunte Adern verschiedener Dicke, abisolierte Kupferenden,
  Isolierband, Kabelbinder; Hohlraum mit Dämmwolle (Q_Loch). Neue Slots K2_Kabel und K2_Sanitaer.
- Nährschlauch-Texturfehler: Smart-UV hatte den fein gerippten Schlauch in über 120 Mini-Inseln zerlegt (Median 33 px im
  2048er Atlas) -> Nähte in Normal/Tangente und schwarzer Atlas-Hintergrund in den Mips = „zerknittertes Papier“ in UE.
  Jetzt: sweep-UV in Metern, Schlauch und alle Kabel/Drähte mit `atlas="quelle"` (ein durchgehender Streifen je Sweep), Ringe alle 2 mm.
- Außen (bau_kapsel.py): Schalen A/B/C werden in den alten Maßen gebaut und mit `streck_aussen` gestreckt (x ±0.40, y ±0.10,
  Dach +0.20; Bullauge/Luke/LED-Bereich nicht verzerrt, Kleinteile starr). Schale 3.20 x 1.64 x 1.60, mit Anbauten bis
  3.36 x 1.70 x 1.72. Regalfeld 3.4 x 1.8 x 1.8, Steg 3.4 lang, Leiter 1.8 hoch mit 6 Sprossen (0.15 + 0.30·k), Holmabstand 0.45.
  `kapsel.json` hat neu `kolonie` und `leiter`. Luke-Mesh unverändert, Scharnier jetzt (1.622, 0, 1.07). SM_Kapsel_Innen (Rückfall)
  ist mit vergrößert, hat aber keine Toilette.

Blender-Modelle für den Prolog (gestapelte Wohnkapseln auf Dächern, verbraucht und improvisiert). Unreal wurde nicht angefasst.

## Neu bauen
```
"C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b --factory-startup -P Scripts/kapsel/bau_kapsel.py
```
(aus dem Projektordner KroepckeUE; mit `-- --ohne-render` ohne Vorschauen, dauert dann etwa 10 s, sonst etwa 30 s bis 3 min)
Das Skript baut alles neu, exportiert die FBX (Einstellungen wie `ausruestung/fund.py`: global_scale 100, -Y vorwärts, Z oben,
bake_space_transform, FACE-Glättung, Tangenten) und speichert `Import/kapsel/kapsel.blend`. Danach rendert es die Vorschauen,
liest jede FBX zurück (BBox und Slotnamen) und schreibt `Import/kapsel/kapsel.json`. Am Ende steht `KAPSEL ALLES_OK True` im Log.

## Gebaut (Import/kapsel/)
| Mesh | BBox (m) | Tris | Pivot |
|---|---|---|---|
| SM_Kapsel_Innen | 3.05 x 1.55 x 1.50 (innen 3.0 x 1.5 x 1.45, Wand 2.5 cm) | 32k | Mitte unten |
| SM_Kapsel_Luke | 0.20 x 0.78 x 0.80 | 0.6k | Scharnier (Achse 0,-1,0) |
| SM_Kapsel_StatusLED | 0.02 x 0.06 x 0.06 | 0.2k | Mitte |
| SM_Kapsel_Aussen_A/B/C | Schale 3.20 x 1.64 x 1.60; mit Anbauten bis 3.36 x 1.70 x 1.72 | 12k/21k/13k | Mitte unten der Schale |
| SM_Kapsel_Regal | 3.4 x 1.8 x 1.8 (Rost-Oberkante 0.08) | 2.5k | Mitte unten |
| SM_Kapsel_Steg | 3.4 x 0.8 x 1.10 (Lauffläche 0.10) | 1.6k | Mitte unten |
| SM_Kapsel_Leiter | 0.20 x 0.55 x 1.8 (Sprossen alle 0.30) | 0.9k | Mitte unten |
| SM_Geraet | 0.18 x 0.17 x 0.06 (Ring außen 0.166) | 4.9k | Mitte |
| SM_Geraet_Kiste | 0.32 x 0.24 x 0.12 (Klappen hängen außen) | 1.9k | Mitte unten |

- Alle Meshes sind geschlossen (0 offene Kanten), haben Würfel-UVs mit 1 UV-Einheit pro m (Schläuche, Kabel und Ringe zylindrisch
  abgewickelt, ebenfalls in m), Fasen an den Kanten und Kanten über 40° hart. Der TV-Bildschirm (Kapsel_TV) hat UV 0..1,
  U nach rechts und V nach oben (geprüft).
- Anbauten: A = Klimagerät, Rohrstücke, Wäscheleine. B = Plane mit Gurten, Antenne, Haken, Lüftungsstummel.
  C = Satellitenschüssel, Antenne, Rohre, Haken, Planenflicken. Rost, Laufspuren und Aufkleber werden je Variante mit festem Seed verteilt.
- Alle Anbauten passen ins Regalfeld (auf dem Rost bis z 1.8, x ±1.7). Innen passt in den Hohlraum der Außenschale
  (Innen-Pivot = Außen-Pivot + (0, 0, 0.065)). Bullauge und Luke liegen innen und außen an derselben Stelle.
- Alle Punkte (Augenpunkt, Bildschirm, Bullauge, Luke, Andockbuchse, StatusLED, Gerätebuchse) stehen in `kapsel.json`.

## Vorschauen (Import/kapsel/vorschau/)
Je Mesh ein PNG; Außenkapseln zusätzlich `_hinten`; `SM_Kapsel_Innen_Schnitt` (Längsschnitt); `Augenpunkt_vorn` und `Augenpunkt_bullauge`
(90° FOV); `Uebersicht_Regal_3x2x3` und `Uebersicht_Detail` (ein Feld leer, eine Luke offen).

## Bekannte Punkte / offen
- Bullauge (Kopfende) und Luke (Fußende) liegen sich gegenüber. Darum braucht der Sichtcheck zwei Blickrichtungen:
  „vorn“ (Bildschirm und Luke) und „bullauge“ (Kopf zurückgelehnt).
- Die Luke am Fußende (+X) zeigt in einer Regalreihe entlang X auf das Bullauge des Nachbarn (0.2 m Abstand). Dort kann sie nicht
  aufgehen, und der Steg läuft an der Längsseite. Damit Luken begehbar sind, braucht es eine Regalreihe quer zum Steg
  (Kapseln nebeneinander in Y, Steg an den +X-Enden). Dafür fehlt ein Steg mit 1.6 m Länge.
- UE-Achsen: erwartet ist (x, -y, z) · 100. Das ist am ersten Import zu prüfen, ebenso die Drehrichtung der Luke in UE.
- Die Materialien sind nur Farben (Glas mit Alpha, TV, LED und Leucht mit Emission für die Vorschau). Gescannte Texturen fehlen noch.
- Kontaktplatten-Punkte am Gerät sind nur ungefähr (±5 mm).
