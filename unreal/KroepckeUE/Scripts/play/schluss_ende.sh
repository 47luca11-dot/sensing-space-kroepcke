#!/bin/bash
# schluss_ende.sh: Play aus, Kartengedächtnis der Testnacht umbenennen (nicht löschen), Textur leeren, Steuerung entfernen. Sperre gibt der Aufrufer frei.
cd "$(dirname "$0")"; C=./cmd.sh; G=../../Saved/karte_gedaechtnis.json
$C '[{"pie":"aus"}]' 9 | grep -o '"pie": [a-z]*'
timeout 60 bash run.sh play/ged_leeren.py 2 2>&1 | grep -i "geleert\|error"
[ -e $G ] && mv $G ${G%.json}_testnacht_0312_$(date +%H%M).json; ls ../../Saved/karte_gedaechtnis* 
$C '[{"ende":1}]' 2 >/dev/null; ls ../../Saved/spiel_fehler.txt 2>/dev/null || echo "keine Fehlerdatei"
