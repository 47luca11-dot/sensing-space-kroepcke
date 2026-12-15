#!/bin/bash
# Testhilfe Leistung: t.sh taste "Enter N" | t.sh py "<code>" | t.sh datei <datei>
cd "/c/Users/luca/Documents/Sensing Space/Claude Code/output/hannover/unreal/KroepckeUE/Scripts/leistung"
export PYTHONIOENCODING=utf-8
case "$1" in
  taste) printf 'import spiel.kern as K\nfor k in "%s".split(): K.TEST["einmal"].add(k)\nprint("gedrueckt")\n' "$2" > _t_tmp.txt; python ue.py _t_tmp.txt ;;
  py) printf '%s\n' "$2" > _t_tmp.txt; python ue.py _t_tmp.txt ;;
  datei) python ue.py "$2" ;;
esac
