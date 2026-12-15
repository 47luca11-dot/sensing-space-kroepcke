#!/bin/bash
# laufendes Play: die uebrigen Detailkacheln nacheinander anfahren; Abbruch ab 7800 MB oder wenn der Editor stumm ist
for p in "-172,172 k_-172_172" "-344,0 k_-344_0" "-172,-172 k_-172_-172" "0,-344 k_0_-344" "172,-172 k_172_-172" "344,-172 k_344_-172" "0,344 k_0_344"; do
  set -- $p; { echo "TPZ=($1,0)"; cat _tp.py; } > _tp1.py
  T=$(timeout 60 uv run --no-project --python 3.11 python ue_run.py _tp1.py | grep -a "TP "); [ -z "$T" ] && { echo "STUMM bei $2 $(date +%T)"; exit 1; }
  M=0; for i in 1 2 3 4 5; do sleep 5; V=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits); [ $V -gt $M ] && M=$V; done
  python - "$2" $M "$T" <<'P'
import json,sys
d=json.load(open('../Saved/play_status.json',encoding='utf-8')); print(d.get('zeit'),sys.argv[1],'VRAM max',sys.argv[2],'fps(Status)',d.get('fps'),d.get('figur'),'fehler',d.get('fehler'),'|',sys.argv[3])
P
  [ $M -gt 7800 ] && { echo "UEBER GRENZE"; exit 2; }
done
grep -a "\[spiel\].*Ring" ../Saved/Logs/KroepckeUE.log | cut -c23-100 | tail -22
