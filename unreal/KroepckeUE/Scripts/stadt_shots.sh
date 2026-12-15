#!/bin/bash
# stadt_shots.sh TAG SZENE [VFOV] -> Saved/Kroepcke_Shots/<TAG>_<Kamera>.png
cd "$(dirname "$0")"; TAG=$1; SZ=$2; VF=${3:-48}; OUT="../Saved/Kroepcke_Shots"
declare -A K=([kroepcke]=Kamera_kroepcke_n [bahnhof]=Kamera_bahnhofstr [bahnhof2]=Kamera_FSB); c=${K[$SZ]}
{ echo "SZENE='$SZ'; PLAN=${PLAN:-None}"; cat fig_stadt.py; } > _fs_tmp.py
uv run --no-project --python 3.11 python ue_run.py _fs_tmp.py 2>&1 | grep -v "^OK" | grep -v Deprec | tail -5
rm -f "$OUT/${TAG}_$c.exr"
{ echo "SHOT_TAG='$TAG'; CAM='$c'; VFOV=$VF; FOCAL=15.0"; cat capture_fig_body.py; } > _capf_tmp2.py
uv run --no-project --python 3.11 python ue_run.py _capf_tmp2.py 2>&1 | grep -E "Error" | tail -2
for i in $(seq 1 900); do [ -s "$OUT/${TAG}_$c.exr" ] && break; sleep 1; done; sleep 2
uv run --no-project --python 3.11 --with numpy,pillow,openexr python tonemap.py "$OUT/${TAG}_$c.exr" "$OUT/${TAG}_$c.png" ${EV:-0} 2>&1 | tail -1 && rm -f "$OUT/${TAG}_$c.exr"
