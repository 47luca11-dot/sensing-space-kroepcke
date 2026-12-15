#!/bin/bash
# ab 07:50 (Testblock Play/UI) bis 08:08: sobald die Editor-Sperre frei ist, für „figuren“ nehmen. Beendet nichts, startet nichts.
cd "$(dirname "$0")"
while [ "$(date +%H%M)" -lt 0808 ]; do
  if [ "$(date +%H%M)" -ge 0750 ] && [ "$(bash _lock.sh wer editor)" = "frei" ]; then bash _lock.sh nimm editor figuren 28 1 && { echo "Sperre genommen $(date +%H:%M:%S)"; exit 0; }; fi
  sleep 12
done; echo "08:08: Sperre nicht bekommen: $(bash _lock.sh wer editor)"; exit 1
