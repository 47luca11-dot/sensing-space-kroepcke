#!/bin/bash
# Vorher/Nachher: normal, Holo alt/neu, Glitch alt/neu, Brille alt (ohne Enthüllen). Arg1 = PID, Arg2 = Präfix
cd "/c/Users/luca/Documents/Sensing Space/Claude Code/output/hannover/unreal/KroepckeUE/Scripts/effekte"
PID=$1; T=${2:-a}
fok() { powershell -NoProfile -ExecutionPolicy Bypass -File fokus.ps1 $PID >/dev/null; sleep 0.5; }
sh() { fok; ./t.sh shot "$1" | head -1; sleep 2.5; }
./t.sh py 'import unreal, spiel.kern as K
K.S["pawn"].set_actor_location(unreal.Vector(450, 1265, 95), False, True); K.S["yaw"] = 0.0; K.S["pitch"] = -6
print("pos")' | head -1
sleep 4; sh ${T}_0_normal
# Holo ALT
./t.sh py 'import unreal, spiel.kern as K, spiel.holo as H
K.V["m_pp_holo_neu"] = (K.V["m_pp_holo"], K.V["mpc_holo"]); K.V["m_pp_holo"] = unreal.load_asset("/Game/Spiel/Holo/M_PP_Holo"); K.V["mpc_holo"] = unreal.load_asset("/Game/Spiel/Holo/MPC_Holo"); K.V["holo3"] = False; H.HO["gewicht"] = None
print("alt", K.V["m_pp_holo"].get_name())' | head -1
./t.sh taste "ö"; sleep 4; sh ${T}_1_holo_alt
./t.sh py 'import spiel.holo as H, spiel.splats as SP
t = SP.SP["ht"]; H.HO["gl_bis"] = t + 9999; H.HO["gl_st"] = 0.65; H.HO["gl_n"] = t + 9999
print("glitch an")' | head -1
sleep 1; sh ${T}_2_glitch_alt
# Holo NEU
./t.sh py 'import spiel.kern as K, spiel.holo as H, spiel.splats as SP
t = SP.SP["ht"]; H.HO["gl_bis"] = 0; H.HO["gl_n"] = t + 9999
K.V["m_pp_holo"], K.V["mpc_holo"] = K.V["m_pp_holo_neu"]; K.V["holo3"] = True; H.HO["gewicht"] = None
print("neu", K.V["m_pp_holo"].get_name())' | head -1
sleep 3; sh ${T}_3_holo_neu
./t.sh py 'import spiel.holo as H, spiel.splats as SP
t = SP.SP["ht"]; H.HO["gl_bis"] = t + 9999; H.HO["gl_st"] = 0.65
print("glitch an")' | head -1
sleep 1; sh ${T}_4_glitch_neu
./t.sh py 'import spiel.holo as H, spiel.splats as SP
t = SP.SP["ht"]; H.HO["gl_bis"] = 0; H.HO["gl_n"] = t + 6
print("glitch aus")' | head -1
./t.sh taste "ö"; sleep 3
# Brille ALT (ohne Enthüllen)
./t.sh py 'import spiel.kern as K
K.V["m_pp_enth_neu"] = K.V["m_pp_enth"]; K.V["m_pp_enth"] = None
print("enth aus")' | head -1
./t.sh taste "N"; sleep 3; sh ${T}_5_brille_alt
./t.sh taste "N"; sleep 2
./t.sh py 'import spiel.kern as K
K.V["m_pp_enth"] = K.V["m_pp_enth_neu"]
print("enth wieder")' | head -1
echo FERTIG
