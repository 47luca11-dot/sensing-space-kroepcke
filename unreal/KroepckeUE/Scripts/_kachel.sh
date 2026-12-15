#!/bin/bash
# Ringkacheln als eigene Karten bauen: ./_kachel.sh k_0_344 k_344_0 ...   (Sperre "editor" muss gehalten werden; wird je Kachel verlaengert)
cd "$(dirname "$0")"
. ./_kachel_fkt.sh
schlank() { local g; g=$(./_gb.sh zahl); [ "${g:-0}" -gt "$1" ] && ./_neustart.sh "$2" 2>&1 | tail -1; }     # Editor haelt alles Geladene: nur Neustart macht frei
for k in "$@"; do
  M=/Game/Maps/Ring/R_$(echo $k | tr - m)
  bash _lock.sh nimm editor kacheln 40 > /dev/null || { echo "Sperre nicht bekommen"; exit 1; }
  schlank 12 /Game/Maps/Ring/Fernstadt
  stufe $k karte; echo "$R" | grep -q KARTE || exit 1
  for i in $(seq 1 20); do stufe $k import; echo "$R" | grep -q "ALLE" && break; echo "$R" | grep -q -E "kein Editor|FALSCHE" && exit 1; schlank 14 $M; done
  schlank 14 $M
  stufe $k material 20; stufe $k ausstatten; heil 4
  if echo "$R" | grep -q "eingelesen \['"; then stufe $k import; stufe $k material 3; heil 4; fi
  ./_gb.sh
done
echo "KACHELN FERTIG $*"
