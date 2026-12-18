#!/bin/bash
# Europa-Haus in Unreal einbauen: sichern, GLBs einsetzen, eigenen Editor starten, A/B, Bilder, Editor beenden, Sperre loeschen.
# Nur starten, wenn kein anderer Editor laeuft und keine fremde Sperre existiert (prueft das Skript selbst noch einmal).
cd "$(dirname "$0")"; H="$(pwd -W)"; S="$H/../.."; P="$S/.."; K="$P/Import/korrekturen"; LK="$P/Saved/_locks/europahaus.lock"; export MSYS_NO_PATHCONV=1
ue() { ( cd "$S" && timeout ${2:-300} uv run --no-project --python 3.11 python ue_run.py "$1" 2>&1 | grep -E "EH |OK$|FEHLER|Error|kein Editor" | tail -${3:-8} ); }
[ -n "$(ls "$P/Saved/_locks" | grep -v '^europahaus.lock$')" ] && { echo "fremde Sperre"; exit 1; }
[ "$(powershell -NoProfile -Command "@(Get-Process UnrealEditor -ErrorAction SilentlyContinue).Count")" != "0" ] && { echo "fremder Editor laeuft"; exit 1; }
echo "europahaus-agent $(date +%H:%M) Einbau Europa-Haus (Editor folgt)" > "$LK"
mkdir -p "$P/Saved/Backup_europahaus" "$K/_werk"
[ -f "$P/Saved/Backup_europahaus/Kroepcke_vor_europahaus.umap" ] || cp "$P/Content/Maps/Kroepcke.umap" "$P/Saved/Backup_europahaus/Kroepcke_vor_europahaus.umap"
[ -f "$K/_werk/europahaus_georgstr26_alt_0212.glb" ] || cp "$K/europahaus_georgstr26.glb" "$K/_werk/europahaus_georgstr26_alt_0212.glb"
cp "$K/europahaus_detail/europahaus_georgstr26.glb" "$K/europahaus_georgstr26.glb"; cp "$K/europahaus_detail/karmarschstr4_eg_detail.glb" "$K/karmarschstr4_eg_detail.glb"
python - "$K/ersetzen.json" "$S/korrekturen/extra_ersetzen.json" <<'PY'
import json, sys
E = {"glb": "karmarschstr4_eg_detail.glb", "beschreibung": "Karmarschstr. 4 Erdgeschoss-Zusatz: LAURA-Schrift (deckt zero ab), Plakatfenster Corona-Testzentrum (korrekturen/europahaus_detail/bau_europahaus.py). Nur dazuladen.", "nur_einsetzen": True, "y_bereich": None}
a = json.load(open(sys.argv[1], encoding="utf-8"))
if not any(e.get("glb") == E["glb"] for e in a["eintraege"]): a["eintraege"].append(E); json.dump(a, open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False)
b = json.load(open(sys.argv[2], encoding="utf-8"))
if not any(e.get("glb") == E["glb"] for e in b): b.append(E); json.dump(b, open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
PY
UP="$(cygpath -w "$P/KroepckeUE.uproject")"
"/c/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor.exe" "$UP" -nosplash > /dev/null 2>&1 &
sleep 20; PID=$(powershell -NoProfile -Command "(Get-Process UnrealEditor -ErrorAction SilentlyContinue | Select-Object -First 1).Id"); echo "PID $PID europahaus-agent: Einbau Europa-Haus $(date +%H:%M)" > "$LK"; echo "Editor PID $PID"
echo "print('EH bereit')" > "$H/_eh_ping.py"
for i in $(seq 1 90); do sleep 10; R=$(ue korrekturen/europahaus_detail/_eh_ping.py 150 2 | grep "EH bereit"); [ -n "$R" ] && break; done
[ -n "$R" ] || { echo "Editor nicht bereit"; exit 2; }
echo "bereit nach $((i*10)) s"; sleep 45
ue korrekturen/europahaus_detail/ue_a_import.py 900; sleep 60
ue korrekturen/europahaus_detail/ue_b_setzen.py 600 12; sleep 30
bild() { { echo "NAME='$1'; ORT=$2; ZIEL=$3; HFOV=$4"; cat "$H/ue_c_bild.py"; } > "$H/_eh_bild.py"; rm -f "$P/Saved/Kroepcke_Shots/eh_$1.exr"; ue korrekturen/europahaus_detail/_eh_bild.py 120 2
  for j in $(seq 1 90); do [ -s "$P/Saved/Kroepcke_Shots/eh_$1.exr" ] && break; sleep 2; done; sleep 3
  ( cd "$S" && uv run --no-project --python 3.11 --with numpy,pillow,openexr python tonemap.py "$P/Saved/Kroepcke_Shots/eh_$1.exr" "$K/europahaus_detail/vergleich/ue_$1.png" ${EV:-0} 2>&1 | tail -1 ); rm -f "$P/Saved/Kroepcke_Shots/eh_$1.exr"; }
bild ref1 "(2.6,-11.3,2.4)" "(7.6,0.0,3.4)" 90
bild ref2 "(9.5,-25.0,2.5)" "(8.6,0.0,4.6)" 74
bild ref5 "(45.0,-24.0,1.7)" "(14.0,2.0,9.0)" 74
bild kiosk "(2.9,-4.3,1.7)" "(2.9,3.7,1.9)" 62
bild arkade "(1.6,2.2,1.7)" "(14.0,2.4,1.9)" 75
echo "BILDER FERTIG"
