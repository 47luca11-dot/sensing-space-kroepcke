#!/bin/bash
# gs_lauf.sh NAME [CLIP] [T] [ANSICHTEN]: Vorschau-Figur + GS-Splats + Aufnahmen -> Saved/Kroepcke_Shots/gs_<NAME>_<CLIP>_Kamera_FP_<v>.png
cd "$(dirname "$0")"; NAME=$1; CLIP=${2:-Walk}; T=${3:-0.3}; OUT="../Saved/Kroepcke_Shots"
if [ -z "$NUR_SHOT" ]; then { echo "FIG='$NAME'; CLIP='$CLIP'; T=$T"; cat fig_portraet.py; } > _gs_fp.py; ./gs_ue.sh _gs_fp.py | grep "$NAME"
{ echo "NAME='$NAME'; SICHT='${SICHT:-splats}'"; [ -n "$SKG" ] && echo "SKG='$SKG'"; cat _gs_haengen.py; } > _gs_h.py; ./gs_ue.sh _gs_h.py | grep -E "GS-|rror"; fi
[ -z "$OHNE_RUHE" ] && ./shader_ruhe.sh 40 1800
for v in ${4:-vorn seite kopf}; do if [ $v = kopf ]; then VF=22; else VF=34; fi; c=Kamera_FP_$v; S="gs${TAGX}_${NAME}_${CLIP}"
  { echo "SHOT_TAG='$S'; CAM='$c'; VFOV=$VF; FOCAL=15.0; VOLL_MIPS=False"; cat capture_fig_body.py; } > _gs_cap.py
  ./gs_ue.sh _gs_cap.py | grep -E "Error|FEHLER" | tail -2
  for i in $(seq 1 600); do [ -s "$OUT/${S}_$c.exr" ] && break; sleep 1; done; sleep 2
  uv run --no-project --python 3.11 --with numpy,pillow,openexr python tonemap.py "$OUT/${S}_$c.exr" "$OUT/${S}_$c.png" 0 2>&1 | tail -1; rm -f "$OUT/${S}_$c.exr"
done
