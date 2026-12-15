#!/bin/bash
cd "$(dirname "$0")"
for s in _kor_kacheln.py _imp_ring2.py _fb_ring2.py fuellboden_heben.py boden_ring2.py; do
  sleep 40; echo "== $s $(date +%H:%M)"; uv run --no-project --python 3.11 python ue_run.py $s 2>&1 | grep -v "^$" | grep -v Resource | tail -3
done
./_kette_ring2.sh
