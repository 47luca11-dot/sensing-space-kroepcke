# Sprungdüsen – Stand 09.12.2026: fertig

- `bau_duesen.py` (Aufruf laut BRIEF.md, Optionen `vorschau`, `schnell`) → `duesen.blend` (Collection AUS_Duesen,
  9 Objekte), `pruefung_duesen.json` (Dreiecke, kleinster Hautabstand, Schnitte mit der Haut, Rückentiefe),
  `vorschau_vorn / seitlich / hinten_34 / nah_ruecken / nah_wade.png`.
- Prüfung: 44 260 Dreiecke, 0 Schnitte mit der Haut, kleinster Abstand 3,0–6,6 mm, Gestell 10,3 cm hinter dem
  hintersten Rückenpunkt (gesamt 10,9 cm an den Düsenanschlüssen).
- Gurte: Shrinkwrap auf die Haut → auf die äußerste Scan-Schicht gelegt (offene Jacke, Kragen, Kapuze) → Mindestabstand
  und Schnittfreiheit iterativ (beide Viereck-Diagonalen geprüft) → Solidify 3 mm.

## Offen
- Schultergurt läuft über die eingescannte Kapuze: oben eine kleine Kante, bei Figuren ohne Kapuze ggf. flacher.
- Die Platte steht wegen der Scan-Buckel ca. 19 mm vom Rücken ab; die Rückenpolster füllen den Spalt.
- In Unreal: Aus_Duesenglut für die Zündung animieren (in der Rückeneinheit und in den Wadenboostern).
