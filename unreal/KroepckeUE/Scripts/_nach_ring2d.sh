#!/bin/bash
cd "$(dirname "$0")"; . ./_lauf.sh
until grep -q "MOEBEL2 FERTIG" "$1"; do sleep 30; done
lauf laden_heller.py
echo LADEN FERTIG
