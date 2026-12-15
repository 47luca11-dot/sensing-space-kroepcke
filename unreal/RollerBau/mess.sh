#!/bin/bash
# mess.sh film.py tag : PIE neu, Film fahren, warten   (NEU=1: Level neu bauen)
cd "$(dirname "$0")/../KroepckeUE"; M=../RollerBau/mini.sh
bash $M ../RollerBau/Saved/n3.py >/dev/null; sleep 2; [ -n "$NEU" ] && bash $M Scripts/roller/t_level.py; bash $M Scripts/roller/t_pie.py; sleep ${W:-9}; rm -f Saved/Kroepcke_Shots/$2/mess.txt
bash $M $1; for i in $(seq 1 85); do [ -f Saved/Kroepcke_Shots/$2/mess.txt ] && break; sleep 1; done; tail -3 Saved/Kroepcke_Shots/$2/mess.txt
