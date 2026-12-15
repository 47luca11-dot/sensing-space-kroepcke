#!/bin/bash
# mess.sh <name> "<cmd;cmd>" [bilder]: Werte im eigenen -game setzen, messen, CSV auswerten
cd "/c/Users/luca/Documents/Sensing Space/Claude Code/output/hannover/unreal/KroepckeUE/Scripts/leistung"
export PYTHONIOENCODING=utf-8
ST="../../Saved/_lst_status.txt"; rm -f "$ST"
python - "$1" "$2" "${3:-300}" <<'P'
import sys
c = [x.strip() for x in sys.argv[2].split(";") if x.strip()]
open("_m_tmp.txt", "w", encoding="utf-8").write(open("mess_spiel.txt", encoding="utf-8").read() + "\nlos(%r, %r, n=%d)\n" % (sys.argv[1], c, int(sys.argv[3])))
P
python ue.py _m_tmp.txt | grep -a "MESS\|rror\|FEHLER" | cut -c1-300
for i in $(seq 1 60); do [ -f "$ST" ] && break; sleep 2; done
cat "$ST" 2>/dev/null || echo "Status fehlt (Spiel haengt?)"
sleep 4; python lies.py "$1" 14
