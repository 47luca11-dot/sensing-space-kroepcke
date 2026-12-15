#!/bin/bash
# _splat_lauf.sh NAME FID: Import + Material + Vorschau gehend + Aufnahmen Mesh/Splats -> Saved/Kroepcke_Shots/splat_gehend_<NAME>.jpg
cd "$(dirname "$0")"; NAME=$1; FID=$2; R="uv run --no-project --python 3.11 python ue_run.py"
if [ -n "$IMPORT" ]; then { echo "NAME='$NAME'; FID='$FID'"; cat _splatk_import.py; } > _t1.py; timeout 900 $R _t1.py 2>&1 | grep -E "Knochen|fehlt|rror"; fi
{ echo "NAME='$NAME'; EINZUG=${EINZUG:-1.0}"; cat _einzug.py; } > _t2.py; timeout 600 $R _t2.py 2>&1 | grep -E "Einzug|rror"
timeout 60 $R _splat_weg.py > /dev/null 2>&1; { echo "FIG='$NAME'; CLIP='Walk'; T=0.3"; cat fig_portraet.py; } > _fp_tmp.py; timeout 200 $R _fp_tmp.py 2>&1 | grep "$NAME"
for M in splats mesh; do
  { echo "SICHT='$M'; NAME='$NAME'; FID='$FID'"; cat _splatk_haengen.py; } > _t3.py; timeout 300 $R _t3.py 2>&1 | grep -E "Splat-A|rror"
  ./_splat_shot.sh "walk_${NAME}_$M" "vorn seite kopf"
done
cd ../Saved/Kroepcke_Shots; uv run --no-project --python 3.11 --with pillow python -c "
from PIL import Image
W=540;H=960;m=Image.new('RGB',(W*2,H*3))
for r,v in enumerate(['vorn','seite','kopf']):
  for c,t in enumerate(['mesh','splats']):
    m.paste(Image.open('walk_${NAME}_%s_Kamera_FP_%s.png'%(t,v)).convert('RGB').resize((W,H)),(c*W,r*H))
m.save('splat_gehend_${NAME}.jpg',quality=88)"; echo fertig
