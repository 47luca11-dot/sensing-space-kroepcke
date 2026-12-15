#!/bin/bash
# k8_nach.sh <id>: Retuschen mit Kopfschutz neu (aus _vor3), Höhe sigma 9, Normal-Map Stärke 0.6
ID=$1; cd "$(dirname "$0")"; I="$(cd ../../Import/Figuren && pwd -W)"; K="$I/$ID/k8"
B="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"
PY="uv run --no-project --python 3.11 --with numpy --with scipy --with pillow python"
export KOPF_SCHUTZ=0.83
rm -f "$K/${ID}_albedo_vor4.png"
$PY e_retusche3.py "$K" "$ID" 2>&1 | grep ersetzt
$PY e_retusche4.py "$K" "$ID" 2>&1 | grep ersetzt
$PY h_glatt.py "$K" "$ID" 9
"$B" -b "$I/$ID/${ID}_c.blend" --python bl_n8_normal.py -- "$K" "$ID" 8192 0.6 2>&1 | grep -E "FERTIG|rror"
echo "NACH FERTIG $ID"
