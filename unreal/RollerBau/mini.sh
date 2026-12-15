#!/bin/bash
# mini.sh start | stop | <datei.py> [max_s]   (eigener Editor, nur dieses Projekt)
A1="$(realpath "$1" 2>/dev/null)"; cd "$(dirname "$0")"; W="$(pwd -W)"; mkdir -p Saved/cmd
UE="C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor.exe"
case "$1" in
 start) rm -f Saved/cmd/*; powershell -NoProfile -Command "(Start-Process -FilePath '$UE' -ArgumentList '\"$W/RollerBau.uproject\" -ExecCmds=\"py $W/Scripts/horcher.py\" -unattended -nosplash -NoSound -log=RollerBau.log ${2}' -PassThru).Id" | tr -d '\r' > Saved/pid.txt; echo "PID $(cat Saved/pid.txt)"
  for i in $(seq 1 ${3:-110}); do [ -f Saved/cmd/bereit.txt ] && { echo bereit; exit 0; }; sleep 1; done; echo "noch nicht bereit";;
 stop) powershell -NoProfile -Command "Stop-Process -Id $(cat Saved/pid.txt) -Force";;
 *) n=c$(date +%s%N); cp "$A1" Saved/cmd/$n.neu; mv Saved/cmd/$n.neu Saved/cmd/$n.py
  for i in $(seq 1 $(( ${2:-110}*2 ))); do [ -f Saved/cmd/$n.log ] && { cat Saved/cmd/$n.log; echo; exit 0; }; sleep .5; done; echo "ZEIT UM $n";;
esac
