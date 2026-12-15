#!/bin/bash
# Dritter Ring-Durchgang (516-m-Reihe inkl. Steintor) nach _nach_ring2d (LADEN FERTIG)
cd "$(dirname "$0")"; . ./_lauf.sh
until grep -q "LADEN FERTIG" "$1"; do sleep 30; done
for f in _rk3_*.py _ik3_*.py; do lauf $f; done
for i in $(seq 1 20); do lauf _kor_teil.py; echo "$R" | grep -q "ALLE" && break; done
for f in _fb_ring3.py fuellboden_heben.py boden_ring2.py baeume_ring.py baeume_bq.py _mat_ohne_baeume.py glas.py material_reparatur.py innen_dunkler.py laden_heller.py _kollision_ring.py kc_travertin.py glas_ohne_innen.py moebel_ring_setzen.py moebel_mat.py _kollision_ring.py; do lauf $f; done
echo RING3 FERTIG
