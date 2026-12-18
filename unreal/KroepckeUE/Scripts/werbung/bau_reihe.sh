#!/bin/bash
# Werbescreens-Bau nach Saved/DEMO_REIHENFOLGE.txt (17.12.2026): wartet, bis alle Zeilen vor SCREENS (auch ENDTEST, BILDER) FERTIG oder
# ABGEBROCHEN sind, sichert Content/Werbung, setzt die eigene Zeile auf LAEUFT und ruft bau.sh. Keine Uhrzeitgrenze.
# ERST NACH DER DEMO STARTEN: es öffnet sich ein Unreal-Editor, der den Rechner minutenlang auslastet.
cd "$(dirname "$0")/../.." || exit 1; R=Saved/DEMO_REIHENFOLGE.txt
dran() { [ -f "$R" ] && awk '$2=="SCREENS"{ok=($0 ~ /OFFEN[ \r]*$/)&&!vor; da=1; exit} /^[0-9]+ /{if($0 !~ /FERTIG [0-9]|ABGEBROCHEN/) vor=1} END{exit !(da&&ok)}' "$R"; }
[ "$1" = "pruefen" ] && { dran && echo "dran" || echo "noch nicht dran"; exit 0; }
until dran; do sleep 60; done
B="Saved/werbung_sicherung_$(date +%d%m_%H%M)"; mkdir -p "$B" && cp -rp Content/Werbung Import/werbung/werbung_platz.json "$B"/ || { echo "Sicherung fehlgeschlagen, nicht gebaut"; exit 4; }
sed -i "/^[0-9]* SCREENS /s/OFFEN\([ \r]*\)\$/LAEUFT $(date +%H:%M)\1/" "$R"
bash Scripts/werbung/bau.sh 240
