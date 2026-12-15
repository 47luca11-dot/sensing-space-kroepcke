# Hilfsfunktionen: stufe <Kachel> <Stufe> [Zeilen], ue <skript.py> [Zeilen]; Ergebnis in $R
FI='^$|Deprec|Resource|^OK$|get_all_level|Use the function|tex\["meta"\]|rules = json'
stufe() { printf 'import unreal\nexec(compile(open(r"%s/kachel_bau.py", encoding="utf-8").read(), "kachel_bau", "exec"))\n_kb("%s", "%s")\n' "$(cygpath -m "$PWD")" "$1" "$2" > _kb_lauf.py
  R=$(timeout 1500 uv run --no-project --python 3.11 python ue_run.py _kb_lauf.py 2>&1 | grep -v -E "$FI" | tail -${3:-3}); echo "$(date +%H:%M:%S) $1/$2: $R"; }
ue() { R=$(timeout 1500 uv run --no-project --python 3.11 python ue_run.py $1 2>&1 | grep -v -E "$FI" | tail -${2:-3}); echo "$(date +%H:%M:%S) $1: $R"; }
# wartet, bis keine Meshes mehr im Hintergrund laden/bauen (solange liefern sie Muell-Grenzen), dann erst pruefen/reparieren
heil() { local a=-1 b; { echo "KP_NUR = True"; cat kaputt.py; } > _kp_nur.py; for j in $(seq 1 40); do ue _kp_nur.py 1 > /dev/null; b=$(echo "$R" | grep -o "UNFERTIG [0-9]*" | tr -cd 0-9); [ -z "$b" ] && break; [ "$b" = 0 ] && break; [ "$b" = "$a" ] && [ "$b" -lt 12 ] && break; a=$b; sleep 15; done; echo "$(date +%H:%M:%S) unfertig zuletzt $b"; ue kaputt.py ${1:-4}; }
