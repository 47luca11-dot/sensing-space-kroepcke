#!/bin/bash
# alle 4 min pruefen, bis kein fremdes Lock/Editor laeuft und >= 25 GB Commit frei
D="$(cd "$(dirname "$0")" && pwd -W)"
for i in $(seq 1 90); do
  o=$(powershell -NoProfile -ExecutionPolicy Bypass -File "$D/frei.ps1")
  echo "$(date +%H:%M) $o" | tr '\n' ' '; echo
  echo "$o" | grep -q FREI && { echo BEREIT; exit 0; }
  sleep 240
done
echo ZEITUEBERSCHREITUNG
