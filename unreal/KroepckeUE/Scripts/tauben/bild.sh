#!/bin/bash
# bild.sh TAG "ax,ay,az" "bx,by,bz" [vfov]  -> Saved/Kroepcke_Shots/TAG.png (Editor-Welt, eigenes Capture-Skript)
cd "$(dirname "$0")/.."; TAG=$1; OUT="../Saved/Kroepcke_Shots"; rm -f "$OUT/$TAG.exr"
{ echo "_TB = ('$TAG', ($2), ($3), ${4:-60})"; cat tauben/ue_t6_bild.py; } > tauben/_bild_tmp.py
uv run --no-project --python 3.11 python tauben/ue_beharrlich.py tauben/_bild_tmp.py 60 2>&1 | grep -iE "aufnahme|error|fehler" | tail -2
for i in $(seq 1 240); do [ -s "$OUT/$TAG.exr" ] && break; sleep 1; done; sleep 2
uv run --no-project --python 3.11 --with numpy,pillow,openexr python tonemap.py "$OUT/$TAG.exr" "$OUT/$TAG.png" ${EV:-0} 2>&1 | tail -1 && rm -f "$OUT/$TAG.exr"
