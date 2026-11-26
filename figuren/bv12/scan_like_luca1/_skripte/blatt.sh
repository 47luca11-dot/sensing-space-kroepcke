# blatt.sh <ordner> <name> <ansichten> <posen...>  -> <name>.png (Posen nebeneinander, Ansichten untereinander)
PY=/c/Users/luca/AppData/Local/Temp/claude/86a9b6371061b51e/8fff28a3-2832-4af9-8c96-1145fa294d87/scratchpad/venv311/Scripts/python.exe
O="$1"; N="$2"; V="$3"; shift 3; L=""
for p in "$@"; do $PY srender.py "$O/bv12_splats.ply" "_t_$p.png" --skin "$O/bv12_skin.bin" --pose "posen/$p.npz" --H 560 --W 330 --ansichten "$V" --xc 0 --yc 0.07 --span 2.0 --zc 0.95 > /dev/null & L="$L _t_$p.png"; done; wait
$PY -c "
import sys; from PIL import Image; import numpy as np
ims=[np.array(Image.open(f)) for f in sys.argv[2:]]; nv=len('$V'.split(',')); w=ims[0].shape[1]//nv
rows=[np.concatenate([im[:, k*w:(k+1)*w] for im in ims],1) for k in range(nv)]
Image.fromarray(np.concatenate(rows,0)).save(sys.argv[1])" "$N.png" $L
rm -f $L; echo "$N.png"
