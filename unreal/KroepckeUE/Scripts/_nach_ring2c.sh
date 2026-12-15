#!/bin/bash
# nach Kiosk: Stadtmoebel fuer alle Ring-Kacheln neu setzen
cd "$(dirname "$0")"; . ./_lauf.sh
until grep -q "KIOSK FERTIG" "$1"; do sleep 30; done
for f in moebel_ring_setzen.py moebel_mat.py _kollision_ring.py; do lauf $f; done
echo MOEBEL2 FERTIG
