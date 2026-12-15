#!/bin/bash
# gs_m_erst.sh: M_GS direkt nach einem frischen Editor-Neustart kompilieren + speichern (Absprache 02.12.: als Erstes, max. 5 min, kein PIE, keine Aufnahmen).
# Sendet _gs_mat.py genau EINMAL (kein Wiederholen nach dem Senden) und beobachtet das Editor-Log auf "Material fertig".
cd "$(dirname "$0")"; MAX=${1:-300}; LOGF=../Saved/Logs/KroepckeUE.log
{ echo "MAT='/Game/Figuren/_Splat/GS/M_GS'; LIT=True; DBGZ=0.0; DBGF=0.0"; cat _gs_mat.py; } > _gs_m.py
n0=$(grep -c "" $LOGF); t0=$(date +%s)
( timeout $MAX uv run --no-project --python 3.11 python ue_warte_run.py _gs_m.py 30 > ../Saved/gs_m_erst_client.txt 2>&1 & )
while :; do
  if tail -n +$n0 $LOGF | grep -q "Material fertig /Game/Figuren/_Splat/GS/M_GS"; then echo "OK: M_GS fertig + gespeichert nach $(( $(date +%s)-t0 )) s"; exit 0; fi
  if tail -n +$n0 $LOGF | grep -q -E "Error: .*_gs_m|Traceback"; then echo "FEHLER im Skript:"; tail -n +$n0 $LOGF | grep -A5 -E "Error|Traceback" | head -20; exit 2; fi
  [ $(( $(date +%s)-t0 )) -ge $MAX ] && { echo "ABBRUCH: nach $MAX s nicht fertig. Letzte Logzeilen:"; tail -4 $LOGF | cut -c1-200; exit 1; }
  sleep 5
done
