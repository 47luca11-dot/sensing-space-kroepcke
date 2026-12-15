#!/bin/bash
# block_0740.sh: gemeinsamer Testblock (Sperre hat der Aufrufer). Start nur < 32 GB Editor und >= 20 GB Commit; Commit < 12 GB im Lauf -> PIE aus, Abbruch
cd "$(dirname "$0")"; C=./cmd.sh; F=../../Saved/_block_stop; rm -f $F
read e c < <(./werte.sh); echo "Editor $e GB, Commit frei $c GB"; { [ "$e" -lt 32 ] && [ "$c" -ge 20 ]; } || { echo "ZU VOLL, nichts gestartet"; exit 1; }
( while sleep 12; do read e c < <(./werte.sh); echo "$(date +%T) $e $c" >> ../../Saved/_block_speicher.txt; if [ "${c:-99}" -lt 12 ]; then echo "$e $c" > $F; $C '[{"pie":"aus"}]' 3 >/dev/null; fi; done ) & W=$!; trap "kill $W 2>/dev/null" EXIT
halt(){ [ -e $F ] && { echo "ABBRUCH Commit $(cat $F)"; exit 2; }; echo "== $1 $(date +%T)"; }
halt regen; bash regen_spiel.sh
halt sound; bash sound_teil.sh
halt tauben; timeout 420 bash ../tauben/im_pie.sh 240 2>&1 | tail -6 | cut -c1-240
halt neustart; $C '[{"pie":"aus"}]' 8 | grep -o '"pie": [a-z]*'; timeout 60 bash run.sh play/ged_leeren.py 2 2>&1 | grep -i "geleert\|error"
halt gedaechtnis; $C '[{"pie":"an"}]' 25 | grep -o '"fps": [0-9.]*'; $C '[{"taste":"Enter"}]' 5 >/dev/null; $C '[{"taste":"Enter"}]' 15 | grep -o '"fps": [0-9.]*\|"phase": "[^"]*"\|"pos": [^]]*]'; ./bild.sh t_karte_neustart; $C '[{"pie":"aus"}]' 8 | grep -o '"pie": [a-z]*'
halt ende; read e c < <(./werte.sh); echo "Editor $e GB, Commit frei $c GB"; tail -5 ../../Saved/spiel_fehler.txt | cut -c1-300
