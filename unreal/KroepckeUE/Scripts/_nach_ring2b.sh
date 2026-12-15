#!/bin/bash
# nach Ring-2-Import + Baumtausch: Kiosk-Arkade (Lichter, alter Einsatz weg), Kiosk-Moebel, Kameras, Bilder Tag/Nacht
cd "$(dirname "$0")"; . ./_lauf.sh
until grep -q "NACH FERTIG" "$1"; do sleep 30; done
for f in kiosk_arkade_ue.py moebel_kiosk_setzen.py moebel_mat.py _kollision_ring.py _k_kiosk.py; do lauf $f; done
lauf _pie_frei.py > /dev/null; VFOV=107 ./capture_fass.sh kiosk KAM_kiosk_foto
lauf _pie_frei.py > /dev/null; VFOV=107 ./capture_fass.sh kiosk SV_kiosk_300
lauf nacht_an.py; VFOV=107 EV=1 ./capture_fass.sh kiosk_nacht KAM_kiosk_foto; lauf nacht_aus.py
echo KIOSK FERTIG
