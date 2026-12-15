# gemeinsame Hilfsfunktion: Editor-Schritt mit 40 s Pause, wartet auf freien Editor und auf Ende von PIE (andere Sitzungen)
. ./_speicher.sh
lauf() {
  for v in $(seq 1 200); do
    sleep 40; speicher_warte
    P=$(uv run --no-project --python 3.11 python ue_run.py _pie_frei.py 2>&1 | grep -E "PIE_|kein Editor" | tail -1)
    [ "$P" = "PIE_FREI" ] || continue
    R=$(uv run --no-project --python 3.11 python ue_run.py $1 2>&1 | grep -v "^$" | grep -v -E "Resource|Deprecat" | tail -3)
    echo "$R" | grep -q -E "kein Editor gefunden|play mode" || break
  done
  echo "== $1 $(date +%H:%M)"; echo "$R"
}
