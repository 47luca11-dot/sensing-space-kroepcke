#!/bin/bash
# Import in Portionen unter der Editor-Sperre; gibt die Sperre zwischen den Portionen frei. Nur wenn der Kröpcke-Editor unter 26 GB privat liegt (Nachtregel).
cd "$(dirname "$0")/.."; L=../Saved/Sound/import_log.txt; : > $L
ok(){ powershell -NoProfile -Command "\$p = Get-Process UnrealEditor -EA SilentlyContinue | Where-Object MainWindowTitle -like 'KroepckeUE*' | Select-Object -First 1; if (\$p -and \$p.PrivateMemorySize64 -lt 26GB) { exit 0 } else { exit 1 }"; }
n=0
while [ "$(date +%H%M)" -lt 0855 ]; do
  ok || { n=$((n+1)); [ $((n%10)) = 1 ] && echo "$(date +%H:%M) Editor über 26 GB oder zu, warte" >> $L; sleep 45; continue; }
  bash _lock.sh nimm editor sound 10 20 >> $L 2>&1 || continue
  ok || { bash _lock.sh frei editor sound >> $L; continue; }
  [ -f ../Saved/Sound/_assets_ok ] || { python sound/lauf.py sound/ue_assets.py >> $L 2>&1 && touch ../Saved/Sound/_assets_ok; }
  python sound/lauf.py sound/ue_import.py "import builtins; builtins._klang_je=70" > ../Saved/Sound/_imp.txt 2>&1; tail -5 ../Saved/Sound/_imp.txt >> $L
  bash _lock.sh frei editor sound >> $L
  grep -q "offen 0" ../Saved/Sound/_imp.txt && { echo FERTIG >> $L; break; }; sleep 25
done
tail -40 $L
