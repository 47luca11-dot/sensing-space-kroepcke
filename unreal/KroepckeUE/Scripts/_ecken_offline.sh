#!/bin/bash
# wartet auf die vier Rohkacheln der Ecken, haelt dann rohkacheln.sh an (weitere Rohkacheln spaeter) und bereitet die Ecken offline vor
cd "$(dirname "$0")"
until grep -q "k_-344_-344 fertig" ../Saved/_roh4.log; do sleep 15; done
for p in $(ps -ef | grep "rohkacheln.sh" | grep -v grep | awk '{print $2}'); do kill -9 $p; done
powershell -NoProfile -Command "Get-CimInstance Win32_Process -Filter \"Name='blender.exe'\" | ? { \$_.CommandLine -match 'bake_nah.py.*k_-516_172' } | % { Stop-Process -Id \$_.ProcessId -Force }"
bash _lock.sh nimm headless kacheln 90 30
./ring_offline.sh "344,344 -344,344 344,-344 -344,-344"
uv run --no-project --python 3.11 --with shapely python ring_zuordnung.py
bash _lock.sh frei headless kacheln
echo ECKEN OFFLINE FERTIG
