#!/bin/bash
# gs_ue.sh datei.py [versuche]: ue_warte_run mit Wiederholung, falls der Editor gerade von anderen Sitzungen belegt ist
# Kein Wiederholen bei timed out/ConnectionReset: der Befehl ist dann evtl. schon im Editor und würde doppelt laufen (02.12.: _gs_m.py zweimal gesendet).
cd "$(dirname "$0")"
for i in $(seq 1 ${2:-40}); do
  out=$(timeout 1800 uv run --no-project --python 3.11 python ue_warte_run.py "$1" 30 2>&1)
  if echo "$out" | grep -q -E "failed to attempt|kein Editor|ConnectionRefused"; then sleep 20; continue; fi
  echo "$out"; exit 0
done; echo "AUFGEGEBEN $1"
