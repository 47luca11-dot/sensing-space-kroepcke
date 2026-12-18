#!/bin/bash
# sektionen_fix.sh <Kachel_.../w3/..._nah_w3 | lack> ...   Commandlet je Mesh, bricht ab, wenn der Prozess ueber 24 GB waechst.
cd "$(dirname "$0")/../../.."; P="$(pwd -W)"; export MSYS_NO_PATHCONV=1
for a in "$@"; do
  s=sektionen_fix.py; [ "$a" = lack ] && s=lack.py; export SF_MESH="$a"
  powershell -NoProfile -Command "\$p=Start-Process -FilePath 'C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor-Cmd.exe' -ArgumentList '\"$P/KroepckeUE.uproject\" -run=pythonscript -script=\"$P/Scripts/korrekturen/laternen_uhr/$s\" -unattended -nosplash -NoSound -nullrhi -ini:Engine:[/Script/Engine.RendererSettings]:r.GenerateMeshDistanceFields=False LOG=LaternenFix.log' -PassThru -WindowStyle Hidden; \$mx=0; while(-not \$p.WaitForExit(2000)){ \$p.Refresh(); \$g=\$p.PagedMemorySize64/1GB; if(\$g -gt \$mx){\$mx=\$g}; if(\$g -gt 24){ \$p.Kill(); 'ABBRUCH Speicher' } }; '$a Spitze {0:n1} GB' -f \$mx"
  grep -aE "SF |LogPython: Error|Fatal" Saved/Logs/LaternenFix.log | cut -c1-420
done
