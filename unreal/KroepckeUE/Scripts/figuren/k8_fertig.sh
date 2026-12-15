#!/bin/bash
cd "$(dirname "$0")"; I="../../Import/Figuren"
declare -A N=([bv12]=Carlos [bv10]=Luca2 [bv11]=Mo [andis]=Andis)
for f in ${LISTE:-bv12 bv10 andis bv11}; do
  until grep -qE "K8 FERTIG $f" $I/$f/k8/log.txt 2>/dev/null; do sleep 30; done
  ./k8_nach.sh $f
  { echo "FIGS=[(\"$f\",\"${N[$f]}\")]; NSTAERKE=1.0"; cat ue_80_k8.py; } > ../_k8tmp_$f.py
  (cd ..; uv run --no-project --python 3.11 python ue_run.py _k8tmp_$f.py 2>&1 | grep -v "^OK" | tail -2)
  (cd ../..; ./Scripts/fig_shots.sh nach ${N[$f]} 2>&1 | grep -c "^ok")
  echo "IMPORT FERTIG $f $(date +%H:%M)"
done
echo ALLE_FERTIG
