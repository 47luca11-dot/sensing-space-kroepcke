#!/bin/bash
# serie.sh TAG FIG CLIP TEMPO NF
cd "$(dirname "$0")"; TAG=$1; FIG=$2; CLIP=$3; TEMPO=$4; NF=$5; OUT="../Saved/Kroepcke_Shots"
for i in $(seq ${START:-0} $((NF-1))); do
  { echo "FIG='$FIG'; CLIP='$CLIP'; TEMPO=$TEMPO; I=$i; NF=$NF; KURS=${KURS:-0}"; cat fig_serie.py; } > _ser_tmp.py
  uv run --no-project --python 3.11 python ue_run.py _ser_tmp.py 2>&1 | grep -E "Bild|Error" | tail -1
  S="${TAG}_$(printf %02d $i)"; rm -f "$OUT/${S}_Kamera_FS.exr"
  { echo "SHOT_TAG='$S'; CAM='Kamera_FS'; VFOV=${VFOV:-55}; FOCAL=15.0"; cat capture_fig_body.py; } > _capf_tmp3.py
  uv run --no-project --python 3.11 python ue_run.py _capf_tmp3.py 2>&1 | grep -E "Error" | tail -1
  for j in $(seq 1 900); do [ -s "$OUT/${S}_Kamera_FS.exr" ] && break; sleep 1; done; sleep 2
  uv run --no-project --python 3.11 --with numpy,pillow,openexr python tonemap.py "$OUT/${S}_Kamera_FS.exr" "$OUT/${S}_Kamera_FS.png" ${EV:-0} 2>&1 | tail -1 && rm -f "$OUT/${S}_Kamera_FS.exr"
done
