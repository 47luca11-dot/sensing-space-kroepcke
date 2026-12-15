#!/bin/bash
# Testhilfe Effekte: t.sh taste "Enter N" | t.sh shot TAG [RES] | t.sh py "<code>" | t.sh datei <datei>
cd "/c/Users/luca/Documents/Sensing Space/Claude Code/output/hannover/unreal/KroepckeUE/Scripts/effekte"
export PYTHONIOENCODING=utf-8
case "$1" in
  taste) printf 'import spiel.kern as K\nfor k in "%s".split(): K.TEST["einmal"].add(k)\nprint("gedrueckt")\n' "$2" > _t_tmp.py; python ue_run_eff.py _t_tmp.py ;;
  shot) printf 'import unreal, spiel.kern as K\nd = r"C:\\Users\\luca\\Documents\\Sensing Space\\Claude Code\\output\\hannover\\unreal\\KroepckeUE\\Saved\\EffektShots"\nunreal.SystemLibrary.execute_console_command(K.S["welt"], %s)\nprint("shot", "%s", "dt", round(K.S.get("_dt", 0), 4))\n' "'HighResShot ${3:-1} filename=\"%s/$2.png\"' % d" "$2" > _t_tmp.py; python ue_run_eff.py _t_tmp.py ;;
  py) printf '%s\n' "$2" > _t_tmp.py; python ue_run_eff.py _t_tmp.py ;;
  datei) python ue_run_eff.py "$2" ;;
esac
