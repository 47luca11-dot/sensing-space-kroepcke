#!/bin/bash
# Editor sauber beenden (vorher gespeichert!) und neu starten; Haertefall nur von Hand. _neustart.sh [/Game/Maps/Ring/R_...]  (ohne Angabe: Kernkarte)
cd "$(dirname "$0")"; export MSYS_NO_PATHCONV=1
if [ "$(./_gb.sh zahl | tr -cd 0-9)" != "0" ]; then
  timeout 60 uv run --no-project --python 3.11 python ue_run.py _quit.py 2>&1 | grep quit
  for i in $(seq 1 40); do sleep 5; [ "$(./_gb.sh zahl | tr -cd 0-9)" = "0" ] && break; done
fi
[ "$(./_gb.sh zahl | tr -cd 0-9)" = "0" ] || { echo "Editor beendet sich nicht"; exit 1; }
P="$(cygpath -w "$PWD/../KroepckeUE.uproject")"; P="${P//\//}"
nohup "/c/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor.exe" "$P" $1 -nosplash > /dev/null 2>&1 &
T=$(date +%s)
for i in $(seq 1 120); do sleep 8; R=$(timeout 60 uv run --no-project --python 3.11 python ue_run.py _pie_frei.py 2>&1 | grep -E "PIE_" | tail -1); [ -n "$R" ] && break; done
timeout 100 uv run --no-project --python 3.11 python ue_run.py nothrottle.py 2>&1 | grep -v "^$" | tail -1
echo "BEREIT nach $(( $(date +%s)-T )) s $R"; ./_gb.sh
