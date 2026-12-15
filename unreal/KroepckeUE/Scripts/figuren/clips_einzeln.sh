#!/bin/bash
cd "$(dirname "$0")"; B="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"
for e in ${@:-bv9:Luca1 bv10:Luca2 bv11:Mo bv12:Carlos andis:Andis}; do IFS=: read id nm <<< "$e"
 ( cd ../../Import/Figuren/$id && rm -rf clips_einzeln && "$B" -b ${id}_c.blend --python ../../../Scripts/figuren/bl_clips_einzeln.py -- "$(pwd -W)" $id $nm 2>&1 | grep -E "FERTIG|Error|rror" ; ls clips_einzeln | wc -l )
done
