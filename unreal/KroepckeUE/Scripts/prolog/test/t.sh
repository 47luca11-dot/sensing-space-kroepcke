#!/bin/bash
# Prolog-Testhilfe: t.sh start | ende | taste "Enter N" | py "<code>" | datei <datei> | shot <tag> | phase <name> | stand
cd "$(dirname "$0")"; D="$(pwd -W)"; P="$(cd ../../.. && pwd -W)"; export PYTHONIOENCODING=utf-8; LK="$P/Saved/_locks/prolog_test.lock"
pid() { grep -ao "PID [0-9]*" "$LK" | head -1 | cut -d' ' -f2; }
py() { printf '%s\n' "import unreal, spiel.kern as K
pr = K.modul('prolog'); PR = pr.PR; S = K.S" "$1" > _t_tmp.txt; python ue.py _t_tmp.txt; }
case "$1" in
  start) ls "$P"/Saved/_locks/*.lock >/dev/null 2>&1 && { echo "Sperre da"; exit 1; }; tasklist | grep -qi UnrealEditor && { echo "Editor laeuft"; exit 1; }
     G=$(powershell -NoProfile -Command "[math]::Floor((Get-CimInstance Win32_OperatingSystem).FreeVirtualMemory/1MB)" | tr -d '\r'); [ "$G" -lt 25 ] && { echo "nur $G GB Commit frei"; exit 1; }
     mkdir -p "$P/Saved/PrologShots"; powershell -NoProfile -ExecutionPolicy Bypass -File start.ps1; pid | tr -d "\n" > "$P/Saved/prolog_an.flag" ;;   # waehrend des Tests nur fuer diesen Prozess
  ende) I=$(pid); [ -n "$I" ] && powershell -NoProfile -Command "\$c=(Get-CimInstance Win32_Process -Filter 'ProcessId=$I').CommandLine; if(\$c -like '*SpielProlog*'){Stop-Process -Id $I -Force; 'beendet $I'}"; rm -f "$LK" _t_tmp.txt; : > "$P/Saved/prolog_an.flag" ;;   # leer = Prolog laeuft in jedem Spiel
  taste) py "for k in '$2'.split(): K.TEST['einmal'].add(k)" ;;
  py) py "$2" ;;
  datei) python ue.py "$2" ;;
  shot) powershell -NoProfile -ExecutionPolicy Bypass -File fokus.ps1 $(pid) >/dev/null; sleep 1; rm -f "$P/Saved/PrologShots/$2.png"
     py "unreal.SystemLibrary.execute_console_command(S['welt'], 'HighResShot 1 filename=\"$P/Saved/PrologShots/$2.png\"')" | tail -1
     for i in $(seq 1 30); do [ -s "$P/Saved/PrologShots/$2.png" ] && break; sleep 1; done; ls -la "$P/Saved/PrologShots/$2.png" ;;
  phase) py "pr.beginnen(S, '$2'); print('ab', '$2')" ;;
  stand) py "p = S['pawn'].get_actor_location(); d = PR.get('dialog'); print(PR.get('phase'), 't', round(PR.get('t', 0), 1), 'schritt', PR.get('k_schritt'), 'modus', PR.get('modus'), 'pos', round(p.x), round(p.y), round(p.z), 'dialog', d and (d['i'], d['q'][d['i']][:2]), 'fps', round(1 / max(1e-4, S.get('_dt', 1))), 'dach', K.modul('dachkapseln') and {k: v for k, v in K.modul('dachkapseln').DK.items() if k in ('an', 'fehler', 'aus')})" ;;
esac
