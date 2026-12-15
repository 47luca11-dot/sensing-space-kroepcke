#!/bin/bash
# Enthüllen als Standbild-Folge (enth_fest). Arg1 = PID, Arg2 = Präfix, Rest = Zeiten
cd "/c/Users/luca/Documents/Sensing Space/Claude Code/output/hannover/unreal/KroepckeUE/Scripts/effekte"
PID=$1; T=${2:-a}; shift 2
fok() { powershell -NoProfile -ExecutionPolicy Bypass -File fokus.ps1 $PID >/dev/null; sleep 0.5; }
./t.sh py 'import spiel.scan as SC
SC.SC["enth_fest"] = 0.0
print("fest")' | head -1
./t.sh taste "N"; sleep 1
i=0
for z in "$@"; do
  ./t.sh py "import spiel.scan as SC
SC.SC['enth_fest'] = $z; SC.SC['boot'] = $z
print('t', $z, SC.SC.get('enth_t'), SC.SC.get('enth_gew'))" | head -1
  sleep 1.5; fok; ./t.sh shot "${T}_enth_$(printf %02d $i)_${z}" | head -1; sleep 2.5; i=$((i+1))
done
./t.sh py 'import spiel.scan as SC
SC.SC["enth_fest"] = None
print("los")' | head -1
sleep 3; ./t.sh taste "N"; sleep 2
echo FERTIG
