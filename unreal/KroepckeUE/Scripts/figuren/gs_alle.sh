#!/bin/bash
# gs_alle.sh "<id>:<Name>:<OHNE_HAND> ...": gs_prep + gs_bl je Figur -> Import/Splat/gs/SKG_<Name>.fbx
cd "$(dirname "$0")"; B="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"
for e in ${@:-bv9:Luca1:1 bv10:Luca2:0 bv11:Mo:0 bv12:Carlos:0 andis:Andis:1}; do IFS=: read id nm oh <<< "$e"
  uv run --no-project --python 3.11 --with numpy --with scipy python gs_prep.py $id ../../Import/Splat/gs/${id}_gs.npz | tail -1
  ( cd ../../Import/Figuren/$id && OHNE_HAND=$oh "$B" -b ${id}_c.blend --python ../../../Scripts/figuren/gs_bl.py -- ../../Splat/gs/${id}_gs.npz ../../Splat/gs/SKG_$nm.fbx $nm 2>&1 | grep -E "Filter|Blinzeln|FERTIG|Error|rror" )
done
