#!/bin/bash
# Bildpruefung: ./_pruef.sh k_0_344 k_344_0 ... -> Saved/Kroepcke_Shots/kachel_blatt.png (je Kachel schraeg + Augenhoehe). Sperre vorher halten, kleiner Editor.
cd "$(dirname "$0")"; . ./_kachel_fkt.sh
Z="'Fernstadt'"; C=""; for k in "$@"; do Z="$Z, '$k'"; C="$C P_${k}_s P_${k}_a"; done
{ echo "ZEIGEN = [$Z]"; echo "KAMS = {}"; cat pruefkarte.py; } > _pk.py; ue _pk.py 4; sleep 25
for c in $C; do VFOV=70 ./capture_fass.sh kachel $c | grep -v -E "gesp|ok "; done
uv run --no-project --python 3.11 --with pillow python _blatt.py kachel $C; ./_gb.sh
