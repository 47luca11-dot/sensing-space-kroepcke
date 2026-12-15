#!/bin/bash
# gs2_einsetzen.sh: wartet, bis KEIN KroepckeUE-Editor läuft, und verschiebt dann die fertigen GS2-Assets (Saved/_gs2_bereit) nach Content/Figuren/_Splat/GS2. Beendet nichts.
cd "$(dirname "$0")/.."; Z=Content/Figuren/_Splat/GS2
for i in $(seq 1 1400); do
  n=$(powershell -NoProfile -Command "@(Get-CimInstance Win32_Process -Filter \"Name='UnrealEditor.exe' or Name='UnrealEditor-Cmd.exe'\" | ? { \$_.CommandLine -like '*KroepckeUE.uproject*' }).Count" | tr -d '\r')
  if [ "$n" = "0" ]; then [ -d $Z ] && mv $Z Saved/_gs2_alt_$(date +%H%M%S); mv Saved/_gs2_bereit $Z && echo "eingesetzt $(date +%H:%M:%S)"; ls $Z | wc -l; exit 0; fi
  sleep 4
done; echo "kein Fenster gefunden"; exit 1
