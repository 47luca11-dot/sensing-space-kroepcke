#!/bin/bash
# Gemeinsame Sperre fuer Editor und Live-Blender (Nacht 3.12.)
#   bash Scripts/_lock.sh nimm  editor <sitzung> [max_min=15] [warte_min=8]
#   bash Scripts/_lock.sh frei  editor <sitzung>
#   bash Scripts/_lock.sh wer   editor
# nimm: Exit 0 = Sperre gehoert dir, 1 = nicht bekommen (spaeter erneut). Abgelaufene Sperren werden uebernommen.
D="$(cd "$(dirname "$0")/.." && pwd)/Saved/_locks"; mkdir -p "$D"
A="$1"; R="$2"; S="$3"; MAX="${4:-15}"; W="${5:-8}"; L="$D/$R"
jetzt(){ date +%s; }
case "$A" in
 wer) [ -d "$L" ] && { read -r o e < "$L/info"; echo "$o noch $(( (e-$(jetzt))/60 )) min"; } || echo frei;;
 frei) [ -d "$L" ] || { echo "war frei"; exit 0; }; read -r o e < "$L/info"; [ "$o" = "$S" ] || { echo "gehoert $o"; exit 1; }; rm -f "$L/info"; rmdir "$L"; echo frei;;
 nimm) ende=$(( $(jetzt)+W*60 ))
  while :; do
   if mkdir "$L" 2>/dev/null; then echo "$S $(( $(jetzt)+MAX*60 ))" > "$L/info"; echo "OK $S $MAX min"; exit 0; fi
   read -r o e < "$L/info" 2>/dev/null
   if [ "$o" = "$S" ]; then echo "$S $(( $(jetzt)+MAX*60 ))" > "$L/info"; echo "verlaengert"; exit 0; fi
   if [ -n "$e" ] && [ "$(jetzt)" -gt "$e" ]; then
     if mv "$L" "$L.alt.$$" 2>/dev/null; then rm -f "$L.alt.$$/info"; rmdir "$L.alt.$$"; echo "abgelaufen von $o"; fi; continue; fi
   [ "$(jetzt)" -ge "$ende" ] && { echo "belegt von $o"; exit 1; }; sleep 10
  done;;
 *) echo "nimm|frei|wer"; exit 2;;
esac
