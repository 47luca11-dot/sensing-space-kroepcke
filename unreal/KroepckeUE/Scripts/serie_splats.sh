#!/bin/bash
# serie_splats.sh TAG "Name:fid Name:fid ..." NF: Lauf-Serie mit Splats je Figur, danach ein Video aller Figuren
cd "$(dirname "$0")"; TAG=$1; FIGS=$2; NF=${3:-12}; OUT="../Saved/Kroepcke_Shots"; R="uv run --no-project --python 3.11 python ue_run.py"
for FF in $FIGS; do FIG=${FF%%:*}; FID=${FF##*:}
 for i in $(seq 0 $((NF-1))); do
  { echo "FIG='$FIG'; CLIP='Walk'; TEMPO=150; I=$i; NF=$NF; KURS=0"; cat fig_serie.py; } > _ser_tmp.py; $R _ser_tmp.py 2>&1 | grep -E "Error" | tail -1
  { echo "SICHT='splats'; NAME='$FIG'; FID='$FID'; ZIEL='Serie_$FIG'"; cat _splatk_haengen.py; } > _t3s.py; $R _t3s.py 2>&1 | grep -E "rror" | tail -1
  S="${TAG}_${FIG}_$(printf %02d $i)"; rm -f "${OUT:?}/${S:?}_Kamera_FS.exr"
  { echo "SHOT_TAG='$S'; CAM='Kamera_FS'; VFOV=${VFOV:-55}; FOCAL=15.0; VOLL_MIPS=False"; cat capture_fig_body.py; } > _capf_tmp3.py; $R _capf_tmp3.py 2>&1 | grep -E "Error" | tail -1
  for j in $(seq 1 900); do [ -s "$OUT/${S}_Kamera_FS.exr" ] && break; sleep 1; done; sleep 2
  uv run --no-project --python 3.11 --with numpy,pillow,openexr python tonemap.py "$OUT/${S}_Kamera_FS.exr" "$OUT/${S}_Kamera_FS.png" 0 2>&1 | tail -1; rm -f "${OUT:?}/${S:?}_Kamera_FS.exr"
 done
done
ls $OUT/${TAG}_*_Kamera_FS.png | sort -V > /dev/null
i=0; mkdir -p $OUT/_${TAG}; for FF in $FIGS; do FIG=${FF%%:*}; for f in $OUT/${TAG}_${FIG}_*_Kamera_FS.png; do cp "$f" $OUT/_${TAG}/$(printf %04d $i).png; i=$((i+1)); done; done
ffmpeg -y -loglevel error -framerate 6 -i $OUT/_${TAG}/%04d.png -vf "scale=720:-2" -c:v libx264 -pix_fmt yuv420p $OUT/serie_${TAG}.mp4 && echo "VIDEO $OUT/serie_${TAG}.mp4"
