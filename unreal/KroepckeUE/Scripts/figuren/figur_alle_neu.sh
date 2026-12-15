#!/bin/bash
# Ganze Kette für eine Figur: A (Vorbereiten) B (Hülle) C (UV/Backen) D (Textur) E (FBX) + Prüfbild
ID=$1; NAME=$2; AB=${3:-A}
S="/c/Users/luca/Documents/Sensing Space/Claude Code/output/hannover/unreal/KroepckeUE/Scripts/figuren"
O="/c/Users/luca/Documents/Sensing Space/Claude Code/output/hannover/unreal/KroepckeUE/Import/Figuren/$ID"
A="/c/Users/luca/Documents/Sensing Space/Claude Code/output/hannover/web/assets/$ID"
B="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"
PY="uv run --no-project --python 3.11 --with numpy --with scipy --with pillow --with scikit-image python"
mkdir -p "$O"; cd "$S"
f() { grep -E "^(fremde|offene|Ecken|FERTIG|H�lle|rumpf|arm|bein|Hand|Splats|Deckung|Versatz|Texel|zusammen|2\. Durch|UV|Traceback|  File|[A-Za-z]*Error)"; }
if [ "$AB" = "A" ]; then "$B" -b --factory-startup --python bl_a_vorbereiten.py -- "$A/$ID.glb" "$O" "$ID" 2>&1 | f; fi
$PY b2_volumen.py "$O" "$A/${ID}_splats.ply" "$A/${ID}_skin.bin" "$A/${ID}_skin.json" 3 18 ${RUMPF_GROSS:-0} ${RUMPF_RADIAL:-0} ${HAENDE_ALT:-1} "${FREMDE_HAENDE:-0}" 2>&1 | f
"$B" -b "$O/${ID}_a.blend" --python bl_c_uv_backen.py -- "$O" "$ID" 2048 2>&1 | f
$PY d_textur.py "$O" "$ID" "$A/${ID}_splats.ply" "$A/${ID}_skin.bin" "$A/${ID}_skin.json" 2>&1 | f
"$B" -b "$O/${ID}_c.blend" --python bl_e_fbx.py -- "$O" "$ID" "$NAME" 2>&1 | f
"$B" -b "$O/${ID}_e.blend" --python bl_pruefbild.py -- "$O/pruef_${ID}.png" "$ID" 420 Idle_Breathing,Walk,Run vorn,hinten,links 2>&1 | f
"$B" -b "$O/${ID}_a.blend" --python bl_tempo.py -- "$O" "$ID" 2>&1 | grep -E "Tempo"
echo "KETTE FERTIG $ID"
