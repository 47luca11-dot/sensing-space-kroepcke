#!/bin/bash
# alle Ringkarten: sichern, vorwaermen, Fuellboden tiefer (Editor offen mit kleiner Karte, Sperre vorher nehmen)
cd "$(dirname "$0")"; D=../Saved/Karten_Backup/Ring_$(date +%H%M); mkdir -p $D; cp ../Content/Maps/Ring/*.umap $D/
for f in ../Content/Maps/Ring/R_*.umap; do n=$(basename $f .umap); { echo "VWK='/Game/Maps/Ring/$n'"; cat vorwaermen.py; } > _vw_lauf.py
  echo "$(date +%T) $(timeout 900 uv run --no-project --python 3.11 python ue_run.py _vw_lauf.py 2>&1 | grep -a 'VORW\|rror' | tail -2 | cut -c1-330)"; done
