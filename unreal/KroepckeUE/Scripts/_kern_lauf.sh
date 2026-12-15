#!/bin/bash
# Kernkarte: Diagonalen raus, neue Korrekturen (Kiosk-Arkade) rein, Material, Moebel, Fernmodell, Speichern mit Zeit. Sperre vorher halten.
cd "$(dirname "$0")"
. ./_kachel_fkt.sh
bash _lock.sh nimm editor kacheln 45 > /dev/null || exit 1
stufe kroepcke karte; echo "$R" | grep -q "KARTE" || exit 1
ue kaputt.py 8; echo "$R" | grep -q "KAPUTT" || exit 1
ue kern_ausduennen.py; echo "$R" | grep -q "ENTFERNT" || exit 1
ue umland_tiefer.py
for k in kroepcke k_172_0 k_-172_0 k_0_172 k_0_-172; do
  for i in $(seq 1 10); do stufe $k import; echo "$R" | grep -q ALLE && break; done
  stufe $k material 4
done
ue kaputt.py 6
ue kiosk_arkade_ue.py; ue moebel_kiosk_setzen.py; ue moebel_mat.py; ue _k_kiosk.py
ue roller/h_ue_setzen.py 5; ue _speichertest.py; ./_gb.sh; echo "KERN FERTIG $(date +%H:%M)"
