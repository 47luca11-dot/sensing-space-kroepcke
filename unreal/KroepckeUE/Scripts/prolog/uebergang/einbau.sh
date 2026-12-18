#!/bin/bash
# sichert spiel/*.py nach Saved/sicherung/2026-12-17_vor_uebergang und setzt den Übergang ein; zurück: bash einbau.sh zurueck
cd "$(dirname "$0")/../../.." || exit 1; B=Saved/sicherung/2026-12-17_vor_uebergang
if [ "$1" = zurueck ]; then cp $B/prolog.py $B/passanten.py Scripts/spiel/ && rm -f Scripts/spiel/nachher.py && echo "Übergang zurückgenommen"; exit; fi
grep -q nachher Scripts/spiel/prolog.py && { echo "schon eingebaut"; exit 0; }
mkdir -p $B; cp Scripts/spiel/*.py $B/; python Scripts/prolog/uebergang/einbau.py Scripts/spiel
