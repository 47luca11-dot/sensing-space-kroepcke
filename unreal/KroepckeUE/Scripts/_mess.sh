#!/bin/bash
# _mess.sh <name> "<cvar wert;cvar wert>" [sek]: setzt die Werte im laufenden Play, misst Frame/Game/Render/GPU-Zeit (Median, ms)
H="C:/Users/luca/Documents/Sensing Space/Claude Code/output/hannover/unreal/KroepckeUE"; cd "$H/Scripts"
ue() { uv run --no-project --python 3.11 python ue_run.py "$1" 2>&1 | grep -a "MESS\|rror" | cut -c1-400; }
py() { python - "$1" "$2" <<'P'
import sys,json
c=[x.strip() for x in sys.argv[1].split(";") if x.strip()]
open("_mess_jetzt.py","w",encoding="utf-8").write("MESS = dict(name=%r, cmds=%s)\n"%(sys.argv[2],c)+open("_mess.py",encoding="utf-8").read())
P
ue _mess_jetzt.py; }
py "$2" "$1 setzen"; sleep 5
py "csvprofile start" "$1 start"; sleep ${3:-8}; py "csvprofile stop" "$1 stop"; sleep 3
python _mess_lies.py "$1" "$2" | tee -a ../Saved/_fps_mess.txt; nvidia-smi --query-gpu=memory.used,utilization.gpu --format=csv,noheader
