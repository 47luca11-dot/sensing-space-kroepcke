#!/bin/bash
# gs_kette.sh "id:Name ...": je Figur Mesh (Morph Blinzeln, Finger-Ruhelage, gespeicherte Optionen) -> Clips in place -> GS-Splat-Mesh
cd "$(dirname "$0")"
for e in ${@:-bv12:Carlos bv11:Mo bv10:Luca2 andis:Andis}; do IFS=: read id nm <<< "$e"
  { echo "FID='$id'; NAME='$nm'"; cat _gk_morph.py; } > _gk_m.py
  ./gs_ue.sh _gk_m.py | grep -E "Morphs|rror|FEHLER" | cut -c1-300
  { echo "NEU=[['$id','$nm']]"; cat figuren/ue_91_clips.py; } > _gk_clips.py
  ./gs_ue.sh _gk_clips.py | grep -E "Clips|Länge|rror|FEHLER" | cut -c1-300
  { echo "NAME='$nm'; FID='$id'"; cat _gs_import.py; } > _gk_gs.py
  ./gs_ue.sh _gk_gs.py | grep -E "GS-Import|rror|FEHLER" | cut -c1-200
done
echo KETTE_FERTIG
