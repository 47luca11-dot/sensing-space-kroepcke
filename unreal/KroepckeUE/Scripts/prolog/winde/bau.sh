#!/bin/bash
# Seilwinde bauen: bau.sh [max_minuten]  wartet auf freies Unreal, importiert in Prolog_Bau, kopiert nach KroepckeUE/Content/Prolog/Winde, danach offene Stimmen.
# Vorher: blender -b --factory-startup -P winde.py -- --render
cd "$(dirname "$0")/../../../.." || exit 1; B="$(pwd -W)"; LK=KroepckeUE/Saved/_locks/winde_bau.lock; t0=$(date +%s)
while tasklist | grep -qi "UnrealEditor" || ls KroepckeUE/Saved/_locks/*.lock >/dev/null 2>&1; do [ $(( ($(date +%s)-t0)/60 )) -ge "${1:-240}" ] && { echo "ABBRUCH: Unreal belegt"; exit 2; }; sleep 3; done
echo "PID $$ Winde-Bau + Stimmen-Import (kurz)" > "$LK"; trap 'rm -f "$LK"' EXIT; rm -f Prolog_Bau/Saved/prolog_bau_log.txt; printf '%s' 'winde/ue_winde.py' > Prolog_Bau/Saved/prolog_skript.txt
powershell -NoProfile -ExecutionPolicy Bypass -Command "\$env:UE_PYTHONPATH='$B/Prolog_Bau/Scripts'; \$p=Start-Process -FilePath 'C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor.exe' -ArgumentList '\"$B/Prolog_Bau/Prolog_Bau.uproject\" -ExecCmds=\"py prolog_bau.py\" -unattended -nosplash -NoSound -log=Prolog_Bau.log' -PassThru; if(-not \$p.WaitForExit(600000)){ 'ABBRUCH nach 10 min'; \$p.Kill() }"
cat Prolog_Bau/Saved/prolog_bau_log.txt; grep -q "WINDE gespeichert 4 von 4" Prolog_Bau/Saved/prolog_bau_log.txt || { echo "BAU FEHLGESCHLAGEN"; exit 3; }
mkdir -p KroepckeUE/Content/Prolog/Winde && cp Prolog_Bau/Content/Prolog/Winde/*.uasset KroepckeUE/Content/Prolog/Winde/ && echo KOPIERT
"C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor-Cmd.exe" "$B/KroepckeUE/KroepckeUE.uproject" -run=pythonscript -script="$B/KroepckeUE/Scripts/prolog/ue_stimmen_import.py" -unattended -nullrhi -nosplash -nop4 2>&1 | grep -a -i "Stimmen importiert\|FEHLT\|NICHT IMPORTIERT" | tail -8
