#!/bin/bash
B="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"
Q="/c/Users/luca/polygoniq_asset_packs/botaniq_full/blends/models/deciduous"
i=13
for n in Acer-pseudoplatanus_B Aesculus-hippocastanum_B Carpinus-betulus_B Fagus-sylvatica_B Fraxinus-excelsior_A Fraxinus-excelsior_B Prunus-cerasifera_A Prunus-cerasifera_B Quercus-robur_B Tilia-cordata_B Tilia-europaea_B Ulmus-minor_A; do
  out="C:/Users/luca/Documents/Sensing Space/Claude Code/output/hannover/unreal/KroepckeUE/Import/baeume/baum_v$i.glb"
  if [ ! -s "$out" ]; then "$B" -b "$Q/bq_Tree_${n}_summer.blend" -P "C:/Users/luca/Documents/Sensing Space/Claude Code/output/hannover/unreal/KroepckeUE/Scripts/baeume_bq_export.py" -- "$out" 2>&1 | grep -E "MAT|HOEHE|EXPORT|Error|rror" ; fi
  echo "v$i $n fertig"; i=$((i+1))
done
echo ALLE_FERTIG
