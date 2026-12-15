#!/bin/bash
# play/run.sh <skript.py> [versuche]: im laufenden Editor ausführen; wiederholt bei "kein Editor"/Verbindungsabbruch
cd "$(dirname "$0")/.."
n=${2:-30}
for i in $(seq 1 $n); do
  out=$(python figuren/ue_warte_run.py "$1" 20 2>&1)
  if echo "$out" | grep -q "kein Editor gefunden\|ConnectionResetError\|ConnectionAbortedError\|ConnectionRefused\|timed out"; then sleep 20; continue; fi
  echo "$out"; exit 0
done
echo "$out"; exit 1
