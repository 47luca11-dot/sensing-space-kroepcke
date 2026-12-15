#!/bin/bash
cd "$(dirname "$0")"; . ./_lauf.sh
until grep -q "RING2 FERTIG" "$1"; do sleep 30; done
lauf baeume_bq.py; lauf moebel_mat.py
echo NACH FERTIG
