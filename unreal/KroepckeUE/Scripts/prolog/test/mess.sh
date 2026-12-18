#!/bin/bash
# mess.sh <name> [topN]: Bildzeiten im laufenden Prolog-Testspiel messen (CSV-Profil ueber 200 Bilder, Auswertung leistung/lies.py)
cd "$(dirname "$0")"; export PYTHONIOENCODING=utf-8; ST="../../../Saved/_lst_status.txt"; rm -f "$ST"
P=$(grep -ao "PID [0-9]*" ../../../Saved/_locks/prolog_test.lock | head -1 | cut -d' ' -f2); powershell -NoProfile -ExecutionPolicy Bypass -File fokus.ps1 $P >/dev/null
{ cat ../../leistung/mess_spiel.txt; printf '\nlos("%s", ["r.ScreenPercentage 80"], n=200)\n' "$1"; } > _m_tmp.txt; python ue.py _m_tmp.txt | grep -a "rror\|FEHLER" | cut -c1-300
for i in $(seq 1 25); do [ -f "$ST" ] && break; sleep 1; done; rm -f _m_tmp.txt; [ -f "$ST" ] || { echo "$1: keine Messung"; exit 1; }
sleep 3; python ../../leistung/lies.py "$1" "${2:-10}"
