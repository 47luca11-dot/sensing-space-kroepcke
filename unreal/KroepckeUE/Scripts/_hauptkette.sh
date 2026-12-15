#!/bin/bash
# 2.12.: alle Ring-Schritte nacheinander (ersetzt die einzelnen Warteketten). Jede Stufe schreibt ihr Log nach Saved/_kette_*.log.
cd "$(dirname "$0")"; L=../Saved
rm -f ../Saved/_ring_halt.flag
./_ring2_ue_c.sh > $L/_kette_ring2.log 2>&1
./_nach_ring2.sh  $L/_kette_ring2.log > $L/_kette_nach.log 2>&1
./_nach_ring2b.sh $L/_kette_nach.log  > $L/_kette_kiosk.log 2>&1
uv run --no-project --python 3.11 --with pillow python vergleich_kiosk.py
./_nach_ring2c.sh $L/_kette_kiosk.log > $L/_kette_moebel.log 2>&1
./_nach_ring2d.sh $L/_kette_moebel.log > $L/_kette_laden.log 2>&1
echo "KIOSK+RING2 FERTIG $(date +%H:%M)"
./_ring3_ue.sh    $L/_kette_laden.log > $L/_kette_ring3.log 2>&1
tail -3 $L/_kette_ring3.log; echo "HAUPTKETTE FERTIG $(date +%H:%M)"
