#!/bin/bash
# Lichterwelle am Prolog-Ende ansehen: startet das Spiel, springt aufs Dach (wach_dach), drei Bilder w1..w3 + Blatt
cd "$(dirname "$0")"
bash t.sh start; for i in $(seq 1 40); do sleep 6; bash t.sh py "print('DA')" 2>&1 | grep -q DA && break; done; sleep 5; bash t.sh taste Enter; sleep 12; bash t.sh phase wach; sleep 13
bash t.sh py "
PR['dialog']=None; pr.springe(S,'dach'); pr.ziel('wach'); PR['phase']='wach_dach'; PR['dialog']=None"; sleep 5; bash t.sh shot w0; bash t.sh py "
S['yaw']=-72.0; S['pitch']=-3.0; PR['rot_gesehen']=PR.get('t',0.0); pr.sagen([pr.ST.NACHBAR_ROT])"; sleep 2; bash t.sh shot w1; bash t.sh shot w2; sleep 1; bash t.sh shot w3
