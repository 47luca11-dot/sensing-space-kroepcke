#!/bin/bash
# Zweiter Ring-Durchgang in kleinen Editor-Schritten mit Pausen (andere Sitzungen kommen dazwischen)
cd "$(dirname "$0")"; . ./_lauf.sh
for f in _rk_*.py _ik_*.py; do lauf $f; done
for i in $(seq 1 20); do lauf _kor_teil.py; echo "$R" | grep -q "ALLE" && break; done
for f in _fb_ring2.py fuellboden_heben.py boden_ring2.py baeume_ring.py _mat_ohne_baeume.py glas.py material_reparatur.py innen_dunkler.py _kollision_ring.py kc_travertin.py glas_ohne_innen.py vitrine_kunst_fix.py; do lauf $f; done
echo RING2 FERTIG
