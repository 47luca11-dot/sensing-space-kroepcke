#!/bin/bash
# wartet bis 04:42, nimmt die Sperre, sichert fremde Aenderungen, baut die zwei offenen Diagonalkacheln, dann Kern
cd "$(dirname "$0")"; . ./_kachel_fkt.sh
while [ "$(date +%H%M)" -lt 0442 ]; do sleep 20; done
for i in 1 2 3 4 5 6; do bash _lock.sh nimm editor kacheln 45 25 && break; [ $i = 6 ] && exit 1; done
until timeout 60 uv run --no-project --python 3.11 python ue_run.py _pie_frei.py 2>&1 | grep -qE "PIE_FREI|PIE_HALT"; do sleep 20; done
ue _sichern.py; echo "$R" | grep -q "GESICHERT True.*offen danach 0" || { echo "NICHT GESICHERT - Abbruch"; exit 1; }
cp ../Content/Maps/Kroepcke.umap ../Saved/Karten_Backup/Kroepcke_$(date +%H%M).umap
./_neustart.sh /Game/Maps/Ring/R_k_172_172 || exit 1
./_kachel.sh k_172_-172 k_-172_-172
echo "DRAN1 FERTIG"
