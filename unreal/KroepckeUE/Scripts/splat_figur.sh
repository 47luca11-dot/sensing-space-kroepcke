#!/bin/bash
# splat_figur.sh <Name> <fid> [OHNE_HAND 0|1]: Knochen (Referenzpose) -> Splat-Teil-Meshes -> Import -> Vergleichsbild
cd "$(dirname "$0")"; NAME=$1; FID=$2; R="uv run --no-project --python 3.11 python ue_run.py"
timeout 60 $R _splat_weg.py > /dev/null 2>&1
{ echo "FIG='$NAME'; CLIP='Walk'; T=0.3"; cat fig_portraet.py; } > _fp_tmp.py; timeout 200 $R _fp_tmp.py 2>&1 | grep "$NAME"
{ echo "NAME='$NAME'; FID='$FID'"; cat _knochen.py; } > _t0.py; timeout 60 $R _t0.py 2>&1 | grep -E "Knochen|rror"
( cd figuren && rm -f ../../Import/Splat/${FID}_knochen/*.glb && OHNE_HAND=${3:-0} uv run --no-project --python 3.11 --with numpy --with scipy python splat_knochen.py $FID ../../Import/Splat/${FID}_knochen 2>&1 | tail -1 )
IMPORT=1 EINZUG=0.0 ./_splat_lauf.sh $NAME $FID 2>&1 | grep -v "^ok"
