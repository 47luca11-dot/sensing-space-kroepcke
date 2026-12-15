#!/bin/bash
# Endzustand pruefen (DETAIL aus): ein Play-Start, Menuebild, dann Kern und fuenf Stellen ausserhalb
. /dev/null; st() { python -c "
import json
d=json.load(open('../Saved/play_status.json',encoding='utf-8')); print('  ',d.get('zeit'),'$1','VRAM',$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits),'fps(Status)',d.get('fps'),d.get('figur'),'fehler',d.get('fehler'))"; }
timeout 60 uv run --no-project --python 3.11 python ue_run.py play/steuer.py | grep -a Steuer
bash play/cmd.sh '[{"pie":"an"}]' 30 >/dev/null; bash play/cmd.sh '[{"taste":"One"}]' 8 >/dev/null; bash play/bild.sh bl_menue | tail -1
bash play/cmd.sh '[{"taste":"Enter"}]' 5 >/dev/null; bash play/cmd.sh '[{"taste":"Enter"}]' 30 >/dev/null; bash play/cmd.sh '[{"taste":"Two"}]' 4 >/dev/null; st Kroepcke
timeout 90 bash _mess.sh "30 Endzustand ohne Detailkacheln, Kroepcke LUCA1" "t.MaxFPS 0" 6 | grep -a "Bilder\|GPU min\|MiB\|KEINE"
for p in "172,150 Oper" "-172,-172 k_-172_-172" "0,-344 k_0_-344" "344,-172 k_344_-172" "0,344 k_0_344"; do set -- $p; { echo "TPZ=($1,0)"; cat _tp.py; } > _tp1.py
  timeout 60 uv run --no-project --python 3.11 python ue_run.py _tp1.py | grep -a "TP "; sleep 14; st "$2"; [ "$2" = Oper ] && bash play/bild.sh bl_oper | tail -1; done
grep -a "\[spiel\].*Ring\|Fernstadt da" ../Saved/Logs/KroepckeUE.log | cut -c23-110 | tail -4
bash play/cmd.sh '[{"pie":"aus"}]' 8 | cut -c1-70; grep -a "Leistung zur" ../Saved/Logs/KroepckeUE.log | tail -1 | cut -c12-90
