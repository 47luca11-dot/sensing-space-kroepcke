#!/bin/bash
# eigenes Testspiel Werbung: start | ende | py <code> | shot <name>
P="$(cd "$(dirname "$0")/../../.." && pwd -W)"; S="$P/Saved/WerbungTest"; mkdir -p "$S"; LK="$P/Saved/_locks/werbung_test.lock"; export PYTHONIOENCODING=utf-8
pid(){ grep -ao "PID [0-9]*" "$LK" | head -1 | cut -d' ' -f2; }
py(){ printf '%s\n' "import unreal, spiel.kern as K, spiel.werbung as w
S = K.S" "$1" > "$S/_t.txt"; python "$P/Scripts/ue_run_pid.py" $(pid) "$S/_t.txt"; }
case "$1" in
 start) for i in $(seq 1 ${2:-110}); do ls "$P"/Saved/_locks/*.lock >/dev/null 2>&1 || tasklist | grep -qi "UnrealEditor.exe" || { frei=1; break; }; sleep 5; done; [ -n "$frei" ] || { echo "belegt:"; cat "$P"/Saved/_locks/*.lock; exit 1; }
  echo "PID 0 Werbescreens NOON-Test (startet)" > "$LK"
  G=$(powershell -NoProfile -Command "[math]::Floor((Get-CimInstance Win32_OperatingSystem).FreeVirtualMemory/1MB)" | tr -d '\r'); [ "$G" -lt 25 ] && { echo "nur $G GB frei"; rm -f "$LK"; exit 1; }
  I=$(powershell -NoProfile -Command "\$p=Start-Process -FilePath 'C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor.exe' -ArgumentList '\"$P/KroepckeUE.uproject\" /Game/Maps/Kroepcke -game -windowed -ResX=1920 -ResY=1080 -nosplash LOG=SpielWerbung.log' -PassThru; \$p.Id" | tr -d '\r')
  echo "PID $I Werbescreens NOON-Test" > "$LK"; echo "gestartet $I, $G GB frei" ;;
 ende) I=$(pid); powershell -NoProfile -Command "\$c=(Get-CimInstance Win32_Process -Filter 'ProcessId=$I').CommandLine; if(\$c -like '*SpielWerbung*'){Stop-Process -Id $I -Force; 'beendet $I'}"; rm -f "$LK" ;;
 py) py "$2" ;;
 shot) powershell -NoProfile -ExecutionPolicy Bypass -File "$P/Scripts/prolog/test/fokus.ps1" $(pid) >/dev/null; sleep 1; rm -f "$S/$2.png"; py "unreal.SystemLibrary.execute_console_command(S['welt'], 'HighResShot 1 filename=\"$S/$2.png\"')" | tail -1; for i in $(seq 1 30); do [ -s "$S/$2.png" ] && break; sleep 1; done; ls -la "$S/$2.png" ;;
esac
