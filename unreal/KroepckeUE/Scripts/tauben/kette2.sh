# Feinschliff-Kette: Clips, M_Taube2, Neusetzen, Sounds, Decals – jeder Schritt wartet per ue_beharrlich auf den Editor.
cd "$(dirname "$0")/.."
L=../Import/Tauben/kette2_log.txt; : > $L
lauf() { uv run --no-project --python 3.11 python tauben/ue_beharrlich.py "$1" 600 2>&1 | grep -v "^$\|Deprecat\|warte auf" | tail -${2:-4} | cut -c1-300 >> $L; }
for s in ue_t1e_clips.py ue_t1f_material.py; do echo "== $s $(date +%H:%M:%S)" >> $L; lauf tauben/$s 6; done
echo "== setzen $(date +%H:%M:%S)" >> $L; { echo "_TB = (0, 400)"; cat tauben/ue_t3_setzen.py; } > tauben/_setz.py; lauf tauben/_setz.py 3
echo "== sound $(date +%H:%M:%S)" >> $L; lauf tauben/ue_t4_sound.py 2
for r in "0, 30" "30, 60" "60, 400"; do echo "== decals $r $(date +%H:%M:%S)" >> $L; { echo "_TB = ($r)"; cat tauben/ue_t10_decals.py; } > tauben/_dec.py; lauf tauben/_dec.py 2; done
echo "== speichern $(date +%H:%M:%S)" >> $L; lauf tauben/_speichern.py 2
echo "== ALLES FERTIG $(date +%H:%M:%S)" >> $L
