#!/bin/bash
cd "$(dirname "$0")"
for s in _kor_nur.py _mat_ohne_baeume.py glas.py material_reparatur.py innen_dunkler.py _kollision_ring.py kc_travertin.py glas_ohne_innen.py vitrine_kunst_fix.py moebel_mat.py; do
  sleep 40; echo "== $s $(date +%H:%M)"; uv run --no-project --python 3.11 python ue_run.py $s 2>&1 | grep -v "^$" | tail -3
done
echo KETTE FERTIG
