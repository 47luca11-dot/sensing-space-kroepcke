# alles.sh [bau|stoff] [extra gang-args...]
O="C:/Users/luca/Documents/Sensing Space/Claude Code/output/hannover/figuren/bv12/scan_like_luca1"; B="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"
WAS=$1; shift
if [ "$WAS" = bau ]; then
  "$B" -b --factory-startup --python bau_bv12.py -- bv12 "$O" "$O/bv12_person_sauber.ply" --vorlage_haende --unterlage > bau.log 2>&1
  grep "^\[\|BAU_\|Traceback\|Error" bau.log | cut -c1-250
  cp "$O/bv12.blend" "$O/_bv12_basis.blend"; for f in splats.ply skin.bin skin.json; do cp "$O/bv12_$f" "$O/_basis_$f"; done
fi
for f in splats.ply skin.bin skin.json; do cp "$O/_basis_$f" "$O/bv12_$f"; done
"$B" -b "$O/_bv12_basis.blend" --python bau_stoff_bv12.py -- bv12 "$O" "$@" > stoff.log 2>&1
grep "^\[stoff\] H\|STOFF_\|Traceback\|Error\|bein_zu" stoff.log | cut -c1-250; grep -o '"splats_bein_zu_becken": [0-9]*\|"fuellmesh_bein_zu_becken": [0-9]*' stoff.log
rm -rf posen; mkdir -p posen; "$B" -b "$O/bv12.blend" --python pose_multi.py -- bv12 "$O/bv12_skin.json" posen rest:0 Walk:0,0.125,0.25,0.375,0.5,0.625,0.75,0.875 Run:0,0.17,0.33,0.5,0.67,0.83 Idle_Breathing:0.0,0.3,0.6 HeadTilt_L:0.5 2>&1 | grep POSEN
