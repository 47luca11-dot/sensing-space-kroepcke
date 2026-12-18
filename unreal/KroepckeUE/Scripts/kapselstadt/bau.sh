#!/bin/bash
# Kapselstadt bauen: bau.sh [nurlevel]   nurlevel = nur neu verteilte Instanzen, Meshes und Materialien bleiben
# Vorher bei Bedarf: kit.py (Blender, Module), texturen.py, volumen.py (Bestand abtasten), wachsen.py (Verteilung).
# Nur in /Game/Prolog/Kapselstadt und L_Kapselstadt wird geschrieben. Kein fremder UnrealEditor, >= 12 GB Commit frei.
cd "$(dirname "$0")/../../.." || exit 1
ls KroepckeUE/Saved/_locks/*.lock >/dev/null 2>&1 && { echo "Sperre da"; exit 1; }; tasklist | grep -qi "UnrealEditor" && { echo "Editor laeuft"; exit 1; }
B="$(pwd -W)"; L=KroepckeUE/Saved/kapselstadt_bau.log; F=KroepckeUE/Import/kapselstadt/nurlevel.flag; rm -f "$F" Prolog_Bau/Saved/prolog_bau_log.txt; [ "$1" = "nurlevel" ] && touch "$F"
printf '%s' '../kapselstadt/ue_kapselstadt.py' > Prolog_Bau/Saved/prolog_skript.txt; echo "PID Kapselstadt-Bau" > KroepckeUE/Saved/_locks/kapselstadt_bau.lock
powershell -NoProfile -ExecutionPolicy Bypass -Command "\$env:UE_PYTHONPATH='$B/Prolog_Bau/Scripts'; \$p=Start-Process -FilePath 'C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor.exe' -ArgumentList '\"$B/Prolog_Bau/Prolog_Bau.uproject\" -ExecCmds=\"py prolog_bau.py\" -unattended -nosplash -NoSound -log=Prolog_Bau.log' -PassThru; if(-not \$p.WaitForExit(1500000)){ 'ABBRUCH nach 25 min'; \$p.Kill() }"
rm -f KroepckeUE/Saved/_locks/kapselstadt_bau.lock "$F"; cp Prolog_Bau/Saved/prolog_bau_log.txt "$L"; tail -${2:-70} "$L"
grep -q "KAPSELSTADT gespeichert True" "$L" || { echo "BAU FEHLGESCHLAGEN, nichts kopiert"; exit 2; }
mkdir -p KroepckeUE/Content/Prolog/Kapselstadt && cp -r Prolog_Bau/Content/Prolog/Kapselstadt/. KroepckeUE/Content/Prolog/Kapselstadt/ && cp Prolog_Bau/Content/Prolog/L_Kapselstadt.umap KroepckeUE/Content/Prolog/ && echo "KOPIERT"
