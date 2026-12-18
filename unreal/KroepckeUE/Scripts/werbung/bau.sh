#!/bin/bash
# Medienfassaden bauen (16.12.2026): wartet, bis kein UnrealEditor läuft, keine Sperre liegt und >= 20 GB Commit frei sind,
# setzt dann Saved/_locks/werbung_bau.lock und baut in einem eigenen Editor. Aufruf: bau.sh [max_minuten=240]. Log: Saved/werbung_bau.log
P="$(cd "$(dirname "$0")/../.." && pwd -W)"; LK="$P/Saved/_locks/werbung_bau.lock"; t0=$(date +%s)
frei() { tasklist | grep -qi "UnrealEditor" && return 1; ls "$P"/Saved/_locks/*.lock >/dev/null 2>&1 && return 1
  G=$(powershell -NoProfile -Command "[math]::Floor((Get-CimInstance Win32_OperatingSystem).FreeVirtualMemory/1MB)" | tr -d '\r'); [ "${G:-0}" -ge 20 ]; }
while ! { frei && sleep 20 && frei; }; do
  [ $(( ($(date +%s) - t0) / 60 )) -ge "${1:-240}" ] && { echo "ABBRUCH: Unreal blieb belegt"; exit 2; }; sleep 30
done
[ -f "$P/Import/werbung/werbung_plan.json" ] || { echo "Import/werbung/werbung_plan.json fehlt"; exit 1; }
echo "PID $$ Medienfassaden-Bau $(date '+%F %T')" > "$LK"; rm -f "$P/Saved/werbung_bau.log"
powershell -NoProfile -ExecutionPolicy Bypass -Command "\$env:UE_PYTHONPATH='$P/Scripts/werbung'; \$p=Start-Process -FilePath 'C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor.exe' -ArgumentList '\"$P/KroepckeUE.uproject\" -ExecCmds=\"py bau_start.py\" -unattended -nosplash -NoSound -log=WerbungBau.log' -PassThru; if(-not \$p.WaitForExit(1200000)){ 'ABBRUCH nach 20 min'; \$p.Kill() }"   # Pfad über UE_PYTHONPATH: ExecCmds verträgt keine Leerzeichen/inneren Anführungszeichen
rm -f "$LK"; cat "$P/Saved/werbung_bau.log" || echo "kein Bau-Log, siehe Saved/Logs/WerbungBau.log"
