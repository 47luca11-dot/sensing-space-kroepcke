#!/bin/bash
# gs_test.sh: kleiner Splat-Test (Kopf LUCA 1, ~6400 Splats) mit Testmaterial M_GS_Test, bevor M_GS/alle Figuren angefasst werden.
# 1) M_GS_Test bauen (unlit, schlank)  2) SKG_Test (Skelett Luca1) importieren  3) Shader-Ruhe  4) Kopf-Aufnahme TAGX=t
cd "$(dirname "$0")"
M=/Game/Figuren/_Splat/GS/M_GS_Test
if [ -z "$NUR_SHOT" ]; then
  { echo "MAT='$M'; DBGZ=${DBGZ:-0.0}; DBGF=${DBGF:-0.0}; LIT=${LIT:-True}"; cat _gs_mat.py; } > _gs_m.py; ./gs_ue.sh _gs_m.py | grep -E "fertig|rror" | tail -3
  ./shader_ruhe.sh 30 1200
  { echo "NAME='Test'; FID='bv9'; SKEL='Luca1'; MAT='$M'"; cat _gs_import.py; } > _gs_i.py; ./gs_ue.sh _gs_i.py | grep -E "GS-Import|rror" | tail -3
fi
SKG=/Game/Figuren/_Splat/GS/SKG_Test TAGX=t ./gs_lauf.sh Luca1 Idle_Breathing 0.5 "${ANSICHTEN:-kopf}"
