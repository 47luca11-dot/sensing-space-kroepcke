#!/bin/bash
cd "$(dirname "$0")"; . ./_lauf.sh
lauf _k_ring.py; lauf _k_ring_boden.py
for c in SV_eap_200 SV_eap_270 SV_oster_0 SV_oster_180 SV_andreae_90 SV_andreae_270 SV_kschum_200; do
  lauf _pie_frei.py > /dev/null; VFOV=107 ./capture_fass.sh ring1 $c
done
echo BILDER FERTIG
./_ring2_ue_c.sh
