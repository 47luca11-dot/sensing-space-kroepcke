#!/bin/bash
# shots.sh TAG [Kamera ...]  -> Saved/Kroepcke_Shots/TAG_<Kamera>.png, eine nach der anderen
cd "$(dirname "$0")"; TAG=$1; shift; CAMS=${@:-Kamera_cafe Kamera_kroepcke_n Kamera_bahnhofstr}
for c in $CAMS; do
  f="../Saved/Kroepcke_Shots/${TAG}_${c}.png"; rm -f "$f"
  { echo "SHOT_TAG='$TAG'; CAM='$c'; FOCAL=${FOCAL:-15.0}"; cat shot1_body.py; } > _shot_tmp.py
  uv run --no-project --python 3.11 python ue_run.py _shot_tmp.py | grep -E "geplant|FEHLER"
  for i in $(seq 1 120); do [ -f "$f" ] && break; sleep 1; done; sleep 2; ls "$f" 2>/dev/null || echo "kein Bild $c"
done
