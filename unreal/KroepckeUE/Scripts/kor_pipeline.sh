#!/bin/bash
# Korrektur-GLBs neu einsetzen + Materialkette (ohne Kachel-Reimport). Aufruf: ./kor_pipeline.sh
cd "$(dirname "$0")"
for s in _kor_nur.py _mat_ohne_baeume.py glas.py material_reparatur.py innen_dunkler.py kollision.py; do
  echo "== $s"; uv run --no-project --python 3.11 python ue_run.py $s 2>&1 | grep -v "^$" | tail -3
done
