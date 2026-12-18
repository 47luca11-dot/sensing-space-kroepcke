#!/bin/bash
# Demo 17.12.: wartet, bis in Saved/DEMO_REIHENFOLGE.txt die Zeile $1 an der Reihe ist (alle davor nicht mehr OFFEN/LAEUFT), kein Unreal läuft und keine
# Sperre liegt; trägt LAEUFT ein und startet das Testspiel OHNE automatischen Prolog (Flagge leer -> Startmenü). Aufruf: warten_start.sh 2 PROLOG
cd "$(dirname "$0")/../../.." || exit 1; R=Saved/DEMO_REIHENFOLGE.txt; alt=""
for i in $(seq 1 3000); do
  H=$((10#$(date +%H%M))); FRUEH=0; [ "$1" = 7 ] && [ $H -ge 640 ] && [ $H -lt 1200 ] && FRUEH=1      # Endtest: ab 06:40 nur noch auf laufende Plätze warten, nicht auf offene
  V=$(awk -v n="$1" -v f=$FRUEH '$1 ~ /^[0-9]+$/ && $1<n && (/LAEUFT/ || (!f && /OFFEN/))' "$R"); G=""
  [ -n "$V" ] && G="vor mir: $(echo "$V" | head -1 | cut -c1-40)"
  [ -z "$G" ] && tasklist | grep -qi UnrealEditor && G="Unreal laeuft"
  [ -z "$G" ] && ls Saved/_locks/*.lock >/dev/null 2>&1 && G="Sperre $(ls Saved/_locks)"
  if [ -z "$G" ]; then
    if [ -n "$VORHER" ]; then bash "$VORHER" || { echo "VORHER fehlgeschlagen"; exit 2; }; VORHER=""; fi      # z. B. Einbau vor dem Spielstart
    O=$(bash Scripts/prolog/test/t.sh start 2>&1)
    if ! echo "$O" | grep -qi "Sperre da\|Editor laeuft\|GB Commit"; then
      : > Saved/prolog_an.flag; sed -i "/^$1 $2 /s/OFFEN\|LAEUFT [0-9:]*/LAEUFT $(date +%H:%M)/" "$R"; echo "GESTARTET $(date +%T)"; echo "$O" | tail -2; exit 0; fi
    G="$O"
  fi
  [ "$G" != "$alt" ] && { echo "$(date +%T) $G"; alt="$G"; }; sleep 10
done
