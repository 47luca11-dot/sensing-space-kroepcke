#!/bin/bash
# Testhilfe: t.sh status | t.sh taste "Enter ä" | t.sh shot TAG | t.sh py "<code>"
cd "/c/Users/luca/Documents/Sensing Space/Claude Code/output/hannover/unreal/KroepckeUE/Scripts"
case "$1" in
  status) python schnee/ue_run_schnee.py schnee/_t_status.py ;;
  taste) printf 'import builtins\nbuiltins._sn_tasten = "%s".split()\n' "$2" > schnee/_t_tmp.py; cat schnee/_t_taste.py >> schnee/_t_tmp.py; python schnee/ue_run_schnee.py schnee/_t_tmp.py ;;
  shot) printf 'import builtins\nbuiltins._sn_tag = "%s"\n' "$2" > schnee/_t_tmp.py; cat schnee/_t_shot.py >> schnee/_t_tmp.py; python schnee/ue_run_schnee.py schnee/_t_tmp.py ;;
  py) printf '%s\n' "$2" > schnee/_t_tmp.py; python schnee/ue_run_schnee.py schnee/_t_tmp.py ;;
esac
