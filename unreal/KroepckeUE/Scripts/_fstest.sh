#!/bin/bash
# Endzustand pruefen (DETAIL aus): ein Play-Start, Menuebild, dann Kern und fuenf Stellen ausserhalb
. /dev/null; st() { python -c "
import json
d=json.load(open('../Saved/play_status.json',encoding='utf-8')); print('  ',d.get('zeit'),'$1','VRAM',$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits),'fps(Status)',d.get('fps'),d.get('figur'),'fehler',d.get('fehler'))"; }
timeout 60 uv run --no-project --python 3.11 python ue_run.py play/steuer.py | grep -a Steuer
bash play/cmd.sh '[{"pie":"an"}]' 30 >/dev/null; bash play/cmd.sh '[{"taste":"One"}]' 8 >/dev/null; bash play/bild.sh bl_fs_menue | tail -1
bash play/cmd.sh '[{"taste":"Enter"}]' 5 >/dev/null; bash play/cmd.sh '[{"taste":"Enter"}]' 30 >/dev/null; bash play/cmd.sh '[{"taste":"Two"}]' 4 >/dev/null; st Kroepcke
timeout 90 bash _mess.sh "40 Fernstadt texturiert, Kroepcke LUCA1" "t.MaxFPS 0" 6 | grep -a "Bilder\|GPU min\|MiB\|KEINE"
N=1; for p in "172,150 Oper oper" "344,-172 k_344_-172 ost" "0,-344 k_0_-344 nord"; do set -- $p; { echo "TPZ=($1,0)"; cat _tp.py; } > _tp1.py
  timeout 60 uv run --no-project --python 3.11 python ue_run.py _tp1.py | grep "TP "; sleep 14; st "$2"; bash play/bild.sh fs_$3 | tail -1; N=$((N+1)); timeout 90 bash _mess.sh "$((40+N)) Fernstadt $2 LUCA1" "t.MaxFPS 0" 6 | grep -a "Bilder\|GPU min\|MiB\|KEINE"; done
{ echo "TPZ=(0,0,0)"; cat _tp.py; } > _tp1.py; timeout 60 uv run --no-project --python 3.11 python ue_run.py _tp1.py | grep "TP "; sleep 14; st Kroepcke_zurueck
timeout 90 bash _mess.sh "45 Fernstadt Kroepcke zurueck LUCA1" "t.MaxFPS 0" 6 | grep -a "Bilder\|GPU min\|MiB\|KEINE"
grep -a "\[spiel\].*Ring\|Fernstadt da" ../Saved/Logs/KroepckeUE.log | cut -c23-110 | tail -4
bash play/cmd.sh '[{"pie":"aus"}]' 8 | cut -c1-70; grep -a "Leistung zur" ../Saved/Logs/KroepckeUE.log | tail -1 | cut -c12-90
