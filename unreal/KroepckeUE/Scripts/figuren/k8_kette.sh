#!/bin/bash
# k8_kette.sh <id> [nur_rest]  8K: Textur -> Retuschen -> Höhe glätten -> Normal-Map
ID=$1; cd "$(dirname "$0")"
I="../../Import/Figuren"; O="$I/$ID"; K="$O/k8"; A="/c/Users/luca/Documents/Sensing Space/Claude Code/output/hannover/web/assets/$ID"
B="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"
PY="uv run --no-project --python 3.11 --with numpy --with scipy --with pillow --with scikit-image python -u"
SPL="$A/${ID}_splats.ply"
[ "$2" = "nur_rest" ] || $PY d_textur8.py "$O" "$ID" "$SPL" "$A/${ID}_skin.bin" "$A/${ID}_skin.json" "$K" 2>&1 | grep -vE "Warn|^\s*$"
case $ID in
  bv10) $PY e_retusche2.py "$K" bv10 0.50 0.27 0.17 1 0.45 0.32 ;;
  bv12) $PY e_retusche2.py "$K" bv12 0.905 0.28 0.16 1 ;;
  andis) $PY e_retusche2.py "$K" andis 0.76 0.38 0.15 1 ;;
esac
$PY e_retusche3.py "$K" "$ID"
$PY h_glatt.py "$K" "$ID" 3
"$B" -b "$O/${ID}_c.blend" --python bl_n8_normal.py -- "$K" "$ID" 8192 ${NST:-1.0} 2>&1 | grep -E "Skal|FERTIG|rror"
echo "K8 FERTIG $ID"
