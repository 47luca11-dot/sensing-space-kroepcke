#!/bin/bash
# schluss.sh: kurzer Schlusstest in EINEM Play-Start (Sperre hat der Aufrufer), danach Testspuren weg: Kartengedächtnis der Nacht, Steuerung
cd "$(dirname "$0")"; C=./cmd.sh; B=./bild.sh; V='"fps": [0-9.]*'
read e c < <(./werte.sh); echo "Editor $e GB, Commit frei $c GB"; { [ "$e" -lt 32 ] && [ "$c" -ge 20 ]; } || { echo "ZU VOLL"; exit 1; }
timeout 200 bash run.sh play/lauf11_regen.py 2 2>&1 | grep "Teile\|PIE\|FEHLER\|rror\|aktiv\|Module" | cut -c1-260
$C '[{"pie":"an"}]' 30 | grep -o "$V"; $B s_start; echo "Menü $($C '[]' 4 | grep -o "$V")"
$C '[{"taste":"Enter"}]' 5 >/dev/null; $B s_hannover; $C '[{"taste":"Enter"}]' 20 | grep -o '"phase": "[^"]*"\|"figur": "[^"]*"'
for i in 1 2 3; do echo "LUCA 1 Splat $($C '[]' 4 | grep -o "$V")"; done; $B s_spiel
$C '[{"taste":"V"}]' 8 >/dev/null; for i in 1 2 3; do echo "LUCA 1 Mesh $($C '[]' 4 | grep -o "$V")"; done; $C '[{"taste":"V"}]' 3 >/dev/null
for k in One Three Four Five Two; do echo "$k $($C "[{\"taste\":\"$k\"}]" 4 | grep -o "\"figur\": \"[^\"]*\"\|$V\|\"fehler\": [0-9]*" | tr '\n' ' ')"; done
$C '[{"halten":["W"],"s":3}]' 2 | grep -o '"pos": [^]]*\]\|"v": [0-9]*'
I='"wl_info": [^]]*]'
w() { $C "[{\"opt\":{\"atmo-weather\":$1}}]" 7 | grep -o "$I"; $B s_$2; }
$C '[{"maus":[60,0],"s":1.0}]' 2 >/dev/null; w 0 klar; w 3 bedeckt; w 4 regen; w 2 nebel
$C '[{"wl":{"Bedeckt":[0.02,1.0,4.0,20],"Regen":[0.015,0.7,3.2,20],"Nebel":[0.03,1.0,3.5,20]}}]' 1 >/dev/null; w 3 bedeckt_h; w 4 regen_h; w 2 nebel_h
w 0 klar2; echo "PIE läuft noch: Bilder ansehen, dann play/schluss_ende.sh"
