# Grappler – Stand 09.12.2026: fertig

Neu bauen (aus `Scripts\ausruestung`):
`"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b ref\luca1_rest.blend --python grappler\bau_grappler.py -- grappler\grappler.blend`
Optionen: `--ohne-vorschau` lässt die Bilder weg, `--nur=nah` rendert nur eine Ansicht. Ein Lauf mit Bildern dauert etwa 3 Minuten.

- Erzeugt: `grappler.blend` (Collection `AUS_Grappler`, 20 Objekte), `vorschau_1..4.png`, `bericht_messung.txt`.
- Alle Objekte haben `knochen = forearm.R` und `passform = starr`.
- Haken: Ursprung an der Seilöse. Klauen: Ursprung am Drehpunkt, mit den Properties `drehachse_welt` und `klappwinkel_auf_grad` (115).
- Montage: Handrücken-/Außenseite, im Skript `THD = −25°` in der lokalen x-z-Ebene des Knochens. Der Scan-Arm ist supiniert.
- Werte: 43 848 Dreiecke. Kleinster Körperabstand 3,3 mm (Oberschale), Median der Schalen-Innenseite 5,9 mm.
  Überstand bis zur nächsten Haut 71,8 mm. Masse gerechnet etwa 1,4 kg.

## Offen
- Die Drehrichtung der Klauen (Vorzeichen des Klappwinkels) ist nicht getestet und muss in Unreal geprüft werden.
- Eine einzelne Scan-Zacke (Ärmelfalte, s = 170 mm, dorsal) ist gefiltert, hat aber trotzdem ≥ 3,3 mm Abstand.
  Im Bereich s = 150–170 mm hat der Scan-Ärmel einen Wulst. Der Sattel steigt deshalb zum Handgelenk hin leicht an,
  und die Mündung steht 79 mm über dem Handrücken an derselben Station, weil der Arm dort abfällt.
