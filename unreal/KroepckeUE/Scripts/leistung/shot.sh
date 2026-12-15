#!/bin/bash
# shot.sh <PID> <TAG>: Fenster nach vorn, dann Bildschirmfoto nach Saved/LeistungShots/<TAG>.png
cd "/c/Users/luca/Documents/Sensing Space/Claude Code/output/hannover/unreal/KroepckeUE/Scripts/leistung"
powershell -NoProfile -ExecutionPolicy Bypass -File fokus.ps1 $1 >/dev/null; sleep 1.5
printf 'import unreal, spiel.kern as K\nd = r"C:\\Users\\luca\\Documents\\Sensing Space\\Claude Code\\output\\hannover\\unreal\\KroepckeUE\\Saved\\LeistungShots"\nunreal.SystemLibrary.execute_console_command(K.S["welt"], "HighResShot 1 filename=\\"%%s/%s.png\\"" %% d)\nprint("shot %s")\n' "$2" "$2" > _s_tmp.txt
export PYTHONIOENCODING=utf-8; python ue.py _s_tmp.txt | head -2
