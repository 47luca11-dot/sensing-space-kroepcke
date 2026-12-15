#!/bin/bash
# capture.sh TAG Kamera...  (SceneCapture über 90 Frames -> EXR -> eigenes Tonemapping; geht auch bei gesperrtem Bildschirm)
cd "$(dirname "$0")"; TAG=$1; shift; OUT="../Saved/Kroepcke_Shots"
for c in "$@"; do
  rm -f "$OUT/${TAG}_$c.exr"
  { echo "SHOT_TAG='$TAG'; CAM='$c'; FOCAL=${FOCAL:-15.0}; VFOV=${VFOV:-0}"; cat capture_fass_body.py; } > _cap_fass_tmp.py
  uv run --no-project --python 3.11 python ue_run.py _cap_fass_tmp.py 2>&1 | grep -E "gespeichert|Error|FEHLER|hinweis" | tail -2
  for i in $(seq 1 120); do [ -s "$OUT/${TAG}_$c.exr" ] && break; sleep 1; done; sleep 2
  uv run --no-project --python 3.11 --with numpy,pillow,openexr python tonemap.py "$OUT/${TAG}_$c.exr" "$OUT/${TAG}_$c.png" ${EV:-0} && rm -f "$OUT/${TAG}_$c.exr"
done
