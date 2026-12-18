#!/bin/bash
# Probefotos der Kapselstadt im Mini-Projekt (>= 12 GB Commit frei, kein fremder UnrealEditor), siehe foto.py
cd "$(dirname "$0")/../../.." || exit 1; B="$(pwd -W)"; LK=KroepckeUE/Saved/_locks/kapselstadt_foto.lock
ls KroepckeUE/Saved/_locks/*.lock >/dev/null 2>&1 && { echo "Sperre da"; exit 1; }; tasklist | grep -qi "UnrealEditor" && { echo "Editor laeuft"; exit 1; }
echo "PID Kapselstadt-Foto" > "$LK"; rm -f KroepckeUE/Import/kapselstadt/vorschau/ue_*
cp KroepckeUE/Scripts/kapselstadt/foto.py Prolog_Bau/Scripts/kapselstadt_foto.py
powershell -NoProfile -ExecutionPolicy Bypass -Command "\$env:UE_PYTHONPATH='$B/Prolog_Bau/Scripts'; \$p=Start-Process -FilePath 'C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor.exe' -ArgumentList '\"$B/Prolog_Bau/Prolog_Bau.uproject\" -ExecCmds=\"py kapselstadt_foto.py\" -unattended -nosplash -NoSound -log=Prolog_Bau.log' -PassThru; if(-not \$p.WaitForExit(560000)){ 'ABBRUCH'; \$p.Kill() }"
rm -f "$LK" Prolog_Bau/Scripts/kapselstadt_foto.py; ls -la KroepckeUE/Import/kapselstadt/vorschau/ue_*; grep -i "LogPython.*Error\|Failed to compile\|FOTOS FERTIG" Prolog_Bau/Saved/Logs/Prolog_Bau.log | head -20
