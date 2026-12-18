#!/bin/bash
# Alten Kiosk-Einsatz aus der Karte nehmen. Wartet, bis kein Unreal laeuft, keine fremde Sperre liegt und >= 20 GB Commit frei sind (hoechstens 4 h).
cd "$(dirname "$0")/../../.."; P="$(pwd -W)"; LK=Saved/_locks/arkade.lock
frei() { [ -z "$(ls Saved/_locks | grep -v "^arkade.lock$")" ] || return 1; tasklist | grep -qi UnrealEditor && return 1
  G=$(powershell -NoProfile -Command "[math]::Floor((Get-CimInstance Win32_OperatingSystem).FreeVirtualMemory/1MB)" | tr -d "\r"); [ "${G:-0}" -ge 20 ]; }
n=0; while ! { frei && sleep 10 && frei; }; do n=$((n+1)); [ $n -gt 480 ] && { echo "NIE FREI"; exit 2; }; sleep 20; done
echo "PID $$ Alt-Kiosk aus Karte $(date '+%F %T')" > $LK; [ -n "$HALTEN" ] || trap 'rm -f Saved/_locks/arkade.lock' EXIT
powershell -NoProfile -ExecutionPolicy Bypass -Command "\$env:UE_PYTHONPATH='$P/Scripts/korrekturen/europahaus_detail'; \$p=Start-Process -FilePath 'C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor.exe' -ArgumentList '\"$P/KroepckeUE.uproject\" /Game/Maps/Kroepcke -ExecCmds=\"py ue_altkiosk_weg.py\" -unattended -nosplash -NoSound -log=Altkiosk.log' -PassThru; if(-not \$p.WaitForExit(1200000)){ 'ABBRUCH nach 20 min'; \$p.Kill() }"
date +%H:%M; cat Saved/altkiosk_weg.log; ls -la --time-style=long-iso Content/Maps/Kroepcke.umap
