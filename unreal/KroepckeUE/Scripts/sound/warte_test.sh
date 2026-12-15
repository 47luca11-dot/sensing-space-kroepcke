#!/bin/bash
# Wartet, bis die Karte Kroepcke im Editor offen und die Sperre frei ist, und fährt dann sound/pie_test.py. $1 = Vorspann für pie_test (optional), $2 = Pegelfaktor in stumm.txt während des Laufs
cd "$(dirname "$0")/.."; export PYTHONIOENCODING=utf-8
while [ "$(date +%H%M)" -lt 0900 ]; do
  [ "$(bash _lock.sh wer editor)" = frei ] || { sleep 20; continue; }
  bash _lock.sh nimm editor sound 12 1 > /dev/null || continue
  s=$(timeout 100 python sound/lauf.py sound/_stat.py 2>&1)
  if ! echo "$s" | grep -q "Karte /Game/Maps/Kroepcke.Kroepcke PIE False"; then bash _lock.sh frei editor sound > /dev/null; sleep 150; continue; fi
  date; echo "$s"; [ -n "$2" ] && echo "1796286600 $2" > ../Saved/Sound/stumm.txt
  python sound/lauf.py _spiel_install.py; python sound/lauf.py sound/pie_test.py "${1:-pass}"
  # Editorfenster nach vorn (ohne Fokus rechnet Unreal alles auf Lautstaerke 0, der Mitschnitt waere leer)
  [ -n "$2" ] && { sleep 12; powershell -NoProfile -Command "(New-Object -ComObject WScript.Shell).AppActivate((Get-Process UnrealEditor | Where-Object MainWindowTitle -like 'KroepckeUE*' | Select-Object -First 1).Id)"; }
  timeout 420 bash -c 'until [ -f ../Saved/Sound/pie_log.json ]; do sleep 5; done'; sleep 4; echo "1796286600 0" > ../Saved/Sound/stumm.txt
  python sound/lauf.py sound/_stat.py; bash _lock.sh frei editor sound; date; exit 0
done
echo "Zeit abgelaufen, kein Fenster"
