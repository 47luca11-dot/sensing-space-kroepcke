#!/bin/bash
cd "$(dirname "$0")"; . ./_kachel_fkt.sh
for k in "$@"; do bash _lock.sh nimm editor kacheln 45 >/dev/null; ./_neustart.sh /Game/Maps/Ring/Fernstadt 2>&1 | tail -1; bash speicher_ok.sh 4 10 || exit 1; stufe $k material 1; echo "$R" | grep -q MATERIAL || exit 1; ./_gb.sh; done; echo "MAT FERTIG $(date +%H:%M)"
