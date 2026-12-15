#!/bin/bash
# fig_shots.sh TAG Figur [Clip] [T] -> Saved/Kroepcke_Shots/<TAG>_<Figur>_Kamera_FP_<ansicht>.png
cd "$(dirname "$0")"; TAG=$1; FIG=$2; CLIP=${3:-Idle_Breathing}; T=${4:-0.3}; OUT="../Saved/Kroepcke_Shots"
{ echo "FIG='$FIG'; CLIP='$CLIP'; T=$T"; cat fig_portraet.py; } > _fp_tmp.py
uv run --no-project --python 3.11 python ue_run.py _fp_tmp.py 2>&1 | grep -v "^OK" | grep -v Deprec | tail -1
for v in ${ANSICHTEN:-vorn hinten seite oben kopf}; do
  if [ "$v" = "kopf" ]; then VF=22; else VF=${VFOV:-34}; fi
  c=Kamera_FP_$v; S="${TAG}_$FIG"; rm -f "$OUT/${S}_$c.exr"
  { echo "SHOT_TAG='$S'; CAM='$c'; VFOV=$VF; FOCAL=15.0; VOLL_MIPS=${VOLL_MIPS:-True}"; cat capture_fig_body.py; } > _capf_tmp.py
  uv run --no-project --python 3.11 python ue_run.py _capf_tmp.py 2>&1 | grep -E "Error|FEHLER" | tail -2
  for i in $(seq 1 900); do [ -s "$OUT/${S}_$c.exr" ] && break; sleep 1; done; sleep 2
  uv run --no-project --python 3.11 --with numpy,pillow,openexr python tonemap.py "$OUT/${S}_$c.exr" "$OUT/${S}_$c.png" ${EV:-0} 2>&1 | tail -1 && rm -f "$OUT/${S}_$c.exr"
done
