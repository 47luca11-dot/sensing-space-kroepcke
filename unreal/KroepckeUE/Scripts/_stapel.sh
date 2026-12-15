#!/bin/bash
# alle uebergebenen Ringkacheln nacheinander, Neustart des kleinen Editors alle 3 Kacheln, dort Sperre kurz frei fuer andere
cd "$(dirname "$0")"; n=0
for k in "$@"; do
  bash _lock.sh nimm editor kacheln 40 30 > /dev/null || { echo "keine Sperre fuer $k"; exit 1; }
  if [ $((n % 3)) = 0 ]; then ./_neustart.sh /Game/Maps/Ring/Fernstadt 2>&1 | tail -1; fi
  echo "=== $k $(date +%H:%M:%S)"; ./_kachel.sh $k; n=$((n+1))
  if [ $((n % 3)) = 0 ]; then bash _lock.sh frei editor kacheln > /dev/null; sleep 20; fi
done
echo "STAPEL FERTIG $(date +%H:%M)"
