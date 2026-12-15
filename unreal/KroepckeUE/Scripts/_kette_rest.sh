#!/bin/bash
# Restschritte der Materialkette, 40 s Pause zwischen Editor-Aufrufen (andere Sitzungen kommen dazwischen); wartet, solange der Editor belegt ist.
cd "$(dirname "$0")"
L=${@:-glas.py material_reparatur.py innen_dunkler.py _kollision_ring.py kc_travertin.py glas_ohne_innen.py vitrine_kunst_fix.py moebel_ring_setzen.py moebel_mat.py _k_ring.py _k_ring_boden.py}
for s in $L; do
  for v in $(seq 1 60); do
    sleep 40; R=$(uv run --no-project --python 3.11 python ue_run.py $s 2>&1 | grep -v "^$" | grep -v Resource | tail -3)
    echo "$R" | grep -q "kein Editor gefunden" || break
  done
  echo "== $s $(date +%H:%M)"; echo "$R"
done
echo REST FERTIG
