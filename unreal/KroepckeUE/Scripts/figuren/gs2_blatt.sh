#!/bin/bash
# gs2_blatt.sh <ziel.jpg>: alle 4 Figuren vorbereiten + Referenzblatt (vorn, Seite, Seite, hinten, Blinzeln)
RUN="uv run --no-project --python 3.11 --with numpy,scipy,openexr,numba,pillow python"; export PYTHONIOENCODING=utf-8; T=$(dirname "$1")
for x in "bv9 Luca1" "bv10 Luca2" "bv11 Mo" "bv12 Carlos"; do $RUN gs2_prep.py $x 2>&1 | grep -E "Error|Füll|Nacken|Wange|Trace|Splats|Haar|ICP|Hinter"; set -- $x "$T"
 i=0; for y in ${WINKEL:-90 0 180 270}; do $RUN gs2_ref.py $2 "$T/p_$2_$i.png" $y "" 2>/dev/null >/dev/null || $RUN gs2_ref.py $2 "$T/p_$2_$i.png" $y >/dev/null; i=$((i+1)); done; BLINZEL=1 $RUN gs2_ref.py $2 "$T/p_$2_4.png" 90 > /dev/null; done
$RUN -c "
from PIL import Image
W=Image.new('RGB',(2000,1600))
for j,n in enumerate(('Luca1','Luca2','Mo','Carlos')):
  for i in range(5): W.paste(Image.open(r'$T/p_%s_%d.png'%(n,i)).resize((400,400)),(i*400,j*400))
W.save(r'$T/p.jpg')"; echo BLATT FERTIG
