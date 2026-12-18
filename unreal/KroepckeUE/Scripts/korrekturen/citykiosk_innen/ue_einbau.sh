#!/bin/bash
# City-Kiosk-Innenausbau in Unreal einbauen. Wartet (alle 4 min), bis keine fremde Sperre, kein fremder Editor und >= 25 GB freie
# Zusage da sind; setzt Saved/_locks/kiosk_innen.lock, startet einen eigenen Editor, A (Import), B (setzen + speichern), Bilder, beendet den Editor.
cd "$(dirname "$0")"; H="$(pwd -W)"; S="$H/../.."; P="$S/.."; K="$P/Import/korrekturen"; LK="$P/Saved/_locks/kiosk_innen.lock"; LOG="$H/_einbau.log"; export MSYS_NO_PATHCONV=1
exec > >(tee -a "$LOG") 2>&1
echo "=== $(date '+%d.%m. %H:%M') Start Warteschleife"
ue() { ( cd "$S" && timeout ${2:-300} uv run --no-project --python 3.11 python ue_run.py "$1" 2>&1 | grep -E "KI |OK$|FEHLER|Error|kein Editor" | tail -${3:-8} ); }
frei() {
  [ -n "$(ls "$P/Saved/_locks" 2>/dev/null | grep -v '^kiosk_innen.lock$')" ] && { echo "$(date +%H:%M) fremde Sperre: $(ls "$P/Saved/_locks" | tr '\n' ' ')"; return 1; }
  [ "$(powershell -NoProfile -Command "@(Get-Process UnrealEditor,UnrealEditor-Cmd -ErrorAction SilentlyContinue).Count")" != "0" ] && { echo "$(date +%H:%M) fremder Editor laeuft"; return 1; }
  G=$(powershell -NoProfile -Command "[math]::Floor((Get-CimInstance Win32_OperatingSystem).FreeVirtualMemory/1MB)"); [ "$G" -lt 25 ] && { echo "$(date +%H:%M) freie Zusage nur $G GB"; return 1; }
  return 0; }
eh_fertig() { M="$K/_werk/_ue_europahaus_georgstr26.txt"; [ -f "$M" ] && python -c "import sys,os; sys.exit(0 if float(open(sys.argv[1]).read() or 0) >= os.path.getmtime(sys.argv[2]) - 1 else 1)" "$(cygpath -w "$M")" "$(cygpath -w "$K/europahaus_georgstr26.glb")"; }
OK=0; VOR=0
for i in $(seq 1 ${MAXRUNDEN:-60}); do
  if frei; then
    if eh_fertig || [ $VOR -ge 8 ]; then OK=1; break; fi          # Europa-Haus-Agent hat Vortritt: bis zu 8 freie Runden abwarten
    VOR=$((VOR+1)); echo "$(date +%H:%M) frei, aber Europa-Haus noch nicht eingebaut - lasse Vortritt ($VOR/8)"
  fi
  sleep 240
done
[ $OK = 1 ] || { echo "ABBRUCH: nie frei geworden"; exit 3; }
echo "kiosk-innen-agent $(date +%H:%M) Einbau City-Kiosk innen (Editor folgt)" > "$LK"
sleep 5; frei || { echo "doch belegt"; rm -f "$LK"; exit 4; }
PID=""
ende() { [ -n "$PID" ] && powershell -NoProfile -Command "\$c=(Get-CimInstance Win32_Process -Filter 'ProcessId=$PID').CommandLine; if(\$c -like '*KroepckeUE.uproject*'){Stop-Process -Id $PID -Force; 'Editor $PID beendet'}"; rm -f "$LK" "$H/_ki_bild.py" "$H/_ki_ping.py" "$H/_ki_ende.py"; rm -rf "$K/citykiosk_innen/_tmp"; echo "=== $(date +%H:%M) Ende, Sperre geloescht"; }
trap ende EXIT
mkdir -p "$P/Saved/Backup_kiosk_innen" "$K/_werk" "$K/citykiosk_innen/_tmp"
cp "$P/Content/Maps/Kroepcke.umap" "$P/Saved/Backup_kiosk_innen/Kroepcke_vor_kiosk_innen.umap"
# Vorschau-Huelle (Europa-Haus ohne Kiosk-Platzhalter) nur fuer die Bilder
"/c/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b --factory-startup -P "$H/vorschau_huelle.py" -- "$K/citykiosk_innen/_tmp/ki_vorschau_eh.glb" 2>&1 | grep VORSCHAU
# Eintrag in ersetzen.json / extra_ersetzen.json (nur dazuladen)
python - "$K/ersetzen.json" "$S/korrekturen/extra_ersetzen.json" <<'PY'
import json, sys
E = {"glb": "citykiosk_innen.glb", "beschreibung": "City-Kiosk (Europa-Haus, Georgstr. 26) INNENAUSBAU: Kuehlschrankreihe, Zigarettenwand, Theke mit Kasse, Regale, Waren, Decke/Boden (korrekturen/citykiosk_innen/bau_kiosk_innen.py). Nur dazuladen; Lichter + Nanite setzt korrekturen/citykiosk_innen/ue_b_setzen.py.", "nur_einsetzen": True, "y_bereich": None}
a = json.load(open(sys.argv[1], encoding="utf-8"))
if not any(e.get("glb") == E["glb"] for e in a["eintraege"]): a["eintraege"].append(E); json.dump(a, open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False)
b = json.load(open(sys.argv[2], encoding="utf-8"))
if not any(e.get("glb") == E["glb"] for e in b): b.append(E); json.dump(b, open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("ersetzen.json ok")
PY
UP="$(cygpath -w "$P/KroepckeUE.uproject")"
"/c/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor.exe" "$UP" -nosplash > /dev/null 2>&1 &
sleep 25; PID=$(powershell -NoProfile -Command "(Get-Process UnrealEditor -ErrorAction SilentlyContinue | Select-Object -First 1).Id"); echo "PID $PID kiosk-innen-agent: Einbau City-Kiosk innen $(date +%H:%M)" > "$LK"; echo "Editor PID $PID"
echo "print('KI bereit')" > "$H/_ki_ping.py"; R=""
for i in $(seq 1 90); do sleep 10; R=$(ue korrekturen/citykiosk_innen/_ki_ping.py 60 2 | grep "KI bereit"); [ -n "$R" ] && break; done
[ -n "$R" ] || { echo "Editor nicht bereit"; exit 2; }
echo "bereit nach $((i*10)) s"; sleep 45
ue korrekturen/citykiosk_innen/ue_a_import.py 900; sleep 75
ue korrekturen/citykiosk_innen/ue_b_setzen.py 600 14 | tee "$H/_b.txt"; grep -q "KI gesetzt" "$H/_b.txt" || { echo "B fehlgeschlagen - keine Bilder"; rm -f "$H/_b.txt"; exit 5; }; rm -f "$H/_b.txt"; sleep 40
bild() {  # name kamera vorschau ev
  python - "$K/citykiosk_innen_info.json" "$2" "$1" "$3" > "$H/_ki_bild.py" <<'PY'
import json, sys
k = json.load(open(sys.argv[1], encoding="utf-8"))["kameras"][sys.argv[2]]
print("NAME=%r; ORT=%r; ZIEL=%r; HFOV=%r; B=%r; H=%r; VORSCHAU=%s" % (sys.argv[3], tuple(k["ort_ue"]), tuple(k["ziel_ue"]), k["hfov"], k["b"], k["h"], sys.argv[4]))
PY
  cat "$H/ue_c_bild.py" >> "$H/_ki_bild.py"; rm -f "$P/Saved/Kroepcke_Shots/ki_$1.exr"; ue korrekturen/citykiosk_innen/_ki_bild.py 120 3
  for j in $(seq 1 90); do [ -s "$P/Saved/Kroepcke_Shots/ki_$1.exr" ] && break; sleep 2; done; sleep 4
  ( cd "$S" && uv run --no-project --python 3.11 --with numpy,pillow,openexr python tonemap.py "$P/Saved/Kroepcke_Shots/ki_$1.exr" "$K/citykiosk_innen/vergleich/ue_$1.png" ${4:-0} 2>&1 | tail -1 ); rm -f "$P/Saved/Kroepcke_Shots/ki_$1.exr"; }
for n in front kuehl theke innen regal; do bild $n $n True 0; done
bild ist_front front False 0; bild ist_theke theke False 0
echo "BILDER FERTIG"
{ echo "BEENDEN = True"; cat "$H/ue_e_ende.py"; } > "$H/_ki_ende.py"; ue korrekturen/citykiosk_innen/_ki_ende.py 120 4
for j in $(seq 1 30); do sleep 4; [ "$(powershell -NoProfile -Command "@(Get-Process -Id $PID -ErrorAction SilentlyContinue).Count")" = "0" ] && { PID=""; break; }; done
echo "FERTIG"
