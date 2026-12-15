#!/bin/bash
# pie_bild.sh TAG -> Saved/Kroepcke_Shots/TAG.png (aus der Spielerkamera in PIE)
cd "$(dirname "$0")"; TAG=$1; OUT="../Saved/Kroepcke_Shots"; rm -f "$OUT/$TAG.exr"
{ echo "import spiel.bild as B, importlib; importlib.reload(B); print(B.aufnahme('$TAG', ${FRAMES:-60}))"; } > _pb_tmp.py
timeout 60 uv run --no-project --python 3.11 python ue_run.py _pb_tmp.py 2>&1 | grep -iE "error|fehler" | tail -2
for i in $(seq 1 300); do [ -s "$OUT/$TAG.exr" ] && break; sleep 1; done; sleep 2
uv run --no-project --python 3.11 --with numpy,pillow,openexr python tonemap.py "$OUT/$TAG.exr" "$OUT/$TAG.png" ${EV:-0} 2>&1 | tail -1 && rm -f "$OUT/$TAG.exr"
