#!/bin/bash
# Punktwolken-Sturm: Assets in GS_Test bauen und ins Spiel kopieren. Vorher: eigenes Testspiel zu, kein anderer GS_Test-Lauf.
# ton: Störgeräusch neu errechnen. kopieren: nur kopieren (nach einem Bau).
G="/c/Users/luca/Documents/Sensing Space/Claude Code/output/hannover/unreal"
[ "$1" = "ton" ] && python "$G/KroepckeUE/Scripts/schnee/stoer_ton.py" "C:/Users/luca/Documents/Sensing Space/Claude Code/output/hannover/unreal/KroepckeUE/Import/datensturm/S_Datenstoerung.wav"
if [ "$1" != "kopieren" ]; then
  A=$(powershell -NoProfile -ExecutionPolicy Bypass -File "$G/GS_Test/gs2_lauf_schnee.ps1" datensturm_bau.py 12 3 1.0); echo "$A" | head -3
  echo "$A" | grep -q "NICHT gestartet\|ABBRUCH" && { echo "Bau nicht gelaufen"; exit 1; }
  grep -q "FEHLER" "$G/GS_Test/Saved/gs2_log.txt" && { echo "Bau fehlgeschlagen"; exit 1; }
fi
# Versionsordner wie VER in datensturm_bau.py / spiel/datensturm.py
V=$(sed -n 's/^VER = "\(.*\)".*/\1/p' "$G/GS_Test/Scripts/datensturm_bau.py"); [ -n "$V" ] || { echo "VER fehlt"; exit 1; }
mkdir -p "$G/KroepckeUE/Content/Spiel/Datensturm/$V" "$G/KroepckeUE/Content/Figuren/_Splat/GS2S/$V"
cp "$G/GS_Test/Content/Spiel/Datensturm/$V/"*.uasset "$G/KroepckeUE/Content/Spiel/Datensturm/$V/" && cp "$G/GS_Test/Content/Figuren/_Splat/GS2S/$V/"*.uasset "$G/KroepckeUE/Content/Figuren/_Splat/GS2S/$V/" && echo "kopiert $V"
