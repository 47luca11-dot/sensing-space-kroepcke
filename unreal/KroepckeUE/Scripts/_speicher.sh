# Speicherbremse: privater Speicher des Haupteditors in GB (0 wenn kein Editor)
ue_gb() { ./_gb.sh zahl | tr -cd '0-9'; }
speicher_warte() {
  for i in $(seq 1 30); do
    G=$(ue_gb); [ -z "$G" ] && G=0
    [ "$G" -le 26 ] && return 0
    echo "Speicher $G GB > 26 -> entlasten $(date +%H:%M)"
    timeout 120 uv run --no-project --python 3.11 python ue_run.py _speicher.py 2>&1 | grep SPEICHER; sleep 60
  done
}
