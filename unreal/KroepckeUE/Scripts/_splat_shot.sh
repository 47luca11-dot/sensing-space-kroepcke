#!/bin/bash
# _splat_shot.sh TAG [ansichten]: Splat-Ansicht aufnehmen
cd "$(dirname "$0")"; OUT="../Saved/Kroepcke_Shots"; TAG=$1
for v in ${2:-vorn kopf}; do if [ $v = kopf ]; then VF=22; else VF=34; fi; c=Kamera_FP_$v; S="$TAG"
{ echo "SHOT_TAG='$S'; CAM='$c'; VFOV=$VF; FOCAL=15.0; VOLL_MIPS=False"; cat capture_fig_body.py; } > _capf_tmp.py
timeout 120 uv run --no-project --python 3.11 python ue_run.py _capf_tmp.py 2>&1 | grep -E "Error|FEHLER" | tail -2
for i in $(seq 1 600); do [ -s "$OUT/${S}_$c.exr" ] && break; sleep 1; done; sleep 2
uv run --no-project --python 3.11 --with numpy,pillow,openexr python tonemap.py "$OUT/${S}_$c.exr" "$OUT/${S}_$c.png" 0 2>&1 | tail -1; rm -f "${OUT:?}/${S:?}_${c:?}.exr"; done
