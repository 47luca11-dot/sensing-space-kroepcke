#!/bin/bash
# ein Play-Start mit LUCA 1: Kroepcke -> Oper -> k_344_0, je Bildrate + Grafikspeicher + Bild. Bricht ab, wenn der Editor nicht antwortet.
vram() { nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits; }
st() { python -c "
import json
d=json.load(open('../Saved/play_status.json',encoding='utf-8')); print('   Status',{k:d.get(k) for k in ('zeit','fps','figur','pos','phase','fehler')})"; }
ok() { timeout 40 uv run --no-project --python 3.11 python ue_run.py _pie_frei.py 2>&1 | grep -q "PIE_" || { echo "EDITOR STUMM $(date +%T)"; tail -3 ../Saved/Logs/KroepckeUE.log | cut -c1-150; exit 1; }; }
tp() { { echo "TPZ=($1)"; cat _tp.py; } > _tp1.py; timeout 60 uv run --no-project --python 3.11 python ue_run.py _tp1.py | grep -a "TP "; }
mess() { ok; echo "== $1 $(date +%T) VRAM $(vram) MB"; st; timeout 90 bash _mess.sh "$1" "t.MaxFPS 0" 6 | grep -a "Bilder\|GPU min\|MiB\|KEINE"; bash play/bild.sh "$2" | tail -1; st; }
timeout 60 uv run --no-project --python 3.11 python ue_run.py play/steuer.py | grep -a Steuer
bash play/cmd.sh '[{"pie":"an"}]' 30 >/dev/null; st; bash play/cmd.sh '[{"taste":"One"}]' 3 >/dev/null
bash play/cmd.sh '[{"taste":"Enter"}]' 5 >/dev/null; bash play/cmd.sh '[{"taste":"Enter"}]' 25 >/dev/null; bash play/cmd.sh '[{"taste":"Two"}]' 4 >/dev/null
mess "20 Kroepcke LUCA1 Splat, frischer Editor" nl_kroepcke
tp "172,150,-60"; for i in 1 2 3 4 5 6 7 8; do sleep 5; echo "  +$((i*5)) s VRAM $(vram) $(grep -a 'Ring ' ../Saved/Logs/KroepckeUE.log | tail -1 | cut -c32-100)"; done
mess "21 Oper k_172_172 LUCA1" nl_oper
tp "300,0,-60"; for i in 1 2 3 4 5 6 7 8; do sleep 5; echo "  +$((i*5)) s VRAM $(vram) $(grep -a 'Ring ' ../Saved/Logs/KroepckeUE.log | tail -1 | cut -c32-100)"; done
mess "22 k_344_0 LUCA1" nl_344
tp "0,6,-95"; sleep 25; mess "23 zurueck Kroepcke" nl_zurueck
grep -a "\[spiel\].*Ring\|AddToWorld.*R_k\|RemoveFromWorld.*R_k" ../Saved/Logs/KroepckeUE.log | cut -c12-150 | tail -20
