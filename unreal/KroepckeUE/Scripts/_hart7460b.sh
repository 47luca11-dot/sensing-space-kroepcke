#!/bin/bash
# einmalig: haengenden Editor nach Grafikabsturz beenden, nur wenn Log > 10 min steht und Remote stumm ist
L=../Saved/Logs/KroepckeUE.log
while [ $(( $(date +%s) - $(stat -c %Y $L) )) -le 605 ]; do powershell -NoProfile -Command "if(Get-Process -Id 7460 -EA SilentlyContinue){exit 0}else{exit 1}" || { echo "hat sich selbst beendet"; break; }; sleep 10; done
if powershell -NoProfile -Command "if(Get-Process -Id 7460 -EA SilentlyContinue){exit 0}else{exit 1}"; then
  timeout 40 uv run --no-project --python 3.11 python ue_run.py _pie_frei.py 2>&1 | grep -q "PIE_" && { echo "Remote antwortet, nicht beendet"; exit 1; }
  echo "Log steht $(( $(date +%s) - $(stat -c %Y $L) )) s, Remote stumm"; powershell -NoProfile -Command "\$c=(Get-CimInstance Win32_Process -Filter 'ProcessId=7460').CommandLine; if(\$c -like '*KroepckeUE.uproject*'){Stop-Process -Id 7460 -Force; 'beendet 7460'}else{'falscher Prozess'}"
fi
cp "$L" ../Saved/Logs/_gpuabsturz_0659.log
sleep 12; bash _lock.sh nimm editor kacheln 25; bash _neustart.sh /Game/Maps/Ring/R_k_344_m172; date +%T
