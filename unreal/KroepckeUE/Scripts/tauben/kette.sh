#!/bin/bash
# kette.sh [schritte] – Import → Sound → Bodenscan (Blöcke) → Tauben setzen; jeder Aufruf wartet beharrlich auf den Editor.
cd "$(dirname "$0")/.."
LOG=../Import/Tauben/kette_log.txt
SCHRITTE=${1:-"import sound scan setzen"}
lauf() { uv run --no-project --python 3.11 python tauben/ue_beharrlich.py "$1" 240 2>&1 | grep -v "^$" | tail -${2:-6} | cut -c1-300 >> $LOG; }
block() {  # block <skript> <von> <bis> <schritt>
  for ((i=$2; i<$3; i+=$4)); do
    { echo "_TB = ($i, $((i+$4)))"; cat "tauben/$1"; } > tauben/_kette_tmp.py
    lauf tauben/_kette_tmp.py 12; sleep 2
  done
}
N=$(uv run --no-project --python 3.11 python -c "import json;k=json.load(open('../Import/Tauben/kandidaten.json',encoding='utf-8'));print(len(k['gruppen'])+len(k['einzel']))")
for s in $SCHRITTE; do
  echo "== $s $(date +%H:%M:%S)" >> $LOG
  case $s in
    import) lauf tauben/ue_t1_import.py 8 ;;
    sound) lauf tauben/ue_t4_sound.py 4 ;;
    scan) block ue_t2_scan.py 0 $N 4 ;;
    scan_neu) block ue_t2_scan.py 0 8 4 ;;
    texturen) lauf tauben/ue_t1c_texturen.py 3 ;;
    setzen) block ue_t3_setzen.py 0 $N 100 ;;
  esac
done
echo "== KETTE FERTIG $(date +%H:%M:%S)" >> $LOG
