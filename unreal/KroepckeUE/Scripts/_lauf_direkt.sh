# wie lauf(), aber ohne Sperrdatei-Halt (nur PIE und Busy abwarten); fuer die Baum-Schritte
. ./_speicher.sh
laufd() {
  for v in $(seq 1 200); do
    speicher_warte; P=$(uv run --no-project --python 3.11 python ue_run.py _pie_frei.py 2>&1 | grep -E "PIE_|kein Editor" | tail -1)
    if [ "$P" = "PIE_FREI" ] || [ "$P" = "PIE_HALT" ]; then
      R=$(uv run --no-project --python 3.11 python ue_run.py $1 2>&1 | grep -v "^$" | grep -v -E "Resource|Deprecat" | tail -${2:-25})
      echo "$R" | grep -q -E "kein Editor gefunden|play mode|ConnectionReset" || break
    fi
    sleep 40
  done
  echo "== $1 $(date +%H:%M)"; echo "$R"
}
