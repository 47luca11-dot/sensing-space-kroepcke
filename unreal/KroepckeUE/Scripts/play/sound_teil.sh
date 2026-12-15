#!/bin/bash
# sound_teil.sh: Klangtest der Sound-Sitzung im laufenden PIE (Phase "spiel", zu Fuß), danach Kurzfassung des Logs
cd "$(dirname "$0")/.."; rm -f ../Saved/Sound/pie_log.json
timeout 60 python sound/lauf.py sound/pie_test.py "import builtins; builtins._pt=dict(laeuft=True)" 2>&1 | tail -3 | cut -c1-200
for i in $(seq 30); do [ -s ../Saved/Sound/pie_log.json ] && break; sleep 5; done
python - <<'P'
import json
d=json.load(open("../Saved/Sound/pie_log.json",encoding="utf-8"))
for k in ("geladen","fehlt","fehler","ausnahme","knochen","rueckfall","ms"): print(k, str(d.get(k,"-"))[:300])
z=d.get("zahl",{}); print("zahl", len(z), {k:v for k,v in z.items() if k.startswith(("LOOP","HALL","schritt"))} if isinstance(z,dict) else z)
P
