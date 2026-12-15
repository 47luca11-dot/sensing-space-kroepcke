#!/bin/bash
# ab 04:21: leichte Fassung, wenn Zellen da sind (fern.json = Gebaeude fertig), sonst die zwei offenen Diagonalkacheln
cd "$(dirname "$0")"
while [ "$(date +%H%M)" -lt 0421 ]; do sleep 10; done
for i in 1 2 3 4; do bash _lock.sh nimm editor kacheln 45 20 && break; [ $i = 4 ] && exit 1; done
if [ -f ../Import/fern/fern.json ]; then ./_fern.sh probe; else ./_kachel.sh k_172_-172 k_-172_-172; fi
echo "DRAN3 FERTIG"
