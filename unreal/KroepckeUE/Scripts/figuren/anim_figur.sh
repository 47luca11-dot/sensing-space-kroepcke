#!/bin/bash
# anim_figur.sh <id> <Name> [schritte=reset,rig,anim,blink,fbx,pruef]   (reset = <id>_c.blend aus <id>_c_vor_anim.blend neu beginnen)
# Finger-Rig + natürliche Finger/Atmen + Blinzeln + FBX + Prüfbilder für eine Figur (Blender headless, nacheinander).
# Sicherungen <id>_c_vor_anim.blend und SK_<Name>_vor_anim.fbx werden angelegt, falls sie fehlen.
set -e
ID=$1; NAME=$2; SCHRITTE=${3:-reset,rig,anim,blink,fbx,pruef}
BL="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"
S="C:/Users/luca/Documents/Sensing Space/Claude Code/output/hannover/unreal/KroepckeUE/Scripts/figuren"
D="C:/Users/luca/Documents/Sensing Space/Claude Code/output/hannover/unreal/KroepckeUE/Import/Figuren/$ID"
SHOT="C:/Users/luca/Documents/Sensing Space/Claude Code/output/hannover/unreal/KroepckeUE/Saved/Kroepcke_Shots/anim_pruef"
LOG="$D/anim_log.txt"
[ -f "$D/${ID}_c_vor_anim.blend" ] || cp -p "$D/${ID}_c.blend" "$D/${ID}_c_vor_anim.blend"
[ -f "$D/SK_${NAME}_vor_anim.fbx" ] || cp -p "$D/SK_${NAME}.fbx" "$D/SK_${NAME}_vor_anim.fbx"
case $ID in
  bv11) ALB="$D/k8/bv11_albedo_tunnel.png";;
  *) ALB="$D/k8/${ID}_albedo.png";;
esac
HAND=""; [ "$ID" = "bv9" ] && HAND="$D/k8/luca1_haende.png"
lauf() { echo "== $(date +%T) $*" | tee -a "$LOG"; "$BL" -b "$@" 2>&1 | grep -v "blenderkit\|polygoniq\|history step\|^Blender \|Saved:\|Read blend\|DeprecationWarning\|use_nodes" | tee -a "$LOG" | { grep -i "fertig\|modus\|error\|rror\|Auge\|UV/3D\|Atem Idle\|Atem Walk\|Atem Run\|neu \|BILDER\|Daumen\|Gewicht\|FBX\|Shape" || true; } ; }
[[ $SCHRITTE == *reset* ]] && cp -p "$D/${ID}_c_vor_anim.blend" "$D/${ID}_c.blend"
[[ $SCHRITTE == *rig* ]]   && lauf "$D/${ID}_c.blend" --python "$S/bl_finger_rig.py" -- "$D" $ID 1
[[ $SCHRITTE == *anim* ]]  && lauf "$D/${ID}_c.blend" --python "$S/bl_anim_natur.py" -- "$D" $ID 1
[[ $SCHRITTE == *blink* ]] && lauf "$D/${ID}_c.blend" --python "$S/bl_blinzeln.py" -- "$D" $ID 1
[[ $SCHRITTE == *fbx* ]]   && { lauf "$D/${ID}_c.blend" --python "$S/bl_e_fbx.py" -- "$D" $ID $NAME; lauf --factory-startup --python "$S/bl_fbx_pruef.py" -- "$D/SK_${NAME}.fbx"; }
if [[ $SCHRITTE == *pruef* ]]; then
  export P_NAME=$NAME P_SHOT="$SHOT" P_ALB="$ALB" P_HAND="$HAND"
  export P_MODUS=vorher; lauf "$D/${ID}_c_vor_anim.blend" --python "$S/bl_anim_pruef.py" -- "$D" $ID
  export P_MODUS=nachher; lauf "$D/${ID}_c.blend" --python "$S/bl_anim_pruef.py" -- "$D" $ID
  python "$S/anim_montage.py" "$SHOT" $NAME
fi
echo "FERTIG anim_figur $ID $NAME"
