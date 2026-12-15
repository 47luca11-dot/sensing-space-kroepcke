#!/bin/bash
# Stimmen-Import, sobald Unreal frei ist (14.12.2026): wartet, bis kein UnrealEditor(-Cmd) läuft, kein Saved/_locks/*.lock
# liegt und >= 12 GB Commit frei sind; dann Saved/_locks/stimmen.lock schreiben, ue_stimmen_import.py als Commandlet,
# Lock wieder weg. Aufruf (Git Bash): bash stimmen_import_warten.sh [max_minuten=600]   Log: Saved/stimmen_import.log
PROJ="C:/Users/luca/Documents/Sensing Space/Claude Code/output/hannover/unreal/KroepckeUE"
UE="C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor-Cmd.exe"
LOG="$PROJ/Saved/stimmen_import.log"; LOCK="$PROJ/Saved/_locks/stimmen.lock"
MAX=${1:-600}; t0=$(date +%s)
frei_gb() { powershell -NoProfile -Command "[math]::Floor((Get-CimInstance Win32_OperatingSystem).FreeVirtualMemory/1MB)" | tr -d '\r'; }
echo "$(date '+%F %T') warte auf freies Unreal (max $MAX min)" >> "$LOG"
while true; do
  if ! tasklist | grep -qi "UnrealEditor"; then
    if ! ls "$PROJ/Saved/_locks/"*.lock >/dev/null 2>&1; then
      g=$(frei_gb); if [ "${g:-0}" -ge 12 ]; then break; fi
    fi
  fi
  if [ $(( ($(date +%s) - t0) / 60 )) -ge "$MAX" ]; then echo "$(date '+%F %T') ABBRUCH: Unreal blieb belegt" >> "$LOG"; echo ABBRUCH; exit 2; fi
  sleep 60
done
echo "PID $$ stimmen-agent: Commandlet-Import /Game/Prolog/Stimmen (EN TV/KI-Klone) $(date '+%F %T')" > "$LOCK"
echo "$(date '+%F %T') Import startet" >> "$LOG"
"$UE" "$PROJ/KroepckeUE.uproject" -run=pythonscript -script="$PROJ/Scripts/prolog/ue_stimmen_import.py" -unattended -nullrhi -nosplash -nop4 \
  2>&1 | grep -a -i "Stimmen importiert\|FEHLT\|NICHT IMPORTIERT\|PIE laeuft\|Error:" >> "$LOG"
rc=${PIPESTATUS[0]}
rm -f "$LOCK"
echo "$(date '+%F %T') Import fertig, rc=$rc" >> "$LOG"; echo "FERTIG rc=$rc"
