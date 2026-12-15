#!/bin/bash
# ab 04:42: Sperre nehmen, Fremdes sichern, Editor sauber in kleine Karte, leichte Stadtfassung importieren
cd "$(dirname "$0")"; . ./_kachel_fkt.sh
for i in 1 2 3 4 5 6; do bash _lock.sh nimm editor kacheln 45 25 && break; [ $i = 6 ] && exit 1; done
until timeout 60 uv run --no-project --python 3.11 python ue_run.py _pie_frei.py 2>&1 | grep -qE "PIE_FREI|PIE_HALT"; do sleep 20; done
ue _sichern.py; echo "$R" | grep -q "GESICHERT True.*offen danach 0" || { echo "NICHT GESICHERT - Abbruch"; exit 1; }
cp ../Content/Maps/Kroepcke.umap ../Saved/Karten_Backup/Kroepcke_$(date +%H%M).umap
./_neustart.sh /Game/Maps/Ring/R_k_172_172 || exit 1
echo "EDITOR KLEIN BEREIT"
