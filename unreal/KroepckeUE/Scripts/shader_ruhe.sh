#!/bin/bash
# shader_ruhe.sh [RUHE_S=40] [MAX_S=1800]: wartet, bis die ShaderCompileWorker RUHE_S Sekunden lang keine CPU-Zeit mehr verbrauchen.
# Vor Aufnahmen nach Material-Änderungen: sonst rendert Unreal noch das graue Ersatzmaterial (Fehlbild 02.12.: graue Punkte statt Splats).
RUHE=${1:-40}; MAX=${2:-1800}; t0=$(date +%s); still=0; alt=""
while :; do
  cpu=$(powershell -NoProfile -Command "(Get-Process ShaderCompileWorker -ErrorAction SilentlyContinue | Measure-Object CPU -Sum).Sum" | tr -d '\r ,')
  [ "$cpu" = "$alt" ] && still=$((still+5)) || still=0; alt=$cpu
  [ $still -ge $RUHE ] && { echo "Shader ruhig (CPU $cpu s) nach $(( $(date +%s)-t0 )) s"; exit 0; }
  [ $(( $(date +%s)-t0 )) -ge $MAX ] && { echo "Shader nach $MAX s noch aktiv (CPU $cpu)"; exit 1; }
  sleep 5
done
