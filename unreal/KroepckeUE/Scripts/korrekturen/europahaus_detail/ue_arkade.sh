#!/bin/bash
# Wartet, bis kein Unreal laeuft und keine fremde Sperre da ist, importiert dann die Arkaden-Meshes als Commandlet und stellt Materialien/Texturen der Kacheln wieder her.
cd "$(dirname "$0")/../../.."; P="$(pwd -W)"; B=Saved/sicherung/2026-12-16_vor_arkade/Content; LK=Saved/_locks/arkade.lock; export MSYS_NO_PATHCONV=1
belegt() { [ -n "$(ls Saved/_locks | grep -v '^arkade.lock$')" ] && return 0; [ "$(powershell -NoProfile -Command "@(Get-Process UnrealEditor,UnrealEditor-Cmd -ErrorAction SilentlyContinue).Count")" != "0" ]; }
for i in $(seq 1 ${RUNDEN:-340}); do belegt || { echo "arkade $(date +%H:%M) Import Europa-Haus-Arkade" > $LK; sleep 3; belegt || break; rm -f $LK; }; sleep 20; done
[ -f $LK ] || { echo "NIE FREI"; exit 3; }
[ -n "$HALTEN" ] || trap 'rm -f Saved/_locks/arkade.lock' EXIT      # HALTEN=1: Sperre bleibt fuer die anschliessende Pruefung
echo "start $(date +%H:%M)"
timeout 1500 "/c/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor-Cmd.exe" "$P/KroepckeUE.uproject" -run=pythonscript -script="$P/Scripts/korrekturen/europahaus_detail/ue_arkade_import.py" -unattended -nosplash -NoSound LOG=Arkade.log > /dev/null 2>&1
echo "Rueckgabe $?"; grep -E "ARK |LogPython: Error|Fatal" Saved/Logs/Arkade.log | cut -c1-420
# nur die StaticMeshes sollen sich aendern: Materialien und Texturen aus der Sicherung zurueck
for p in Kachel_kroepcke/b0 Kachel_kroepcke/p0 Unterlage/kroepcke Fuellboden/fuellboden_kroepcke Korrekturen/europahaus_georgstr26; do
  (cd "$B/$p" && find . -type f -not -path "*/StaticMeshes/*") | while read f; do cmp -s "$B/$p/$f" "Content/Kroepcke/$p/$f" || { cp -p "$B/$p/$f" "Content/Kroepcke/$p/$f"; echo "zurueck $p/$f"; }; done; done
echo "ende $(date +%H:%M)"
